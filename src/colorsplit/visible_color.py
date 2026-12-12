"""Diagnostic orthographic footprints for possible solid-color inserts."""

from collections import Counter

import numpy as np
from scipy import ndimage

from .clearance_pocket import DIRECTIONS, _frame
from .engine import _cluster, _normalize
from .io import load_model


def _raster(mesh, axes, pitch, grid=None, corner_weights=False):
    """Opaque first-surface triangle IDs and camera depth on pixel centers."""
    v=mesh.vertices @ axes
    if grid is None:
        origin=v[:,:2].min(axis=0)+.5*pitch
        nx,ny=np.maximum(1,np.ceil(np.ptp(v[:,:2],axis=0)/pitch).astype(int))
    else:
        origin,(nx,ny)=grid
    if nx*ny > 180_000:
        raise ValueError("Color projection exceeds the pixel budget.")
    tri=v[mesh.faces]
    # Coordinates are already in pixel units, so integer X/Y denotes a center.
    uv=(tri[:,:,:2]-origin)/pitch
    left=np.maximum(0,np.ceil(uv.min(axis=1)-1e-10).astype(int))
    right=np.minimum(np.array([nx-1,ny-1]),np.floor(uv.max(axis=1)+1e-10).astype(int))
    dims=right-left+1
    relevant=np.flatnonzero((dims>0).all(axis=1))
    if np.prod(dims[relevant],axis=1).sum() > 25_000_000:
        raise ValueError("Color projection exceeds the raster work budget.")
    edge_a = uv[:,1]-uv[:,0]
    edge_b = uv[:,2]-uv[:,0]
    determinants = edge_a[:,0]*edge_b[:,1]-edge_a[:,1]*edge_b[:,0]
    relevant = relevant[np.abs(determinants[relevant])>=1e-12]
    pixels_x, pixels_y = np.arange(nx), np.arange(ny)
    depth=np.full((ny,nx),-np.inf)
    ids=np.full((ny,nx),-1,dtype=np.int32)
    bary=np.zeros((ny,nx,3),dtype=np.float32) if corner_weights else None
    for i in relevant:
        x0,y0=left[i];x1,y1=right[i]
        px,py=uv[i,0]
        ax,ay=edge_a[i]
        bx,by=edge_b[i]
        det=determinants[i]
        z0,z1,z2=tri[i,:,2]
        # Keep face order for the same depth-tie behaviour as multi-pixel faces.
        if x0==x1 and y0==y1:
            x,y=x0-px,y0-py
            l=(x*by-y*bx)/det
            m=(ax*y-ay*x)/det
            if l>=-1e-10 and m>=-1e-10 and l+m<=1+1e-10:
                z=z0+l*(z1-z0)+m*(z2-z0)
                if z>depth[y0,x0]+1e-9:
                    depth[y0,x0]=z
                    ids[y0,x0]=i
                    if bary is not None:
                        bary[y0,x0]=(1-l-m,l,m)
            continue
        x=pixels_x[None,x0:x1+1]-px
        y=pixels_y[y0:y1+1,None]-py
        l=(x*by-y*bx)/det
        m=(ax*y-ay*x)/det
        z=z0+l*(z1-z0)+m*(z2-z0)
        window=depth[y0:y1+1,x0:x1+1]
        replace=(l>=-1e-10)&(m>=-1e-10)&(l+m<=1+1e-10)&(z>window+1e-9)
        window[replace]=z[replace]
        ids[y0:y1+1,x0:x1+1][replace]=i
        if bary is not None:
            bary[y0:y1+1,x0:x1+1][replace]=np.stack((1-l-m,l,m),axis=-1)[replace]
    return (ids,depth,origin,bary) if corner_weights else (ids,depth,origin)


