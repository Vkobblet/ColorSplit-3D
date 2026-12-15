from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh

from colorsplit.clearance_pocket import _frame
from colorsplit.face_sweep import face_envelope


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "spherical_sweep_bounds.py"))


def test_polyhedral_buffers_bound_euclidean_ball(monkeypatch):
    radius = .25
    inner, outer = _module(monkeypatch)["ball_bounds"](radius)
    assert np.linalg.norm(inner, axis=1).max() < radius
    hull = trimesh.convex.convex_hull(outer)
    assert np.einsum("ij,ij->i", hull.face_normals, hull.triangles[:, 0]).min() > radius


@pytest.mark.parametrize(("xy", "verdict"), [
    ((.585, .585), "verified_to_tolerance"),
    ((.540, .540), "insufficient_clearance"),
    ((.613, .0), "indeterminate"),
])
def test_corner_and_ambiguous_clearance(monkeypatch, xy, verdict):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    module = _module(monkeypatch)
    validate = runpy.run_path(str(bench / "audit_robot_clearance.py"))["validate_envelope"]
    moving = trimesh.creation.box(extents=[1., 1., 1.])
    block = trimesh.creation.box(extents=[.025, .025, 1.]).apply_translation([*xy, -2.])
    frame = _frame("-Z")
    if verdict == "verified_to_tolerance":
        cube = face_envelope(moving, frame, 5., .10)
        assert validate(cube, {"stop": block}, {})["status"] == "blocked"
    result = module["compare_round"](moving, frame, 5., .10, {"stop": block}, {})
    assert result["verdict"] == verdict


def test_final_pose_witness_does_not_depend_on_motion_direction(monkeypatch):
    bench = _module(monkeypatch)
    moving = trimesh.creation.box(extents=[1., 1., 1.])
    # Original boxes are disjoint at the installed pose; gap is .075 mm.
    neighbor = trimesh.creation.box(extents=[.2, .5, .5]).apply_translation([.675, 0., 0.])
    assert bench["compare_pose"](moving, .10, {"neighbor": neighbor}, {})["verdict"] == (
        "insufficient_clearance")
    assert bench["compare_pose"](moving, .05, {"neighbor": neighbor}, {})["verdict"] == (
        "no_witness_at_pose")


def test_final_pose_does_not_fill_a_concave_corner(monkeypatch):
    from colorsplit.face_sweep import boolean64

    bench = _module(monkeypatch)
    a = trimesh.creation.box(extents=[3., 1., 1.]).apply_translation([1., 0., 0.])
    b = trimesh.creation.box(extents=[1., 3., 1.]).apply_translation([0., 1., 0.])
    moving = boolean64("union", a, b)
    neighbor = trimesh.creation.box(extents=[.2, .2, .2]).apply_translation([1., 1., 0.])
    result = bench["compare_pose"](moving, .10, {"inside_hull_only": neighbor}, {})
    assert result["verdict"] == "no_witness_at_pose"
