from pathlib import Path
import runpy

import pytest
import trimesh

from colorsplit.io import load_model


def load_audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_pocket_floor_attribution.py"))


def test_floor_metric_separates_missing_stock_from_added_cut(monkeypatch):
    audit = load_audit(monkeypatch)
    floor = trimesh.creation.box(extents=[4, 4, 1])
    raw = trimesh.creation.box(extents=[3, 4, 1])
    cut = trimesh.creation.box(extents=[2, 4, 1])
    r = audit["floor_attribution"](raw, cut, floor)
    assert r["target_floor_mm3"] == pytest.approx(16)
    assert r["missing_in_source_mm3"] == pytest.approx(4)
    assert r["removed_by_cut_mm3"] == pytest.approx(4)
    assert r["after_minus_before_mm3"] == pytest.approx(-4)


def test_refused_floor_still_records_before_and_after_stock(monkeypatch, tmp_path):
    audit = load_audit(monkeypatch)
    path = tmp_path / "frame.glb"
    audit["generate"](path, 37, shear_deg=45, spin_deg=29)
    model = load_model(path, capture_uv=True)
    records = [audit["capture_cut"](model, n, .4, 0.) for n, _ in audit["discover"](model, .4)]
    refused = [r for r, parts in records if parts is None]
    assert refused
    assert any(r["outcome"] == "core_floor_not_continuous"
               and r["target_floor_mm3"] > r["present_after_mm3"] + 1e-4 for r in refused)
