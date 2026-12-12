import json
import subprocess
import sys

import numpy as np
import pytest
import trimesh

from colorsplit.clearance_pocket import DIRECTIONS, _frame, fit_pocket
from colorsplit.engine import _intersect


def shapes():
    base = trimesh.creation.box(extents=[12,10,6])
    insert = trimesh.creation.box(extents=[2,2,4]).apply_translation([0,0,3])
    return base,insert


@pytest.mark.parametrize("gap",[.1,.2,.3,.4])
def test_clearance_is_continuous_and_base_keeps_its_shape_budget(gap):
    base,insert = shapes()
    d,host = fit_pocket(base,insert,"+Z",gap=gap)
    assert d["passed"] and d["reason"] == "digital_pair_only"
    assert host.is_volume
    assert d["swept_gap_envelope_intersection_mm3"] < 1e-5
    assert d["assembled_overlap_mm3"] < 1e-5
    assert d["original_overlap_mm3"] == pytest.approx(8.)
    assert .01 < d["removed_host_fraction"] < .04
    for fraction in np.linspace(0,1,13):
        nudged = insert.copy().apply_translation([gap,0,fraction*d["extraction_travel_mm"]])
        assert _intersect(host,nudged) < 1e-5


@pytest.mark.parametrize("direction",DIRECTIONS)
def test_rotation_preserves_pocket_and_clearance_in_all_frames(direction):
    a,b = shapes()
    frame = np.eye(4)
    frame[:3,:3] = _frame(direction)
    result,_ = fit_pocket(a.apply_transform(frame),b.apply_transform(frame),direction)
    assert result["passed"] and result["original_overlap_mm3"] == pytest.approx(8.)


def test_refuses_a_cut_that_takes_too_much_host_or_disconnects_it():
    a,b = shapes()
    refused,piece = fit_pocket(a,b,"+Z",removal_budget=.005)
    assert not refused["passed"] and piece is None
    assert refused["reason"] == "host_removal_budget_exceeded"
    b = trimesh.creation.box(extents=[2,20,20])
    refused,piece = fit_pocket(a,b,"+Z")
    assert not refused["passed"] and piece is None
    assert refused["reason"] == "host_not_single_solid_after_cut"


def test_scene_pocket_is_diagnostic_and_does_not_write_parts(tmp_path):
    a,b = shapes()
    scene = trimesh.Scene([a.apply_scale(.001),b.apply_scale(.001)])
    path = tmp_path / "synthetic.glb"
    path.write_bytes(scene.export(file_type="glb"))
    run = subprocess.run([sys.executable,"-m","colorsplit","inspect",str(path),"--size","12",
                          "--joint","1","2"],check=True,capture_output=True,text=True)
    rep = json.loads(run.stdout)
    assert rep["status"] == "diagnostic_only"
    assert not rep["print_files_exported"]
    assert not rep["pocket_trial"]["other_groups_checked"]
    assert any(d["passed"] for d in rep["pocket_trial"]["directions"])
    assert list(tmp_path.iterdir()) == [path]
