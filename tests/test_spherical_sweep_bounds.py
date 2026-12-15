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
