from pathlib import Path
import runpy

import pytest
import trimesh

from colorsplit import engine


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "audit_robot_pair_overlap.py"))


@pytest.mark.parametrize("keep", [0, 1])
def test_trimming_overlapping_boxes_preserves_union(monkeypatch, keep):
    bench = _module(monkeypatch)
    a = trimesh.creation.box(extents=[2., 2., 2.])
    b = a.copy().apply_translation([1., 0., 0.])
    parts = bench["trim_pair"](a, b, keep)
    assert parts[keep] is (a, b)[keep]
    assert all(engine._one(p) for p in parts)
    assert engine._intersect(*parts) < 1e-5
    assert sum(p.volume for p in parts) == pytest.approx(12.)
    for row in bench["appearance"]((a, b), parts):
        assert row["silhouette_changes"] == row["depth_changes"] == 0
        assert (row["owner_changes"] > 0) == (keep == 1)


def test_withdrawal_reports_blocked_and_clear_for_contacting_boxes(monkeypatch):
    bench = _module(monkeypatch)
    a = trimesh.creation.box()
    b = a.copy().apply_translation([1., 0., 0.])
    result = bench["sampled_withdrawal"](a, b, steps=32)
    rows = {r["direction"]: r for r in result["paths"]}
    assert rows[-1, 0, 0]["status"] == "sampled_clear"
    assert rows[1, 0, 0]["status"] == "collision"
