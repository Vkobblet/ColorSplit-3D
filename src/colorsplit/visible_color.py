"""Diagnostic orthographic footprints for possible solid-color inserts."""

from collections import Counter

import numpy as np
from scipy import ndimage

from .clearance_pocket import DIRECTIONS, _frame
from .engine import _cluster, _normalize
from .io import load_model


def _raster(mesh, axes, pitch):
    """Opaque first-surface triangle IDs and camera depth on pixel centers."""
    v=mesh.vertices @ axes
    origin=v[:,:2].min(axis=0)+.5*pitch
    nx,ny=np.maximum(1,np.ceil(np.ptp(v[:,:2],axis=0)/pitch).astype(int))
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
    depth=np.full((ny,nx),-np.inf)
    ids=np.full((ny,nx),-1,dtype=np.int32)
    for i in relevant:
        x0,y0=left[i];x1,y1=right[i]
        p,q,r=uv[i]
        a=q-p;b=r-p
        det=a[0]*b[1]-a[1]*b[0]
        if abs(det)<1e-12:
            continue
        x=np.arange(x0,x1+1)[None,:]-p[0]
        y=np.arange(y0,y1+1)[:,None]-p[1]
        l=(x*b[1]-y*b[0])/det
        m=(a[0]*y-a[1]*x)/det
        z=tri[i,0,2]+l*(tri[i,1,2]-tri[i,0,2])+m*(tri[i,2,2]-tri[i,0,2])
        window=depth[y0:y1+1,x0:x1+1]
        replace=(l>=-1e-10)&(m>=-1e-10)&(l+m<=1+1e-10)&(z>window+1e-9)
        window[replace]=z[replace]
        ids[y0:y1+1,x0:x1+1][replace]=i
    return ids,depth,origin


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


def analyze(model, *, size=65., pitch=.5, bins=5, nozzle=.4):
    if (not np.isfinite(size) or not 1<=size<=200 or not np.isfinite(pitch)
            or not .25<=pitch<=1.5 or type(bins) is not int or not 2<=bins<=8
            or nozzle not in (.2,.4)):
        raise ValueError("Expected size 1–200 mm, pitch 0.25–1.5 mm, 2–8 colors and nozzle 0.2 or 0.4 mm.")
    if model.face_rgb is None:
        raise ValueError("A complete source color map is required.")
    m=_normalize(model.mesh,size)
    if len(m.faces)>100_000:
        raise ValueError("Color projection limit is 100,000 triangles.")
    images=[_raster(m,_frame(d),pitch) for d in DIRECTIONS]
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
        stats,found,reasons=_patches(labels,depth,origin,pitch,nozzle,dominant)
        reports.append({"direction":direction,"visible_pixels":amount,
                        "non_dominant_labels":stats, "candidate_count":len(found),
                        "candidate_pixels":sum(r["pixels"] for r in found),
                        "rejected_by_first_reason":dict(reasons),"top_candidates":found[:12]})
    return {"status":"diagnostic_only","target_mm":size,"grid_mm":pitch,"palette_rgb":pal.tolist(),
            "dominant_label":dominant,"views":reports,"physical_inserts_created":False,
            "color_basis":"opaque first hit; per-face source RGB; views are not deduplicated"}
