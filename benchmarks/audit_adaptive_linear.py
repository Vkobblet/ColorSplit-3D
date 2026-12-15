"""QA-only refinement of one already-clipped glTF bilinear patch."""
import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np

from audit_linear_cells import (
    EPS_RGB, SIMPLEX, TOL, affine, area2, clip, decode, encode, lerp4,
)


def subdivide(patch, u, v, texels, target, *, max_depth, max_nodes, include_bary=False):
    """Bound every leaf. Uniform insufficient bounds cannot vote a patch through."""
    if not isinstance(max_depth,int) or max_depth < 0:
        raise ValueError("Nonnegative integer depth required")
    if not isinstance(max_nodes,int) or max_nodes < 0:
        raise ValueError("Nonnegative integer node budget required")
    if not area2(patch):
        raise ValueError("Expected a patch with positive barycentric area")
    pending = [(patch, 0)]
    visited = 0
    deepest = 0
    leaf_upper = 0.
    inconclusive = False
    while pending:
        if visited == max_nodes:
            return dict(status="unverified_budget", visited=visited,
                        pending=len(pending), deepest=deepest)
        poly, depth = pending.pop()
        visited += 1
        deepest = max(deepest, depth)
        xs = [affine(u,p) for p in poly]
        ys = [affine(v,p) for p in poly]
        xmin,xmax,ymin,ymax = min(xs),max(xs),min(ys),max(ys)
        if not (0 <= xmin <= xmax <= 1 and 0 <= ymin <= ymax <= 1):
            raise ValueError("Expected one pre-clipped bilinear cell")
        rect = np.array([encode(lerp4(texels,float(x),float(y))) for x,y in
                         product((xmin,xmax),(ymin,ymax))])
        lo = np.ceil(rect.min(axis=0)-.5-EPS_RGB)
        hi = np.floor(rect.max(axis=0)+.5+EPS_RGB)
        upper = float(np.linalg.norm(np.maximum(abs(lo-target),abs(hi-target))))
        if upper <= TOL:
            leaf_upper = max(leaf_upper,upper)
            continue
        mid = tuple(sum(p[k] for p in poly)/len(poly) for k in (0,1))
        for point in (mid, *[tuple((a+b)/2 for a,b in zip(p,mid)) for p in poly]):
            x,y = affine(u,point),affine(v,point)
            rgb = encode(lerp4(texels,float(x),float(y)))
            lo = np.ceil(rgb-.5-EPS_RGB)
            hi = np.floor(rgb+.5+EPS_RGB)
            lower = float(np.linalg.norm(np.maximum(0,np.maximum(lo-target,target-hi))))
            if lower > TOL:
                witness = dict(status="loss_witness",visited=visited,deepest=deepest,
                            uv=[float(x),float(y)],witness_rgb=np.rint(rgb).astype(int).tolist(),
                            witness_lower=lower)
                if include_bary:
                    witness["bary_exact"] = point
                return witness
        width,height = xmax-xmin,ymax-ymin
        if depth == max_depth or not max(width,height):
            inconclusive = True
            leaf_upper = max(leaf_upper,upper)
            continue
        values, edge = (u,(xmin+xmax)/2) if width >= height else (v,(ymin+ymax)/2)
        left,right = clip(poly,values,edge),clip(poly,[-a for a in values],-edge)
        # Exact rational area conservation guards against an unexamined child.
        a,b = area2(left),area2(right)
        if not a or not b or a+b != area2(poly):
            raise AssertionError("Unexpected empty child or incomplete refinement")
        pending.extend(((right,depth+1),(left,depth+1)))
    return dict(status="unverified_bound" if inconclusive else "bounded",
                visited=visited,deepest=deepest,max_leaf_upper=leaf_upper)


def dense_oracle(u,v,pixels,target):
    # Dense sampling is a cross-check, not an upper bound. Avoid implementation
    # lerp/UV clip helpers by evaluating four explicit texture weights.
    n=256
    bary=np.array([(n-i-j,i,j) for i in range(n+1) for j in range(n+1-i)])/n
    x=bary @ [float(a) for a in u]
    y=bary @ [float(a) for a in v]
    coeff=np.column_stack(((1-x)*(1-y),x*(1-y),(1-x)*y,x*y))
    rgb=np.rint(encode(coeff @ decode(pixels)))
    return float(np.linalg.norm(rgb-target,axis=1).max())