def _patches(labels,depth,origin,pitch,nozzle,dominant):
    mask=labels>=0
    inner=ndimage.binary_erosion(mask)
    classes,totals=np.unique(labels[mask],return_counts=True)
    stats=[]
    candidates=[]
    reasons=Counter()
    for c,count in zip(classes,totals):
        if c==dominant:
            continue
        groups,n=ndimage.label(labels==c)
        for i,box in enumerate(ndimage.find_objects(groups),1):
            patch=groups[box]==i
            pixels=int(patch.sum())
            if pixels < 4 or pixels*pitch**2 < (3*nozzle)**2:
                reasons["small_area"]+=1
                continue
            radii=ndimage.distance_transform_edt(np.pad(patch,1))
            # Center-to-background-cell distance overstates usable radius;
            # subtract a full pixel before treating it as an inset core.
            core_radius=max(0.,float(radii.max()-1)*pitch)
            if core_radius < nozzle:
                reasons["no_inset_core"]+=1
                continue
            if np.any(patch & ~inner[box]):
                reasons["touches_silhouette"]+=1
                continue
            zs=depth[box][patch]
            span=float(np.quantile(zs,.95)-np.quantile(zs,.05))
            if span > 1.5:
                reasons["deep_surface_relief"]+=1
                continue
            candidates.append({"label":int(c),"pixels":pixels,
                "projected_area_mm2":pixels*pitch**2,"inset_core_radius_mm":core_radius,
                "depth_p90_mm":span,
                "bbox_camera_xy_mm":[(origin+pitch*np.array([box[1].start,box[0].start])-.5*pitch).tolist(),
                                     (origin+pitch*np.array([box[1].stop,box[0].stop])-.5*pitch).tolist()]})
        stats.append({"label":int(c),"pixels":int(count),"connected_patches":n})
    candidates.sort(key=lambda c:(-c["pixels"],c["label"],c["bbox_camera_xy_mm"]))
    return stats,candidates,reasons


