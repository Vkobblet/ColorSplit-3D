"""Experimental, bounded six-view carve of a repaired solid; no print export."""
import numpy as np
from scipy import ndimage
import trimesh

from .clearance_pocket import DIRECTIONS, _frame
from .engine import Config, _bool, _normalize, _one, _prepared
from .io import load_model
from .visible_color import _raster
from .projected_fidelity import _shared_grid


def _ray_fields(source, origin, shape, pitch):
    """Render source first hit at the candidate lattice centers."""
    rays={}
    for i,axis in enumerate("XYZ"):
        j,k=(i+1)%3,(i+2)%3
        for sign in ("+","-"):
            d=sign+axis
            x=origin[j] if sign=="+" else -(origin[j]+(shape[j]-1)*pitch)
            grid=(np.array([x,origin[k]]),(shape[j],shape[k]))
            ids,depth,_=_raster(source,_frame(d),pitch,grid)
            visible=ids>=0
            rays[i,sign]=(visible,depth) if sign=="+" else (visible[:,::-1],depth[:,::-1])
    return rays


def constrain(source,candidate,*,pitch=.45,margin=.65,silhouette_only=False):
    """Return one valid trial solid or an explicit refusal; never exports."""
    if not .25<=pitch<=1.5 or not .1<=margin<=2 or len(source.faces)>100_000:
        raise ValueError("View repair bounds: 0.25–1.5 mm voxels, 0.1–2 mm margin and 100K triangles.")
    if not _one(candidate):
        raise ValueError("View repair needs an initially single solid candidate.")
    if int(np.prod(np.ceil(candidate.extents/pitch)+7))>1_600_000:
        return None,{"reason":"grid_limit"}
    grid=candidate.voxelized(pitch).fill()
    matrix=np.pad(grid.matrix,2)
    origin=grid.transform[:3,3]-2*pitch
    rays=_ray_fields(source,origin,matrix.shape,pitch)
    trimmed=matrix.copy()
    for i in range(3):
        j,k=(i+1)%3,(i+2)%3
        view=trimmed.transpose(k,j,i)
        coords=origin[i]+pitch*np.arange(matrix.shape[i])
        for sign in ("+","-"):
            hit,depth=rays[i,sign]
            if not hit.any():
                return None,{"reason":"missing_view"}
            # Let unobserved rays near silhouettes inherit the closest
            # observed depth. Never bridge more than the margin.
            dist,idx=ndimage.distance_transform_edt(~hit,return_indices=True)
            z=depth[tuple(idx)]
            near=(dist*pitch)<=margin
            sign_n=1 if sign=="+" else -1
            keep=near[:,:,None]
            if not silhouette_only:
                keep=keep & (sign_n*coords[None,None,:]<=z[:,:,None]+margin)
            view &= keep
    base=int(matrix.sum())
    removed=base-int(trimmed.sum())
    info={"grid_pitch_mm":pitch,"margin_mm":margin,"silhouette_only":silhouette_only,
          "removed_voxel_fraction":removed/base if base else None}
    if trimmed.sum()<4:
        return None,dict(info,reason="empty")
    if removed/base>.25:
        return None,dict(info,reason="removal_budget")
    m=trimesh.voxel.ops.matrix_to_marching_cubes(trimmed,pitch=pitch)
    m.apply_translation(origin)
    m.fix_normals(multibody=True)
    if not _one(m):
        return None,dict(info,reason="not_a_single_solid")
    try:
        m=_bool("union",m,m)
    except (ValueError,RuntimeError):
        return None,dict(info,reason="boolean_validation_failed")
    if not _one(m):
        return None,dict(info,reason="not_a_single_valid_solid")
    return m,dict(info,reason="diagnostic_candidate")


def projection_geometry(source,result,pitch):
    views=[]
    totals={"source":0,"missing":0,"extra":0,"depth_within_half_mm":0}
    vertices=np.concatenate((source.vertices,result.vertices))
    for direction in DIRECTIONS:
        axes=_frame(direction)
        xy=(source.vertices@axes)[:,:2]
        origin=xy.min(axis=0)+.5*pitch
        nx,ny=np.maximum(1,np.ceil(np.ptp(xy,axis=0)/pitch).astype(int))
        grid,_=_shared_grid(origin,(ny,nx),axes,pitch,vertices)
        a,d1,_=_raster(source,axes,pitch,grid=grid)
        b,d2,_=_raster(result,axes,pitch,grid=grid)
        va,vb=a>=0,b>=0
        both=va&vb
        z=np.abs(d1[both]-d2[both])
        nums={"source":int(va.sum()),"missing":int((va&~vb).sum()),"extra":int((vb&~va).sum()),
              "depth_within_half_mm":int(np.count_nonzero(z<=.5))}
        for key,val in nums.items():
            totals[key]+=val
        views.append(dict(direction=direction,**nums,depth_p95_mm=float(np.quantile(z,.95)) if len(z) else None))
    n=totals["source"]
    if not n:
        raise ValueError("No projected source pixels.")
    return dict(totals=totals,extra_fraction=totals["extra"]/n,missing_fraction=totals["missing"]/n,
                near_depth_fraction=totals["depth_within_half_mm"]/n,views=views)


def audit(path,*,size=65.,pitch=.45,margins=(.45,.65,.90),silhouette_only=False):
    if not 1<=size<=200 or not .25<=pitch<=1.5 or not 1<=len(margins)<=5:
        raise ValueError("View repair size, pitch or number of margins outside bounds.")
    source=_normalize(load_model(path).mesh,size)
    if len(source.faces)>100_000:
        raise ValueError("View repair is bounded to 100K triangles.")
    base,reason=_prepared(source,Config(repair=True,repair_pitch_mm=pitch))
    report={"status":"diagnostic_only","initial_method":reason,
            "projected_reference_pitch_mm":.4,"print_files_exported":False}
    if base is None:
        return report
    report["initial_projection"]=projection_geometry(source,base,.4)
    trials=[]
    for margin in margins:
        result,details=constrain(source,base,pitch=pitch,margin=margin,silhouette_only=silhouette_only)
        if result is not None:
            details["projected_geometry"]=projection_geometry(source,result,.4)
        trials.append(details)
    report["trials"]=trials
    return report
