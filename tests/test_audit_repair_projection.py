from pathlib import Path
import sys

import pytest
import trimesh as tr

BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"
sys.path.insert(0, str(BENCHMARKS))
try:
    from audit_repair_projection import projected_delta
finally:
    sys.path.remove(str(BENCHMARKS))


def test_buried_shell_does_not_change_opaque_projection():
    outside = tr.creation.box(extents=[4, 4, 4])
    inside = tr.creation.box(extents=[2, 2, 2])
    report = projected_delta(tr.util.concatenate([outside, inside]), outside, pitch=.25)
    assert report["source_depth_match"] == report["silhouette_iou"] == 1
    assert report["missing"] == report["extra"] == report["common_depth_p95_mm"] == 0


def test_registration_counts_lost_and_added_silhouettes():
    source = tr.creation.box(extents=[4, 4, 4])
    shifted = source.copy().apply_translation([1, 0, 0])
    result = projected_delta(source, shifted, pitch=.25)
    assert result["missing"] == result["extra"] == 256
    assert result["common_depth_p95_mm"] == pytest.approx(1)
    assert result["source_depth_match"] == pytest.approx(.5)
    assert result["silhouette_iou"] == pytest.approx(5/7)


def test_largest_patch_keeps_diagonal_pixels_separate(monkeypatch):
    import numpy as np
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_repair_projection import largest_patch

    a = np.array([[True, True, False], [False, False, True]])
    record = largest_patch(a, (-.5, 1.), .25)
    assert record["components"] == 2
    assert record["largest_pixels"] == 2
    assert record["largest_area_mm2"] == .125
    assert record["bbox_camera_xy_mm"] == [[-.625, .875], [-.125, 1.125]]


def test_patch_audit_separates_missing_and_signed_depth_shifts():
    source = tr.creation.box(extents=[4, 4, 4])
    shifted = source.copy().apply_translation([1, 0, 0])
    result = projected_delta(source, shifted, pitch=.25, patches=True)
    views = {v["direction"]:v for v in result["views"]}
    plus = views["+X"]["patches"]
    minus = views["-X"]["patches"]
    assert plus["depth_advanced"]["largest_pixels"] == 256
    assert minus["depth_retreated"]["largest_pixels"] == 256
    assert plus["depth_retreated"]["pixels"] == 0
    assert views["+Y"]["patches"]["silhouette_missing"]["largest_pixels"] == 64
    for v in views.values():
        p = v["patches"]
        assert p["depth_advanced"]["pixels"] + p["depth_retreated"]["pixels"] == v["common"] - v["near"]
        assert p["silhouette_missing"]["pixels"] == v["missing"]
        assert p["silhouette_added"]["pixels"] == v["extra"]


def test_same_error_count_can_hide_a_larger_connected_patch(monkeypatch):
    import numpy as np
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_repair_projection import largest_patch

    scattered = np.zeros((4, 4), dtype=bool)
    scattered[::2, ::2] = True
    block = np.zeros_like(scattered)
    block[:2, :2] = True
    assert scattered.sum() == block.sum() == 4
    assert largest_patch(scattered, (0, 0), .4)["largest_pixels"] == 1
    assert largest_patch(block, (0, 0), .4)["largest_pixels"] == 4


def test_phase_summary_preserves_canonical_and_detects_subpixel_strip(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_repair_projection import report_projection

    source = tr.creation.box(extents=[4, 4, 4])
    shaved = tr.creation.box(extents=[4, 3.9, 4]).apply_translation([0, .05, 0])
    canonical = report_projection(source, shaved, patches=True)
    phased = report_projection(source, shaved, patches=True, phases=True)
    samples = phased.pop("raster_phase_samples")
    assert phased == canonical
    assert [s["offset_pitch"] for s in samples] == [[0, 0], [.5, 0], [0, .5], [.5, .5]]
    areas = [s["max_patch_by_class"]["silhouette_missing"]["largest_area_mm2"] for s in samples]
    assert areas[0] == 0
    assert max(areas) >= 1.6


def test_phase_registration_of_identical_offset_box(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_repair_projection import report_projection

    source = tr.creation.box(extents=[4.1, 3.9, 5]).apply_translation([.127, 7.2, -.331])
    result = report_projection(source, source.copy(), phases=True)
    assert "views" not in result
    for sample in result["raster_phase_samples"]:
        assert sample["source_depth_match"] == sample["silhouette_iou"] == 1
        assert all(p["largest_pixels"] == 0 for p in sample["max_patch_by_class"].values())


def test_rib_resolution_report_separates_phase_and_pitch(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_rib_projection_resolution import compare

    source = tr.creation.box(extents=[4, 4, 4])
    shaved = tr.creation.box(extents=[4, 3.9, 4]).apply_translation([0, .05, 0])
    rows = compare(source, shaved, (.4, .1))
    assert [r["raster_pitch_mm"] for r in rows] == [.4, .1]
    assert all(len(r["phases"]) == 4 for r in rows)
    assert rows[0]["phases"][0]["largest_missing_mm2"] == 0
    assert rows[1]["phases"][0]["largest_missing_mm2"] == pytest.approx(.4)


def test_rib_slice_audit_rejects_lost_body_or_unverified_plate(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_isolevel_rib_matrix import require_verified

    clean = dict(supplied_input_sha256="pin", status="sliced_clean", strict_mode=True,
                 monochrome_toolpath=True, version="2.5.3", support_g=0, body_path_hits=1)
    require_verified(clean, "pin")
    for changed in (dict(body_path_hits=0), dict(monochrome_toolpath=None),
                    dict(status="sliced_with_warning"), dict(supplied_input_sha256="changed")):
        with pytest.raises(ValueError):
            require_verified(clean | changed, "pin")


def test_silhouette_band_splits_depth_errors_without_changing_canonical_counts():
    source = tr.creation.box(extents=[4, 4, 4])
    shifted = source.copy().apply_translation([1, 0, 0])
    canonical = projected_delta(source, shifted, pitch=.25)
    measured = projected_delta(source, shifted, pitch=.25, silhouette_band_mm=1)
    for view in measured["views"]:
        bands = view.pop("source_silhouette_bands")
        assert sum(b["source"] for b in bands.values()) == view["source"]
        for b in bands.values():
            assert b["source"] == sum(b[k] for k in ("advanced", "retreated", "matched", "missing"))
        if view["direction"] in ("+X", "-X"):
            field = "advanced" if view["direction"] == "+X" else "retreated"
            assert bands["interior"][field] == 64
            assert bands["edge"][field] == 192
    assert measured == canonical
    with pytest.raises(ValueError, match="band width"):
        projected_delta(source, shifted, silhouette_band_mm=float("nan"))


def test_voxel_stage_trace_preserves_final_geometry_and_handles_weld(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_voxel_depth_stages import capture, projection
    from colorsplit import engine

    outer = tr.creation.box(extents=[8, 8, 8])
    inner = tr.creation.box(extents=[3, 3, 3]).apply_translation([2, 0, 0])
    source = tr.util.concatenate([outer, inner])
    measured = capture(source, .6)
    assert measured["method"] == "voxel_close_fill"
    stages = measured["stages"]
    assert stages["voxel_shell"]["occupied"] < stages["filled"]["occupied"]
    repaired, method = engine._prepared(source, engine.Config(repair=True, repair_pitch_mm=.6))
    assert method == measured["method"]
    assert projection(source, repaired) == stages["validated"]["projection"]
    assert capture(outer, .6) == {"method": "weld_manifold", "stages": {}}
