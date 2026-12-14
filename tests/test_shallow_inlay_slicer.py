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
