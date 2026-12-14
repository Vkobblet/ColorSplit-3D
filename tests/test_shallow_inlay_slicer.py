from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh


def load_audit(monkeypatch, file):
    root = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(root))
    return runpy.run_path(str(root / file))


def test_bed_orientation_roundtrips_and_preserves_cut_axis(monkeypatch):
    stage = load_audit(monkeypatch, "stage_shallow_inlay_slicer.py")
    part = trimesh.creation.box(extents=[6, 6, .5])
    axis = np.array([0., .6, .8])
    world = part.copy().apply_transform(np.linalg.inv(stage["face_rotation"](axis)))
    world.apply_translation([1, 7, 3])
    bed, restore = stage["bed_frame"](world, axis)
    assert bed.bounds[0, 2] == pytest.approx(0)
    assert bed.extents == pytest.approx([6, 6, .5])
    assert np.allclose(bed.apply_transform(restore).vertices, world.vertices, atol=1e-8, rtol=0)


def test_outer_wall_layer_count_excludes_startup_travel_and_support(monkeypatch):
    audit = load_audit(monkeypatch, "audit_shallow_inlay_slices.py")
    words = """; FEATURE: Outer wall
G1 X1 Y2 E1
; CHANGE_LAYER
; FEATURE: Support
G1 X1 Y2 E1
; FEATURE: Outer wall
G1 X1 Y2
G1 X1 Y2 E-1
; CHANGE_LAYER
; FEATURE: Outer wall
G1 X1 Y2 E1
; filament end gcode
G1 X1 Y2 E1
; use_relative_e_distances = 1"""
    assert audit["outer_wall_layers"](words) == 1
    with pytest.raises(ValueError, match="relative"):
        audit["outer_wall_layers"](words.replace("= 1", "= 0"))


def test_pockets_register_oblique_linear_paths_and_clip_finite_depth(monkeypatch):
    audit = load_audit(monkeypatch, "audit_shallow_pocket_paths.py")
    frame = trimesh.transformations.rotation_matrix(np.pi / 4, (1, 0, 0))
    frame[:3, 3] = [32., 20., 4.]
    local = np.array([[[-3, 0, .3], [3, 0, .3]],
                      [[-3, 0, -.2], [3, 0, -.2]],
                      [[-3, 0, .55], [3, 0, .55]],
                      [[-3, 2, .3], [3, 2, .3]]])
    world = trimesh.transform_points(local.reshape(-1, 3), frame).reshape(-1, 2, 3)
    assert audit["probe"](world, np.linalg.inv(frame), .5) == {"core": 1, "below_floor": 1}
    assert audit["probe"]([], np.eye(4), .5) == {"core": 0, "below_floor": 0}


def test_pocket_probe_rejects_arc_in_print_body_and_separates_roles(monkeypatch):
    audit = load_audit(monkeypatch, "audit_shallow_pocket_paths.py")
    gcode = """G90
M83
; CHANGE_LAYER
G1 X1 Y2 Z.2
; FEATURE: Support interface
G1 X2 E.2
; FEATURE: Inner wall
G1 Y3 E.2
G1 X3 E-.3
; filament end gcode
; use_relative_e_distances = 1"""
    counts = audit["lines_by_role"](gcode)
    assert counts["support"] == [((1, 2, .2), (2, 2, .2))]
    assert counts["model"] == [((2, 2, .2), (2, 3, .2))]
    with pytest.raises(ValueError, match="unsupported"):
        audit["lines_by_role"](gcode.replace("G1 Y3", "G3 Y3"))
    with pytest.raises(ValueError, match="unexpected"):
        audit["lines_by_role"](gcode.replace("Inner wall", "Unknown"))
