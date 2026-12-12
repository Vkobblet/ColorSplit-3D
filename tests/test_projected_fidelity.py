import numpy as np
import pytest
import trimesh

from colorsplit.clearance_pocket import _frame
from colorsplit.projected_fidelity import count_depth_and_color_matches, measure
from colorsplit.visible_color import _raster


def box(size, at):
    return trimesh.creation.box(extents=size).apply_translation(at)


def truth(parts,direction="+Z"):
    merged=trimesh.util.concatenate(parts)
    ids,depth,origin=_raster(merged,_frame(direction),.5)
    labels=np.full(ids.shape,-1,dtype=int)
    labels[ids>=0]=np.searchsorted(np.cumsum([len(x.faces) for x in parts]),ids[ids>=0],side="right")
    return direction,labels,depth,origin


def test_known_insert_improves_original_color_for_exactly_its_visible_area():
    base=box([10,10,1],[0,0,0])
    inlay=box([2,4,1],[-1,0,1.1])
    refs=[truth([base,inlay])]
    r=measure(refs,base,(base,inlay),[0,1],.5)
    assert r["totals"]["gained"]==32
    assert r["totals"]["lost"]==r["totals"]["missing_result"]==r["totals"]["extra_result"]==0
    assert r["insert_label_precision"]==1.
    assert r["baseline_fraction"]==pytest.approx(.92)
    assert r["result_fraction"]==1. and r["gain_percentage_points"]==8.


def test_shared_grid_penalizes_missing_shape_and_reports_extra():
    correct=box([10,10,1],[0,0,0])
    shifted=correct.copy().apply_translation([5,0,0])
    r=measure([truth([correct])],correct,[shifted],[0],.5)
    assert r["totals"]["source"]==400
    assert r["totals"]["extra_result"]==r["totals"]["missing_result"]==200
    assert r["result_fraction"]==.5
    assert r["gain_percentage_points"]==-50.


def test_wrong_insert_color_is_not_rewarded_and_reports_spill():
    base=box([10,10,1],[0,0,0])
    overlay=box([2,4,1],[0,0,1])
    r=measure([truth([base])],base,[base,overlay],[0,1],.5)
    assert r["insert_label_precision"]==0.
    assert r["totals"]["lost"]==32
    assert r["totals"]["gained"]==0


def test_depth_gate_refuses_a_correct_label_on_the_wrong_surface():
    base=box([10,10,1],[0,0,0])
    inlay=box([2,4,1],[-1,0,1.1])
    misaligned=inlay.copy().apply_translation([0,0,2])
    r=measure([truth([base,inlay])],base,[base,misaligned],[0,1],.5)
    assert r["result_fraction"]==1.
    assert r["result_depth_and_color_fraction"]==pytest.approx(.92)
    assert r["totals"]["insert_matches_within_depth_tolerance"]==0


@pytest.mark.parametrize("shift", [(0, 0, 0), (0, 0, 2), (-5, 0, 0)])
def test_candidate_score_matches_report_with_depth_and_grid_changes(shift):
    base = box([10, 10, 1], [0, 0, 0])
    inlay = box([2, 4, 1], [-1, 0, 1.1])
    refs = [truth([base, inlay], direction) for direction in ("+Z", "-X")]
    parts = [base, inlay.copy().apply_translation(shift)]
    report = measure(refs, base, parts, [0, 1], .5)
    assert count_depth_and_color_matches(refs, base, parts, [0, 1], .5) == (
        report["totals"]["result_depth_and_color"])
