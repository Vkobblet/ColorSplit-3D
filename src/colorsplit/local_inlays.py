"""Bounded experimental local inlays and two-inlay assembly, without export."""
from dataclasses import dataclass

from itertools import product

import numpy as np
from scipy import ndimage
import trimesh

from .clearance_pocket import DIRECTIONS, _band_profiles, _envelope, _frame, fit_pocket
from .engine import _bool, _closest, _intersect, _one

_EPS=1e-5


@dataclass
class Patch:
    direction: str
    mask: np.ndarray
    camera_depth: np.ndarray
    origin_xy: np.ndarray
    pitch: float


def _columns(mask, origin, pitch, low, high, axes):
    tf=np.eye(4);tf[:3,:3]=axes
    boxes=[]
    for y in np.flatnonzero(mask.any(axis=1)):
        xs=np.flatnonzero(mask[y])
        for group in np.split(xs,np.flatnonzero(np.diff(xs)>1)+1):
            box=trimesh.creation.box(extents=[pitch*len(group)+.002,pitch+.002,high-low])
            at=[origin[0]+pitch*group.mean(),origin[1]+pitch*y,(low+high)/2]
            boxes.append(box.apply_translation(at).apply_transform(tf))
    if not boxes or len(boxes)>256:
        raise ValueError("Inlay template requires 1–256 horizontal cell runs.")
    return boxes[0] if len(boxes)==1 else _bool("union",*boxes)


def carve_patch(original, base, patch, gap=.25, floor_mm=.8, nonconvex=False,
                cut_depth=.9, min_insert_core=None):
    frame=_frame(patch.direction) if patch.direction in DIRECTIONS else None
    mask=np.asarray(patch.mask,dtype=bool)
    depths=np.asarray(patch.camera_depth,dtype=float)
    origin=np.asarray(patch.origin_xy,dtype=float)
    if (frame is None or mask.ndim!=2 or depths.shape!=mask.shape or max(mask.shape)>300
            or origin.shape!=(2,) or not np.isfinite(origin).all()
            or not .25<=patch.pitch<=1.5 or not .1<=gap<=.4 or not .4<=floor_mm<=2
            or not .25<=cut_depth<=1.5 or not 4<=mask.sum()<=1500 or not np.isfinite(depths[mask]).all()):
        raise ValueError("Invalid or oversized local inlay patch.")
    y,x=np.where(mask)
    pts=np.c_[origin[0]+patch.pitch*x,origin[1]+patch.pitch*y,depths[mask]] @ frame.T
    report = dict(direction=patch.direction, footprint_mm2=float(mask.sum() * patch.pitch**2),
                  local_source_to_host_p95_mm=None, cut_depth_mm=cut_depth, passed=False)
    try:
        distances, _ = _closest(original, pts)
    except (ValueError, RuntimeError):
        return dict(report, reason="host_surface_measurement_unavailable"), None, None, None
    dist = float(np.quantile(distances, .95)) if np.isfinite(distances).all() else None
    report["local_source_to_host_p95_mm"] = dist
    if dist is None:
        return dict(report, reason="nonfinite_host_surface_distance"), None, None, None
    if dist>.8:
        return dict(report,reason="host_surface_not_close"),None,None,None
    lower=float(depths[mask].min()-cut_depth)
    upper=float((original.vertices @ frame)[:,2].max()+1.)
    if upper<=lower:
        return dict(report,reason="invalid_depth"),None,None,None
    insert=_bool("intersection",original,_columns(mask,origin,patch.pitch,lower,upper,frame))
    if not _one(insert):
        return dict(report,reason="inlay_not_a_single_solid"),None,None,None
    # Certify retained stock under the eroded footprint, not strength of
    # surrounding walls or layer adhesion. Slightly undercut behind tool margin.
    core=ndimage.binary_erosion(mask)
    if not core.any():
        return dict(report, reason="no_floor_core"),None,None,None
    insert_bottom=float((insert.vertices @ frame)[:,2].min())
    if min_insert_core is not None:
        if not .25<=min_insert_core<=1.5:
            raise ValueError("Invalid insert core threshold.")
        test=_columns(core,origin,patch.pitch,insert_bottom+.01,
                      insert_bottom+.01+min_insert_core,frame)
        kept=_intersect(insert,test)
        kept_finite = np.isfinite(kept)
        report.update(insert_core_mm=min_insert_core,insert_core_expected_mm3=float(test.volume),
                      insert_core_retained_mm3=kept if kept_finite else None)
        if not kept_finite:
            return dict(report, reason="nonfinite_retained_stock"), None, None, None
        if float(test.volume)-kept>_EPS:
            return dict(report,reason="insert_core_too_thin"),None,None,None
    floor_top=insert_bottom-gap-.025
    floor=_columns(core,origin,patch.pitch,floor_top-floor_mm,floor_top,frame)
    fit,carved=fit_pocket(base,insert,patch.direction,gap=gap,bands=4,nonconvex=nonconvex)
    if carved is None:
        return dict(report,reason=fit["reason"]),None,None,None
    intact=_intersect(carved,floor)
    intact_finite = np.isfinite(intact)
    report.update(core_floor_mm=floor_mm,core_floor_expected_mm3=float(floor.volume),
                  core_floor_retained_mm3=intact if intact_finite else None,insert_mm3=float(insert.volume))
    if not intact_finite:
        return dict(report, reason="nonfinite_retained_stock"), None, None, None
    if float(floor.volume)-intact>_EPS:
        return dict(report,reason="core_floor_not_continuous"),None,None,None
    return dict(report,passed=True,reason="digital_pair_only",fit=fit),carved,insert,floor


