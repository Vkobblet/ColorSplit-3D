from pathlib import Path
import runpy

import pytest
import trimesh


def test_uv_trial_shape_audits_exterior_and_rejects_overlap(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    measure = runpy.run_path(str(folder / "audit_uv_trial_shape.py"))["measure_parts"]
    source = trimesh.creation.box(extents=[9, 3, 3])
    parts = [trimesh.creation.box(extents=[3, 3, 3]).apply_translation([x, 0, 0])
             for x in (-3, 0, 3)]
    result = measure(source, parts)
    assert result["status"] == "measured"
    assert result["projection"]["source_depth_match"] == 1
    assert result["surface"]["union_to_raw_source"]["p95_mm"] == pytest.approx(0, abs=1e-8)

    parts[2].apply_translation([3, 0, 0])
    assert measure(source, parts)["projection"]["source_depth_match"] < 1

    parts[2].apply_translation([-4, 0, 0])
    blocked = measure(source, parts)
    assert blocked["status"] == "positive_intersection"
    assert max(blocked["overlaps_mm3"]) == pytest.approx(9)
    assert "projection" not in blocked
