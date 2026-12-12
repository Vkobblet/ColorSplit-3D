import numpy as np
import pytest
import trimesh

from colorsplit.local_inlays import Patch, _sweep_blocked, combine_inlays


def base(height=5):
    return trimesh.creation.box(extents=[16,12,height])


def patch(x,height, direction="+Z"):
    return Patch(direction,np.ones((7,7),dtype=bool),np.full((7,7),height/2),
                 np.array([x,-1.2]),.4)


def test_separated_recesses_both_retain_local_stock_and_allow_full_assembly():
    r,parts=combine_inlays(base(),[patch(-5,5),patch(2,5)])
    assert r["passed"] and r["extraction_orders"]==[(1,2),(2,1)]
    assert r["pair_intersection_mm3"]==pytest.approx([0,0,0])
    assert max(r["final_core_floor_loss_mm3"]) < 1e-5
    assert not r["physical_print_verified"]
    assert len(parts)==3 and all(p.is_volume for p in parts)
    for result in r["patches"]:
        assert result["core_floor_retained_mm3"] == pytest.approx(result["core_floor_expected_mm3"])
        assert result["fit"]["requested_gap_mm"]==.25


def test_rejects_through_pocket_in_thin_stock():
    r,parts=combine_inlays(base(1.3),[patch(-5,1.3),patch(2,1.3)])
    assert not parts and not r["passed"]
    assert r["reason"]=="core_floor_not_continuous"


def test_rejects_two_overlapping_inserts_instead_of_silently_discarding_one():
    r,parts=combine_inlays(base(),[patch(-3,5),patch(-2,5)])
    assert not parts and not r["passed"]
    assert r["reason"] in ("combined_overlap","core_floor_not_continuous","no_original_joint_overlap")


def test_fixed_insert_interferes_between_endpoints():
    moving=trimesh.creation.box(extents=[2,2,2])
    fixed=moving.copy().apply_translation([0,0,5])
    assert _sweep_blocked(moving,fixed,"+Z",.25)
    assert not _sweep_blocked(moving,fixed,"-Z",.25)