def _sweep_blocked(moving, fixed, direction, gap, nonconvex=False):
    axes=_frame(direction)
    projected = moving.vertices @ axes
    zmax = max(float(projected[:, 2].max()), float((fixed.vertices @ axes)[:, 2].max()))
    try:
        if nonconvex:
            from .face_sweep import face_envelope,boolean64
            envelope=face_envelope(moving,axes,zmax+gap+1.,gap)
        else:
            envelope = _envelope(_band_profiles(moving, projected, 4), axes, zmax + gap + 1., gap)
        if not _one(envelope):
            return True
        if nonconvex:
            overlap = abs(float(boolean64("intersection", envelope, fixed).volume))
        else:
            overlap = _intersect(envelope, fixed)
    except (ValueError, RuntimeError):
        return True
    return not np.isfinite(overlap) or overlap > _EPS


def combine_inlays(original, patches, *, gap=.25, floor_mm=.8, nonconvex=False,
                   depths=(.9,.9), min_insert_core=None):
    """Return sole digital result and meshes only for a complete in-memory candidate."""
    if len(patches)!=2 or len(depths)!=2 or not _one(original):
        raise ValueError("Two local patches and a single solid host are required.")
    tests=[]
    base=original
    pieces=[]
    floors=[]
    for patch,depth in zip(patches,depths):
        result,base,insert,floor=carve_patch(original,base,patch,gap,floor_mm,nonconvex,
                                            cut_depth=depth,min_insert_core=min_insert_core)
        tests.append(result)
        if base is None:
            return dict(passed=False,patches=tests,reason=result["reason"]),()
        pieces.append(insert)
        floors.append(floor)
    floor_losses = [float(floor.volume) - _intersect(base, floor) for floor in floors]
    floor_losses = [max(0., loss) if np.isfinite(loss) else None for loss in floor_losses]
    if None in floor_losses:
        return dict(passed=False, patches=tests, reason="nonfinite_final_core_floor_loss",
                    final_core_floor_loss_mm3=floor_losses), ()
    if max(floor_losses)>_EPS:
        return dict(passed=False,patches=tests,reason="later_pocket_breaks_core_floor",
                    final_core_floor_loss_mm3=floor_losses),()
    pairs=[_intersect(base,x) for x in pieces]+[_intersect(*pieces)]
    pairs = [volume if np.isfinite(volume) else None for volume in pairs]
    tests_info=dict(patches=tests,pair_intersection_mm3=pairs,physical_print_verified=False,
                    final_core_floor_loss_mm3=floor_losses)
    if None in pairs:
        return dict(tests_info, passed=False, reason="nonfinite_pair_overlap"), ()
    if max(pairs)>_EPS:
        return dict(tests_info,passed=False,reason="combined_overlap"),()
    if any(_sweep_blocked(piece,base,patch.direction,gap,nonconvex) for piece,patch in zip(pieces,patches)):
        return dict(tests_info,passed=False,reason="final_host_blocks_an_inlay"),()
    orders=[(i+1,2-i) for i in range(2)
            if not _sweep_blocked(pieces[i],pieces[1-i],patches[i].direction,gap,nonconvex)]
    if not orders:
        return dict(tests_info,passed=False,reason="no_clear_two_inlay_extraction_order"),()
    return dict(tests_info,passed=True,reason="digital_only",extraction_orders=orders),(base,*pieces)

def search_depths(original, patches, depths, *, nonconvex=False):
    """Bounded grid search, minimizing material removal among passing plans."""
    values=sorted(set(depths))
    if not 1<=len(values)<=3 or any(not np.isfinite(d) or not .25<=d<=1.5 for d in values):
        raise ValueError("Choose 1–3 candidate inlay depths in [0.25, 1.5] mm.")
    trials=[]
    winner=None
    winner_parts=()
    smallest=float("inf")
    for choice in product(values,repeat=2):
        try:
            result, parts = combine_inlays(original, patches, nonconvex=nonconvex,
                                           depths=choice, min_insert_core=.45)
        except RuntimeError as error:
            trials.append(dict(depths_mm=choice, passed=False, reason="invalid_trial", detail=str(error)))
            continue
        info=dict(depths_mm=choice,passed=result["passed"],reason=result["reason"])
        if parts:
            removal=float(original.volume-parts[0].volume)
            if not np.isfinite(removal):
                info.update(passed=False, reason="nonfinite_host_removal", removed_host_mm3=None)
                trials.append(info)
                continue
            info["removed_host_mm3"]=removal
            if removal<smallest:
                smallest=removal
                winner=result
                winner_parts=parts
        trials.append(info)
    final=winner if winner is not None else {"passed":False,"reason":"no_depth_combination_passed"}
    return dict(final,depth_trials=trials),winner_parts
