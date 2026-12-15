from pathlib import Path
import runpy

import numpy as np
import trimesh

from colorsplit.clearance_pocket import _frame
from colorsplit.face_sweep import face_envelope


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "audit_robot_clearance.py"))


def test_sweep_finds_blocker_away_from_start_and_end_pose(monkeypatch):
    audit = _module(monkeypatch)
    moving = trimesh.creation.box(extents=[1., 1., 1.])
    obstruction = trimesh.creation.box(extents=[.2, .2, .08]).apply_translation([0, 0, -2.])
    assert not audit["bounds_touch"](moving.bounds, obstruction.bounds)
    assert not audit["bounds_touch"](moving.copy().apply_translation([0, 0, -5]).bounds, obstruction.bounds)
    cage = face_envelope(moving, _frame("-Z"), 6., .1)
    result = audit["validate_envelope"](cage, {"known": obstruction}, {})
    assert result["status"] == "blocked"
    assert result["blocking_neighbors"][0]["volume_mm3"] > 0


def test_unresolved_bounds_are_not_treated_as_clear(monkeypatch):
    audit = _module(monkeypatch)
    moving = trimesh.creation.box(extents=[1., 1., 1.])
    cage = face_envelope(moving, _frame("-Z"), 6., .1)
    far = np.array([[5., 5., -2.], [6., 6., -1.]])
    crossing = np.array([[-.1, -.1, -2.], [.1, .1, -2.]])
    assert audit["validate_envelope"](cage, {}, {"far": far})["status"] == "clear_in_model"
    result = audit["validate_envelope"](cage, {}, {"open": crossing})
    assert result == dict(status="unknown", blocking_neighbors=[], unresolved_neighbors=["open"])
