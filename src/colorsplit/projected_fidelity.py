"""Measure label matches in registered six-view projections, not exact texture or pigment."""
import numpy as np
import trimesh

_DEPTH_TOLERANCE_MM=.5

from .clearance_pocket import _frame
from .visible_color import _raster


def _shared_grid(origin, shape, axes, pitch, vertices):
    nx,ny=shape[1],shape[0]
    points=(vertices @ axes)[:,:2]
    pad0=np.maximum(0,np.ceil((origin-points.min(axis=0))/pitch).astype(int))
    end=origin+pitch*(np.array([nx,ny])-1)
    pad1=np.maximum(0,np.ceil((points.max(axis=0)-end)/pitch).astype(int))
    dims=np.array([nx,ny])+pad0+pad1
    return (origin-pitch*pad0,tuple(dims)),((pad0[1],pad1[1]),(pad0[0],pad1[0]))


def _project_result(refs, baseline, parts, labels, pitch):
    if len(parts)!=len(labels) or not len(parts):
        raise ValueError("A projected score needs one color label per solid.")
    result_mesh=trimesh.util.concatenate(parts)
    limits=np.cumsum([len(p.faces) for p in parts])
    verts=np.concatenate((baseline.vertices,result_mesh.vertices))
    for direction,src,zsource,origin in refs:
        axes=_frame(direction)
        grid,padding=_shared_grid(origin,src.shape,axes,pitch,verts)
        src=np.pad(src,padding,constant_values=-1)
        zsource=np.pad(zsource,padding,constant_values=-np.inf)
        original=src>=0
        rendered,zout,_ = _raster(result_mesh,axes,pitch,grid=grid)
        shown=rendered>=0
        labelled=np.searchsorted(limits,rendered[shown],side="right")
        output=np.full(src.shape,-1,dtype=np.int16)
        output[shown]=np.asarray(labels)[labelled]
        insert=np.zeros(src.shape,bool)
        insert[shown]=labelled>0
        match=original&shown&(src==output)
        common=original&shown
        within=np.zeros(src.shape,bool)
        within[common]=np.abs(zsource[common]-zout[common])<=_DEPTH_TOLERANCE_MM
        yield direction,axes,grid,src,zsource,zout,original,shown,insert,match,common,within


def count_depth_and_color_matches(refs, baseline, parts, labels, pitch):
    """Score the candidate on the same grids as the full report."""
    source_pixels = matches = 0
    for _,_,_,_,_,_,original,_,_,match,_,within in _project_result(refs,baseline,parts,labels,pitch):
        source_pixels += np.count_nonzero(original)
        matches += np.count_nonzero(match & within)
    if not source_pixels:
        raise ValueError("No reference pixels for projected color score.")
    return int(matches)


def measure(refs, baseline, parts, labels, pitch):
    """Use original visible pixels as denominator; missing geometry is a mismatch."""
    views=[]
    totals=dict(source=0, baseline_matches=0, result_matches=0, gained=0,lost=0,
                inserts_on_source=0, insert_matches=0, missing_result=0, extra_result=0,
                baseline_depth_and_color=0, result_depth_and_color=0,
                insert_matches_within_depth_tolerance=0)
    for (direction,axes,grid,src,zsource,zout,original,shown,insert,match,common,within
         ) in _project_result(refs,baseline,parts,labels,pitch):
        base,zbase,_ = _raster(baseline,axes,pitch,grid=grid)
        base_match=original&(base>=0)&(src==labels[0])
        common_base=original&(base>=0)
        within_base=np.zeros(src.shape,bool)
        within_base[common_base]=np.abs(zsource[common_base]-zbase[common_base])<=_DEPTH_TOLERANCE_MM
        metrics=dict(source=int(original.sum()),baseline_matches=int(base_match.sum()),
                     result_matches=int(match.sum()),gained=int((match&~base_match).sum()),
                     lost=int((base_match&~match).sum()),inserts_on_source=int((insert&original).sum()),
                     insert_matches=int((insert&match).sum()),missing_result=int((original&~shown).sum()),
                     extra_result=int((shown&~original).sum()),
                     baseline_depth_and_color=int((base_match&within_base).sum()),
                     result_depth_and_color=int((match&within).sum()),
                     insert_matches_within_depth_tolerance=int((insert&match&within).sum()))
        for k,v in metrics.items():
            totals[k]+=v
        views.append(dict(direction=direction,**metrics,depth_p95_mm=(
            float(np.quantile(np.abs(zsource[common]-zout[common]),.95)) if common.any() else None)))
    if not totals["source"]:
        raise ValueError("No reference pixels for projected color score.")
    return dict(totals=totals,views=views,baseline_fraction=totals["baseline_matches"]/totals["source"],
                result_fraction=totals["result_matches"]/totals["source"],
                gain_percentage_points=100*(totals["result_matches"]-totals["baseline_matches"])/totals["source"],
                depth_tolerance_mm=_DEPTH_TOLERANCE_MM,
                baseline_depth_and_color_fraction=totals["baseline_depth_and_color"]/totals["source"],
                result_depth_and_color_fraction=totals["result_depth_and_color"]/totals["source"],
                insert_label_precision=(totals["insert_matches"]/totals["inserts_on_source"]
                                        if totals["inserts_on_source"] else None),
                basis="opaque per-face coarse labels on six registered views; pixels repeat across views")
