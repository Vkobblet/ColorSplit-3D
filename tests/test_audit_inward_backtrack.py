from pathlib import Path
import runpy

import pytest
import trimesh as tr


def audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_inward_backtrack.py"))


def test_new_silhouette_loss_is_not_canceled_by_recovered_hits(monkeypatch):
    a = audit(monkeypatch)
    raw = tr.creation.box(extents=[4, 4, 4])
    left = tr.creation.box(extents=[3, 4, 4]).apply_translation([-.5, 0, 0])
    right = left.copy().apply_translation([1, 0, 0])
    comparison = a["compare"](raw, left, right, pitch=.25)
    assert all(r["new_missing"] == r["recovered"] > 0 for r in comparison)
    assert comparison[0]["largest_new_mm2"] == pytest.approx(4.)
    assert all(r["largest_new_mm2"] > .64 for r in comparison)
    assert a["gate"](comparison) == "localized_silhouette_loss"


def test_backtrack_gate_checks_each_phase_and_requires_measured_improvement(monkeypatch):
    a = audit(monkeypatch)
    ok = dict(depth_gain=.03, before_p95_mm=1., after_p95_mm=.85, largest_new_mm2=.64)
    assert a["gate"]([ok, ok]) == "diagnostic_pass"
    assert a["gate"]([ok, dict(ok, depth_gain=.01)]) == "insufficient_depth_improvement"
    assert a["gate"]([ok, dict(ok, after_p95_mm=1.1)]) == "insufficient_depth_improvement"
    assert a["gate"]([ok, dict(ok, largest_new_mm2=.8)]) == "localized_silhouette_loss"
    assert a["gate"]([ok, dict(ok, depth_gain=None)]) == "unmeasured"


def test_degenerate_host_is_rejected_before_nearest_point_search(monkeypatch):
    a = audit(monkeypatch)
    raw = tr.creation.box()
    bad = raw.copy()
    i, j, _ = bad.faces[0]
    bad.vertices[i] = bad.vertices[j]
    monkeypatch.setattr(a["engine"], "_prepared", lambda *args: (bad, "voxel_close_fill"))
    monkeypatch.setitem(a["assess"].__globals__, "inward_targets",
                        lambda *args: pytest.fail("nearest-point search must not run"))
    rows, selected = a["assess"](raw, .6, False)
    assert selected is None and len(rows) == 1
    assert rows[0]["status"] == "degenerate_host"
    assert rows[0]["host_bad_faces"] >= 1
