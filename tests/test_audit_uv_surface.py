from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit.engine import Config, split
from colorsplit.export import write_bundle
from colorsplit.io import load_model


@pytest.fixture
def benchmark(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return (runpy.run_path(str(folder / "audit_uv_surface.py")),
            runpy.run_path(str(folder / "subtriangle_texture_control.py")))


@pytest.mark.parametrize("stripe_width", [0, 6])
def test_uv_audit_rechecks_actual_output_while_exposing_centroid_blind_spot(tmp_path, benchmark, stripe_width):
    measure, fixture = benchmark
    fixture["generate"](tmp_path, stripe_width)
    source = tmp_path / "same.glb"
    result = split(load_model(source), Config(target_mm=48))
    bundle = write_bundle(result, tmp_path / "actual.zip")
    report = measure["audit"](source, bundle, count=512)
    assert report["status"] == "measured_sample"
    assert report["tested"] == report["source_samples"] == 512
    assert report["uv_matches"] + report["wrong_uv_color"] + report["ambiguous"] + report["off_surface"] == 512
    if stripe_width == 0:
        assert report["false_centroid_matches"] == 0
    else:
        assert report["false_centroid_matches"] > 40
        assert report["centroid_matches"] > report["uv_matches"]


def test_audit_marks_unsupported_inputs_unmeasured(tmp_path, benchmark):
    measure, _ = benchmark
    assert measure["audit"](tmp_path / "old.obj", tmp_path / "missing.zip") == {
        "status": "unsupported_source_format", "tested": 0,
    }


def test_ambiguous_and_off_surface_samples_do_not_count_as_correct(benchmark):
    measure, _ = benchmark
    red, blue = [255, 0, 0], [0, 0, 255]
    counts = measure["compare_samples"](
        np.array([red, red, blue]), np.array([red, red, red]), np.array([red, blue]),
        np.array([[.001, .001], [.06, .06], [0, .1]]), surface_mm=.05,
    )
    assert counts["ambiguous"] == counts["off_surface"] == counts["false_centroid_matches"] == 1
    assert counts["uv_matches"] == 0


@pytest.mark.parametrize("stripe_width", [0, 6])
def test_view_audit_distinguishes_geometry_and_color(tmp_path, benchmark, stripe_width):
    measure, fixture = benchmark
    fixture["generate"](tmp_path, stripe_width)
    source = tmp_path / "same.glb"
    result = split(load_model(source), Config(target_mm=48))
    bundle = write_bundle(result, tmp_path / "actual.zip")
    report = measure["audit_views"](source, bundle)
    assert report["status"] == "measured_views" and len(report["views"]) == 6
    for v in report["views"]:
        assert v["uv_hits"] == v["compared"] + v["missing_output"] + v["outside_depth"]
        assert v["compared"] == v.get("uv_matches", 0) + v.get("wrong_uv_color", 0)
    false = sum(v.get("false_centroid_matches", 0) for v in report["views"])
    assert false > 500 if stripe_width else false == 0

    wrong_size = measure["audit_views"](source, bundle, size_mm=60)
    assert sum(v["missing_output"] + v["outside_depth"] for v in wrong_size["views"]) > 5000
    assert sum(v["compared"] for v in wrong_size["views"]) < sum(v["compared"] for v in report["views"])


def test_view_audit_rejects_duplicate_assembly_without_extracting(tmp_path, benchmark):
    import warnings
    from zipfile import ZipFile

    measure, _ = benchmark
    bundle = tmp_path / "duplicate.zip"
    with ZipFile(bundle, "w") as archive:
        archive.writestr("assembly.3mf", b"first")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            archive.writestr("assembly.3mf", b"second")
    with pytest.raises(ValueError, match="one bounded assembly"):
        measure["_assembled_model"](bundle)
    assert list(tmp_path.iterdir()) == [bundle]


def test_view_phase_audit_preserves_canonical_and_separate_denominators(tmp_path, benchmark):
    measure, fixture = benchmark
    fixture["generate"](tmp_path, 2, subdivisions=3)
    source = tmp_path / "same.glb"
    result = split(load_model(source), Config(target_mm=48))
    bundle = write_bundle(result, tmp_path / "actual.zip")
    canonical = measure["audit_views"](source, bundle)
    phased = measure["audit_views"](source, bundle, view_phases=True)
    phases = phased.pop("phases")
    assert phased == canonical
    assert [p["phase"] for p in phases] == [[0, 0], [.5, 0], [0, .5], [.5, .5]]
    assert phases[0]["views"] == canonical["views"]
    assert any(p["views"] != phases[0]["views"] for p in phases[1:])
    for p in phases:
        assert p["status"] == "measured_views"
        assert sum(v["false_centroid_matches"] for v in p["views"]) > 0
        for v in p["views"]:
            assert v["uv_hits"] == v["compared"] + v["missing_output"] + v["outside_depth"]


def test_patch_audit_finds_local_loss_without_changing_uv_totals(tmp_path, benchmark):
    measure, fixture = benchmark
    fixture["generate"](tmp_path, 2, subdivisions=3)
    source = tmp_path / "same.glb"
    bundle = write_bundle(split(load_model(source), Config(target_mm=48)), tmp_path / "actual.zip")
    canonical = measure["audit_views"](source, bundle)
    patched = measure["audit_views"](source, bundle, view_patches=True)
    largest = []
    for row in patched["views"]:
        patches = row.pop("color_patches")
        if not row["compared"]:
            assert patches is None
            continue
        uv, false = patches["wrong_uv"], patches["false_centroid"]
        assert 0 <= false["largest_pixels"] <= uv["largest_pixels"] <= row["wrong_uv_color"]
        if uv["largest_pixels"]:
            lo, hi = uv["bbox_camera_xy_mm"]
            assert all(a < b for a, b in zip(lo, hi))
        largest.append(uv["largest_area_mm2"])
    assert patched == canonical
    assert max(largest) > 25


def test_interior_texture_islands_are_visible_to_uv_candidate_screen(tmp_path, benchmark):
    from colorsplit.visible_color import analyze

    generator = Path(__file__).resolve().parents[1] / "benchmarks" / "texture_island_control.py"
    source = tmp_path / "islands.glb"
    runpy.run_path(str(generator))["generate"](source)
    model = load_model(source, capture_uv=True)
    plain = analyze(model, size=48, pitch=.4, bins=2)
    sampled = analyze(model, size=48, pitch=.4, bins=2, sample_uv=True)
    assert sum(v["candidate_count"] for v in plain["views"]) == 0
    assert sum(v["candidate_count"] for v in sampled["views"]) == 2
    top = next(v for v in sampled["views"] if v["direction"] == "+Z")
    assert [c["pixels"] for c in top["top_candidates"]] == [225, 225]
    assert not sampled["physical_inserts_created"]


def test_texture_island_width_changes_artwork_without_changing_geometry(tmp_path, benchmark):
    from colorsplit.visible_color import analyze

    generator = Path(__file__).resolve().parents[1] / "benchmarks" / "texture_island_control.py"
    generate = runpy.run_path(str(generator))["generate"]
    thin, wide = tmp_path / "thin.glb", tmp_path / "wide.glb"
    generate(thin, 1)
    generate(wide, 15)
    with pytest.raises(ValueError, match="1–15 texels"):
        generate(tmp_path / "invalid.glb", 0)
    a, b = [load_model(path, capture_uv=True) for path in (thin, wide)]
    np.testing.assert_array_equal(a.mesh.vertices, b.mesh.vertices)
    np.testing.assert_array_equal(a.mesh.faces, b.mesh.faces)
    assert np.array_equal(a.face_rgb, b.face_rgb)
    result = analyze(a, size=48, pitch=.4, bins=2, sample_uv=True)
    top = next(v for v in result["views"] if v["direction"] == "+Z")
    assert top["candidate_count"] == 0
    assert top["rejected_by_first_reason"]["small_area"] == 2


def test_texture_island_screen_can_change_near_area_cutoff(tmp_path, benchmark):
    from colorsplit.visible_color import analyze

    generator = Path(__file__).resolve().parents[1] / "benchmarks" / "texture_island_control.py"
    source = tmp_path / "edge.glb"
    runpy.run_path(str(generator))["generate"](source, 3)
    model = load_model(source, capture_uv=True)

    def top(pitch, nozzle):
        result = analyze(model, size=48, pitch=pitch, bins=2, nozzle=nozzle, sample_uv=True)
        return next(v for v in result["views"] if v["direction"] == "+Z")

    assert top(.4, .4)["candidate_count"] == 2
    fine = top(.25, .4)
    assert fine["candidate_count"] == fine["rejected_by_first_reason"]["small_area"] == 1
    assert top(.25, .2)["candidate_count"] == 2
