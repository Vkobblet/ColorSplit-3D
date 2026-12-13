from pathlib import Path
import runpy

import pytest
import trimesh as tr

MODULE = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks" / "audit_solid_union.py"))
diagnose = MODULE["diagnose"]


def test_overlapping_shells_expose_raw_buried_surfaces():
    a = tr.creation.box()
    b = tr.creation.box().apply_translation([.75, .15, .16])
    report, solid = diagnose(tr.util.concatenate([a, b]), target_mm=1.75, samples=512)
    assert report["status"] == "single_union_diagnostic"
    assert report["positive_shells"] == 2
    assert solid.is_volume and len(solid.split()) == 1
    assert solid.volume == pytest.approx(2 - .25 * .85 * .84)
    distances = report["distance_to_nearest_surface"]
    assert distances["raw_source_to_union"]["max_mm"] > .05
    assert distances["union_to_raw_source"]["max_mm"] < 1e-6


def test_disjoint_open_and_inward_shells_not_promoted():
    a = tr.creation.box()
    b = tr.creation.box().apply_translation([2, 0, 0])
    report, solid = diagnose(tr.util.concatenate([a, b]), samples=32)
    assert report["status"] == "union_not_single_solid" and solid is None
    b.update_faces(list(range(11)))
    report, solid = diagnose(tr.util.concatenate([a, b]), samples=32)
    assert report["status"] == "non_positive_shell" and report["open_shells"] == 1 and solid is None
    hole = tr.creation.box(extents=[.25] * 3)
    hole.invert()
    report, solid = diagnose(tr.util.concatenate([a, hole]), samples=32)
    assert report["status"] == "non_positive_shell" and report["open_shells"] == 0 and solid is None


def test_edge_touch_not_presumed_one_solid():
    a = tr.creation.box()
    b = tr.creation.box().apply_translation([1, 1, 0])
    report, solid = diagnose(tr.util.concatenate([a, b]), samples=32)
    assert solid is None and report["status"] != "single_union_diagnostic"
