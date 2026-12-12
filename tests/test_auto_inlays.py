import numpy as np
import pytest
import trimesh

from colorsplit.auto_inlays import Candidate,choose_two
from colorsplit.clearance_pocket import _frame
from colorsplit.local_inlays import Patch
from colorsplit.projected_fidelity import measure
from colorsplit.visible_color import _raster


def big_host():
    return trimesh.creation.box(extents=[16,12,4])


def loc(x, *, area=8., name="", label=1, z=2.):
    return Candidate(name,Patch("+Z",np.ones((7,7),dtype=bool),np.full((7,7),z),
                                np.array([x,-1.2]),.4),label,area)


def test_largest_failed_location_does_not_prevent_alternative_layout():
    choices=[loc(-5,name="left"),loc(2,name="right",label=2),loc(0,area=40.,name="not-on-host",z=12.)]
    r,p,colors=choose_two(big_host(),choices,nonconvex=True)
    assert r["passed"] and len(p)==3
    assert set(r["selected_patches"])=={"left","right"}
    assert set(colors)=={1,2}
    assert r["screened_candidates"][0]["trials"][0]["reason"]=="host_surface_not_close"
    assert not r["physical_print_verified"]


def test_lone_candidate_does_not_become_a_successful_assembly():
    r,p,colors=choose_two(big_host(),[loc(-5,name="left")])
    assert not p and not colors and not r["passed"]
    assert r["paired_attempts"]==[]


def test_two_separated_inlays_must_improve_measured_color_over_one():
    host = big_host()
    pitch = .4
    ids, depth, origin = _raster(host, _frame("+Z"), pitch)
    labels = np.where(ids >= 0, 0, -1)
    candidates = []
    for label, column in enumerate((5, 25), 1):
        labels[12:19, column:column+7] = label
        patch = Patch("+Z", np.ones((7, 7), dtype=bool),
                      depth[12:19, column:column+7], origin + pitch*np.array([column, 12]), pitch)
        candidates.append(Candidate(str(label), patch, label, 49*pitch**2))

    def score(parts, colors):
        return measure([("+Z", labels, depth, origin)],host,parts,[0,*colors],pitch)[
            "totals"]["result_depth_and_color"]

    report, parts, colors = choose_two(host,candidates,score=score,nonconvex=True)
    assert report["passed"] and len(parts) == 3 and set(colors) == {1, 2}
    pair_matches = score(parts, colors)
    best_single = report["best_single_depth_and_color_matches"]
    assert best_single < pair_matches <= labels.size
    assert report["gain_over_best_single_pixels"] == pair_matches - best_single

    labels[labels == 2] = 0
    report, parts, _ = choose_two(host,candidates,score=score,nonconvex=True)
    assert not parts and report["reason"] == "no_visible_gain_over_single"


def test_conflicting_pockets_are_rejected_before_projection_scoring():
    candidates = [loc(-3,name="left"),loc(-3,name="same-place",label=2)]

    def score(parts, _):
        assert len(parts) == 2, "A geometrically rejected pair must never be scored."
        return 10

    report, parts, _ = choose_two(big_host(),candidates,score=score,nonconvex=True)
    assert not parts and report["reason"] == "no_joint_candidate_passed"
    assert len(report["paired_attempts"]) == 2


def test_refuse_unbounded_depth_and_location_sets():
    with pytest.raises(ValueError,match="cut depths"):
        choose_two(big_host(),[],depths=[.5,.7,.9])
    with pytest.raises(ValueError,match="candidate locations"):
        choose_two(big_host(),[loc(0)]*37)


def test_auto_cli_and_body_pitch_work_together(tmp_path):
    import json
    import subprocess
    import sys
    from test_projected_uv import fixture
    p=fixture(tmp_path,solid=True)
    r=subprocess.run([sys.executable,"-m","colorsplit","color-patches",str(p),
                      "--size","10","--auto-inlays","--inlay-selection","coverage",
                      "--body-pitch",".45","--sample-uv"],
                     check=True,capture_output=True,text=True)
    result=json.loads(r.stdout)
    assert not result["physical_inserts_created"]
    assert result["inlay_trial"]["reason"]=="no_joint_candidate_passed"
    assert result["inlay_trial"]["paired_attempts"]==[]
    assert result["inlay_trial"]["visible_source_pixels"]>0