def run(u,v,pixels,target,*,depth=8,budget=1023):
    return subdivide(SIMPLEX,u,v,decode(pixels),np.array(target),
                     max_depth=depth,max_nodes=budget)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    arg = parser.parse_args()
    # RGB order is c00, c10, c01, c11. Patch coordinates are within one cell.
    line=(F(0),F(1),F(0))
    axis_y=(F(0),F(0),F(1))
    fixed=(F(0),)*3
    target=[100,100,100]
    pair=[[122,100,100],[100,122,100]]
    fixtures={
        "correlated_rank_one":(line,fixed,pair*2,target),
        "correlated_rank_two":(line,axis_y,[*pair,[121,100,104],[100,121,104]],target),
        "interior_peak_large":(line,line,[[100]*3,[200]*3,[200]*3,[100]*3],target),
        "interior_peak_narrow":(line,line,[[100,100,100],[148,100,100],[148,100,100],[100,100,100]],target),
        "flat_rank_zero":(fixed,fixed,[[100]*3]*4,target),
        "constant_above_threshold":(fixed,fixed,[[125,100,100]]*4,target),
    }
    out={}
    for name,args in fixtures.items():
        coarse=run(*args,depth=0)
        refined=run(*args)
        dense=dense_oracle(*args)
        out[name]=dict(coarse=coarse,refined=refined,dense_max=dense)
        assert not (refined["status"]=="bounded" and dense>TOL)
    for name in ("correlated_rank_one","correlated_rank_two"):
        assert out[name]["coarse"]["status"]=="unverified_bound"
        assert out[name]["refined"]["status"]=="bounded"
        assert out[name]["dense_max"] <= out[name]["refined"]["max_leaf_upper"]
    assert out["flat_rank_zero"]["refined"]["visited"]==1
    assert out["constant_above_threshold"]["refined"]["status"]=="loss_witness"
    assert out["interior_peak_large"]["refined"]["status"]=="loss_witness"
    assert out["interior_peak_narrow"]["coarse"]["status"]=="unverified_bound"
    assert out["interior_peak_narrow"]["refined"]["status"]=="loss_witness"
    assert out["interior_peak_narrow"]["dense_max"] > TOL

    args=fixtures["correlated_rank_two"]
    n=out["correlated_rank_two"]["refined"]["visited"]
    out["budget_probe"]=[run(*args,budget=b) for b in (0,1,n-1,n)]
    assert [r["status"] for r in out["budget_probe"]]==3*["unverified_budget"]+["bounded"]
    out["depth_probe"]=run(*args,depth=1)
    assert out["depth_probe"]["status"]=="unverified_bound"

    # Fixed workload: 64 independent UV patches (rank 2, triangle clipped inside
    # one texel cell), varied deterministic slopes and channel strengths.
    jobs=[]
    for i in range(64):
        v_shift = F(i % 8, 24)
        v = (v_shift,v_shift,F(1))
        a = 119+i%4
        jobs.append((line,v,[[a,100,100],[100,a,100],[a-1,100,104],[100,a-1,104]],target))
    summary=[]
    for d in (0,8):
        timings=[]
        for _ in range(3):
            start=perf_counter()
            results=[run(*args,depth=d) for args in jobs]
            timings.append(perf_counter()-start)
        counts={status:sum(r["status"]==status for r in results)
                for status in sorted({r["status"] for r in results})}
        summary.append(dict(depth=d,status_counts=counts,
                            total_nodes=sum(r["visited"] for r in results),
                            median_seconds=round(median(timings),5)))
    dense_pass=sum(dense_oracle(*args)<=TOL for args in jobs)
    assert dense_pass==len(jobs)
    assert summary[1]["status_counts"]=={"bounded":len(jobs)}
    out["batch"]=dict(jobs=len(jobs),dense_pass=dense_pass,results=summary)
    # Fixed-seed holdout: arbitrary rank-two UV triangles and nearby palette
    # levels; witnesses are replayed independently, not inferred from dense maxima.
    rng=np.random.default_rng(2026121502)
    holdout={"dense_within":0,"dense_above":0,"decisions":{},"witness_replays":0}
    for _ in range(32):
        u,v = [[F(int(x),64) for x in row] for row in rng.integers(0,65,(2,3))]
        while (u[1]-u[0])*(v[2]-v[0])==(u[2]-u[0])*(v[1]-v[0]):
            u,v = [[F(int(x),64) for x in row] for row in rng.integers(0,65,(2,3))]
        a=int(rng.integers(10,31))
        tex=rng.integers(100-a,101+a,(4,3))
        d=dense_oracle(u,v,tex,target)
        result=run(u,v,tex,target)
        status=result["status"]
        holdout["dense_within" if d<=TOL else "dense_above"] += 1
        counts=holdout["decisions"]
        counts[status]=counts.get(status,0)+1
        assert not (status=="bounded" and d>TOL)
        if status=="loss_witness":
            x,y=result["uv"]
            weights=np.array([(1-x)*(1-y),x*(1-y),(1-x)*y,x*y])
            rgb=np.rint(encode(weights @ decode(tex))).astype(int)
            assert result["witness_rgb"]==rgb.tolist()
            assert np.linalg.norm(rgb-target)>TOL
            holdout["witness_replays"]+=1
    assert min(holdout["dense_within"],holdout["dense_above"])>0
    out["rank_two_holdout"]=holdout
    with arg.out.open("x") as f:
        json.dump(out,f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps(out,sort_keys=True))


if __name__=="__main__":
    main()