def analyze(model, *, size=65., pitch=.5, bins=5, nozzle=.4, inlays=(), body_pitch=None, body_groups=None, sample_uv=False,nonconvex_inlays=False,search_inlay_depths=(),auto_inlays=False,inlay_selection="area"):
    if inlay_selection not in ("area","coverage") or (inlay_selection=="coverage" and not auto_inlays):
        raise ValueError("Coverage selection requires --auto-inlays.")
    if (not np.isfinite(size) or not 1<=size<=200 or not np.isfinite(pitch)
            or not .25<=pitch<=1.5 or type(bins) is not int or not 2<=bins<=8
            or nozzle not in (.2,.4)):
        raise ValueError("Expected size 1–200 mm, pitch 0.25–1.5 mm, 2–8 colors and nozzle 0.2 or 0.4 mm.")
    if model.face_rgb is None:
        raise ValueError("A complete source color map is required.")
    m=_normalize(model.mesh,size)
    if len(m.faces)>100_000:
        raise ValueError("Color projection limit is 100,000 triangles.")
    if inlays and (len(inlays)!=2 or len(set(inlays))!=2):
        raise ValueError("Select exactly two different patches, e.g. --inlay=+Z:1 --inlay=+Z:2.")
    choices={}
    view_references=[]
    for choice in inlays:
        direction,sep,rank=choice.partition(":")
        if direction not in DIRECTIONS or not sep or not rank.isascii() or not rank.isdecimal() or not 1<=int(rank)<=12:
            raise ValueError("Inlay selection must be a direction and rank 1–12, for example +Z:1.")
        choices[direction,int(rank)]=choice
    if auto_inlays and inlays:
        raise ValueError("Choose automatic placement or explicit inlay candidates, not both.")
    inlay_trial = bool(inlays or auto_inlays)
    if body_pitch is not None and (not inlay_trial or not .35<=body_pitch<=1.):
        raise ValueError("Body pitch needs an inlay trial and a value in [0.35, 1] mm.")
    if (nonconvex_inlays or search_inlay_depths) and not inlay_trial:
        raise ValueError("Pocket experiments require two selected inlays.")
    if body_groups is not None and (not inlay_trial or body_pitch is None):
        raise ValueError("Piecewise repair needs a body pitch and two inlays.")
    selected={}
    automatic=[]
    if sample_uv and not model.texture_spans:
        raise ValueError("Per-hit UV mode needs opaque repeat-wrapped glTF base textures on TEXCOORD_0 and no UV transforms.")
    renders=[_raster(m,_frame(d),pitch,corner_weights=sample_uv) for d in DIRECTIONS]
    images=[r[:3] for r in renders]
    if sample_uv:
        from .texture_samples import gather
        cache={}
        rgb=np.concatenate([gather(model,r[0][r[0]>=0],r[3][r[0]>=0],cache) for r in renders])
    else:
        rgb=np.concatenate([model.face_rgb[ids[ids>=0]] for ids,_,_ in images])
    if not len(rgb):
        raise ValueError("No visible color samples. Try a finer grid.")
    pal,y=_cluster(rgb,bins)
    dominant=int(np.bincount(y).argmax())
    cursor=0
    reports=[]
    for direction,(ids,depth,origin) in zip(DIRECTIONS,images):
        visible=ids>=0
        amount=int(visible.sum())
        labels=np.full(ids.shape,-1,dtype=np.int16)
        labels[visible]=y[cursor:cursor+amount]
        cursor+=amount
        view_references.append((direction,labels,depth,origin))
        stats,found,reasons=_patches(labels,depth,origin,pitch,nozzle,dominant)
        for i,c in enumerate(found[:12],1):
            if (direction,i) not in choices and (not auto_inlays or i>6):
                continue
            from .local_inlays import Patch
            lo,hi=np.rint((np.asarray(c["bbox_camera_xy_mm"])-origin+.5*pitch)/pitch).astype(int)
            x0,y0=lo; x1,y1=hi
            labeled,_=ndimage.label(labels==c["label"])
            group,pop=np.unique(labeled[y0:y1,x0:x1],return_counts=True)
            indices=group[(group!=0)&(pop==c["pixels"])]
            for index in indices:
                component=labeled==index
                yy,xx=np.where(component)
                if (xx.min(),yy.min(),xx.max()+1,yy.max()+1)==(x0,y0,x1,y1):
                    patch=Patch(direction,component,depth,origin,pitch)
                    if auto_inlays:
                        from .auto_inlays import Candidate
                        automatic.append(Candidate(f"{direction}:{i}",patch,c["label"],c["projected_area_mm2"]))
                    else:
                        selected[choices[direction,i]]=(patch,c["label"])
                    break
        reports.append({"direction":direction,"visible_pixels":amount,
                        "non_dominant_labels":stats, "candidate_count":len(found),
                        "candidate_pixels":sum(r["pixels"] for r in found),
                        "rejected_by_first_reason":dict(reasons),"top_candidates":found[:12]})
    report={"status":"diagnostic_only","target_mm":size,"grid_mm":pitch,"palette_rgb":pal.tolist(),
            "dominant_label":dominant,"views":reports,"physical_inserts_created":False,
            "color_basis":("opaque first hit; nearest repeated UV where supported; views not deduplicated"
                           if sample_uv else "opaque first hit; per-face source RGB; views are not deduplicated")}

    if inlay_trial:
        from .engine import Config, _prepared
        from .local_inlays import combine_inlays
        if not all(name in selected for name in inlays):
            raise ValueError("A selected inlay rank is absent from that view.")
        if body_groups is not None:
            from .piecewise_host import piecewise_body
            candidate,host_report=piecewise_body(model.mesh,body_groups,size,body_pitch)
            method=host_report["reason"]
            report["piecewise_host"]=host_report
        else:
            candidate,method=_prepared(m,Config(repair=body_pitch is not None,
                                                 repair_pitch_mm=body_pitch or .85))
        if candidate is None:
            report["inlay_trial"]={"passed":False,"reason":method}
        else:
            patches=[selected[k][0] for k in inlays]
            chosen_labels=[selected[k][1] for k in inlays]
            if auto_inlays:
                from .auto_inlays import choose_two
                from .projected_fidelity import count_depth_and_color_matches

                def visible_score(parts, labels):
                    return count_depth_and_color_matches(view_references,candidate,parts,[dominant,*labels],pitch)

                report["inlay_trial"],parts,chosen_labels=choose_two(
                    candidate,automatic,depths=search_inlay_depths or (.7,.5),
                    nonconvex=nonconvex_inlays,score=visible_score if inlay_selection=="coverage" else None)
                if inlay_selection=="coverage":
                    report["inlay_trial"]["visible_source_pixels"]=sum(
                        int(np.count_nonzero(labels>=0)) for _,labels,_,_ in view_references)
            elif search_inlay_depths:
                from .local_inlays import search_depths
                report["inlay_trial"],parts=search_depths(candidate,patches,search_inlay_depths,
                                                         nonconvex=nonconvex_inlays)
            else:
                report["inlay_trial"],parts=combine_inlays(candidate,patches,nonconvex=nonconvex_inlays)
            if parts:
                from .projected_fidelity import measure
                report["projected_color_fidelity"]=measure(
                    view_references,candidate,parts,[dominant,*chosen_labels],pitch)
        if not auto_inlays:
            report["inlay_trial"]["selected_patches"]=list(inlays)
        report["inlay_trial"]["body_method"]=method
    return report
