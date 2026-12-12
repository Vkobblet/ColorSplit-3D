"""Conservative bounded search across distinct projected candidate locations."""
from dataclasses import dataclass
from itertools import combinations

from .local_inlays import Patch, carve_patch, combine_inlays


@dataclass
class Candidate:
    name: str
    patch: Patch
    label: int
    nominal_area: float


def choose_two(host,candidates,*,depths=(.7,.5),nonconvex=False):
    """Screen candidates alone before attempting a bounded joint layout."""
    depths=tuple(sorted(set(depths),reverse=True))
    if not 1<=len(depths)<=2 or any(not .25<=d<=1.5 for d in depths):
        raise ValueError("Automatic placement accepts 1–2 cut depths in [0.25, 1.5] mm.")
    if len(candidates)>36:
        raise ValueError("Too many candidate locations.")
    ranked=sorted(candidates,key=lambda c:(-c.nominal_area,c.name))
    # Prefer broad coverage of views before spending budget on tiny nearby
    # candidates in one view. Distinct views can still see the same surface.
    early=[];later=[];seen=set()
    for c in ranked:
        d=c.patch.direction
        (early if d not in seen else later).append(c)
        seen.add(d)
    checked=[];viable=[]
    for c in (early+later)[:12]:
        trials=[]
        for depth in depths:
            try:
                trial,base,*_=carve_patch(host,host,c.patch,nonconvex=nonconvex,
                                         cut_depth=depth,min_insert_core=.45)
            except (ValueError,RuntimeError) as error:
                trial={"passed":False,"reason":"invalid_trial","detail":str(error)}
                base=None
            trials.append(dict(depth_mm=depth,passed=trial["passed"],reason=trial["reason"]))
            if base is not None:
                viable.append((c,depth))
                break
        checked.append(dict(candidate=c.name,area_mm2=c.nominal_area,trials=trials))
    offers=list(combinations(viable,2))
    offers.sort(key=lambda t:(t[0][0].label==t[1][0].label,-sum(x[0].nominal_area for x in t),
                             tuple(x[0].name for x in t)))
    attempts=[];best=None;parts_selected=();labels_selected=()
    for pair in offers[:6]:
        for order in (pair,pair[::-1]):
            if len(attempts)>=8:
                break
            cands,sizes=zip(*order)
            try:
                result,parts=combine_inlays(host,[c.patch for c in cands],depths=sizes,
                                            min_insert_core=.45,nonconvex=nonconvex)
            except (ValueError,RuntimeError) as error:
                result={"passed":False,"reason":"invalid_trial","detail":str(error)}
                parts=()
            names=[c.name for c in cands]
            attempts.append(dict(candidates=names,depths_mm=sizes,passed=result["passed"],
                                 reason=result["reason"]))
            if parts:
                best=result
                best["selected_patches"]=names
                parts_selected=parts
                labels_selected=tuple(c.label for c in cands)
                break
        if best is not None or len(attempts)>=8:
            break
    if best is None:
        best=dict(passed=False,reason="no_joint_candidate_passed")
    return dict(best,screened_candidates=checked,paired_attempts=attempts),parts_selected,labels_selected
