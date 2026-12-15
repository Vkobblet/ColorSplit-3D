from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh

from colorsplit.engine import Config, split
from colorsplit.export import write_bundle
from colorsplit.io import load_model
from colorsplit.texture_samples import gather


@pytest.fixture
def benchmark(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "subtriangle_texture_control.py"))


@pytest.mark.parametrize("ext", ["obj", "glb"])
def test_clean_split_score_does_not_measure_a_stripe_inside_triangles(tmp_path, benchmark, ext):
    benchmark["generate"](tmp_path, 4)
    source = tmp_path / f"same.{ext}"
    model = load_model(source)
    assert np.unique(model.face_rgb, axis=0, return_counts=True)[1].tolist() == [24, 24]
    result = split(model, Config(target_mm=48))
    assert result.report["status"] == "accepted" and result.report["score"] >= .99
    bundle = write_bundle(result, tmp_path / "output.zip")
    remeasured = benchmark["evaluate"](bundle, 4)
    assert remeasured == {"panel_samples": 768, "panel_matches": 640, "stripe_samples": 128,
                          "stripe_matches": 0, "ambiguous": 0}


def test_projected_glb_sampling_can_see_the_missing_color(tmp_path, benchmark):
    benchmark["generate"](tmp_path, 4)
    model = load_model(tmp_path / "same.glb", capture_uv=True)
    heights = model.mesh.triangles[:, :, 2]
    low = np.isclose(heights, 0)
    high = np.isclose(heights, 24)
    indices = np.flatnonzero(low.any(axis=1) & high.any(axis=1))
    assert len(indices) == 16
    weights = (.5 * low[indices] / low[indices].sum(axis=1)[:, None]
               + .5 * high[indices] / high[indices].sum(axis=1)[:, None])
    assert np.allclose((heights[indices] * weights).sum(axis=1), 12)
    assert np.all(model.face_rgb[indices] == (255, 0, 0))
    assert np.all(gather(model, indices, weights, {}) == (0, 0, 255))


@pytest.mark.parametrize("subdivisions", [1, 2, 3])
def test_subdivision_keeps_exact_shape_and_affine_uv_artwork(tmp_path, benchmark, subdivisions):
    reference, fine = tmp_path / "coarse", tmp_path / "fine"
    benchmark["generate"](reference, 6)
    benchmark["generate"](fine, 6, subdivisions=subdivisions)
    assert (reference / "stripe.png").read_bytes() == (fine / "stripe.png").read_bytes()
    model = load_model(fine / "same.glb", capture_uv=True)
    mesh = model.mesh.copy()
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    assert mesh.is_volume and len(mesh.faces) == 48 * 4**subdivisions
    assert mesh.extents == pytest.approx([24, 24, 48], abs=1e-6)
    assert mesh.volume == pytest.approx(19152, rel=1e-6)
    points = [[-12, 0, z] for z in (2.31, 8.31, 9.31, 12.31, 14.31, 15.31, 20.31)]
    surface, distances, ids = trimesh.proximity.closest_point(model.mesh, points)
    assert distances == pytest.approx(np.zeros(len(points)), abs=1e-6)
    weights = trimesh.triangles.points_to_barycentric(model.mesh.triangles[ids], surface)
    actual = gather(model, ids, weights, {})
    assert actual.tolist() == [[255, 0, 0]] * 2 + [[0, 0, 255]] * 3 + [[255, 0, 0]] * 2


def test_source_uv_variation_excludes_missing_spans_and_detects_stripe(tmp_path, benchmark):
    from audit_source_uv_variation import measure

    results = []
    for width in (0, 4):
        folder = tmp_path / str(width)
        folder.mkdir()
        benchmark["generate"](folder, width)
        model = load_model(folder / "same.glb", capture_uv=True)
        a = measure(model, count=4096, seeds=(2831,))
        b = measure(model, count=4096, seeds=(2831,))
        assert a == b and a["status"] == "measured"
        assert a["supported_area_fraction"] > 0
        assert 0 < a["trials"][0]["uv_samples"] <= 4096
        results.append(a["trials"][0]["within_face"]["over_rgb_distance_24"])
        model.texture_spans = []
        assert measure(model)["status"] == "no_supported_texture_samples"
        assert measure(model)["trials"] == []
    assert results[0] == 0
    assert results[1] > 100


def test_source_uv_variation_distance_does_not_overflow(benchmark):
    from audit_source_uv_variation import counts

    assert counts(np.array([[255, 255, 255], [24, 0, 0]], dtype=np.uint8),
                  np.zeros((2, 3), dtype=np.uint8)) == (2, 1)


def test_view_uv_variation_excludes_a_textured_inner_shell(tmp_path, benchmark):
    from audit_source_uv_variation import measure, measure_views

    benchmark["generate"](tmp_path, 4)
    model = load_model(tmp_path / "same.glb", capture_uv=True)
    visible = measure_views(model)
    assert visible["status"] == "measured" and len(visible["views"]) == 6
    assert sum(v.get("over_rgb_distance_24", 0) for v in visible["views"]) > 0
    cover = trimesh.creation.box(extents=model.mesh.extents * 1.3)
    cover.apply_translation(model.mesh.bounds.mean(axis=0))
    model.mesh = trimesh.util.concatenate([model.mesh, cover])
    model.face_rgb = np.vstack((model.face_rgb, np.full((len(cover.faces), 3), 127)))
    assert measure(model)["trials"][0]["within_face"]["over_rgb_distance_24"] > 0
    hidden = measure_views(model)
    assert hidden["status"] == "no_supported_first_hits" and len(hidden["views"]) == 6
    assert all(v["uv_hits"] == 0 < v["first_hits"] for v in hidden["views"])
    assert all("over_rgb_distance_24" not in v for v in hidden["views"])


def test_uv_view_phases_have_registered_origins_and_keep_canonical(tmp_path, benchmark):
    from audit_source_uv_variation import VIEW_PHASES, _phase_grid, evidence

    benchmark["generate"](tmp_path, 4)
    path = tmp_path / "same.glb"
    baseline = evidence(path, count=128, view_pitch=.4)
    trial = evidence(path, count=128, view_pitch=.4, view_phases=True)
    views = trial.pop("first_hit_phases")
    assert trial == baseline
    assert len(views) == 4 and [tuple(v["phase"]) for v in views] == list(VIEW_PHASES)
    assert all(v["status"] == "measured" for v in views)
    assert views[0] == dict(phase=[0., 0.], **baseline["first_hit"])

    box = trimesh.creation.box(extents=[2., 3., 4.])
    origins = [_phase_grid(box, np.eye(3), .4, phase)[0] for phase in VIEW_PHASES]
    assert np.allclose(origins, [[-.8, -1.3], [-1., -1.3], [-.8, -1.5], [-1., -1.5]])
