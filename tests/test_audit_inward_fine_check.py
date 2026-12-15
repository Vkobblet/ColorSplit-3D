from pathlib import Path
import runpy

import pytest
import trimesh as tr


def audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_inward_fine_check.py"))


def test_finer_raster_detects_strip_missed_at_coarse_canonical_phase(monkeypatch):
    a = audit(monkeypatch)
    src = tr.creation.box(extents=[4, 4, 4])
    shaved = tr.creation.box(extents=[3.85, 4, 4]).apply_translation([-.075, 0, 0])
    coarse = a["compare"](src, src, shaved, pitch=.4, phases=((0., 0.),))
    fine = a["compare"](src, src, shaved, pitch=.2, phases=a["RASTER_PHASES"])
    assert coarse[0]["new_missing"] == 0
    assert fine[0]["largest_new_mm2"] == pytest.approx(.8)
    assert a["gate"](fine) == "localized_silhouette_loss"


def test_span_check_keeps_missing_and_oversized_sections_distinct(monkeypatch):
    a = audit(monkeypatch)
    assert a["span_check"]([.6] * 5, [.72] * 5)["span_status"] == "within_limit"
    assert a["span_check"]([.6] * 5, [.6, .6, .8, .6, .6])["span_status"] == "outside_limit"
    assert a["span_check"]([.6] * 5, [.6, .6, None, .6, .6])["span_status"] == "unmeasured"
