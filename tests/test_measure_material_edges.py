from pathlib import Path
import runpy
from zipfile import ZipFile

import numpy as np
from PIL import Image
import pytest
import trimesh

from colorsplit.engine import Part
from colorsplit.export import assembly_3mf
from colorsplit.io import load_model


@pytest.fixture
def benchmark(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return (runpy.run_path(str(folder / "oblique_color_seam.py"))["fixture"],
            runpy.run_path(str(folder / "measure_material_edges.py")))


@pytest.mark.parametrize("angle", [0, -15, 15])
def test_local_metric_separates_flat_and_sloped_paint(tmp_path, benchmark, angle):
    fixture, functions = benchmark
    source = tmp_path / "source.glb"
    source.write_bytes(fixture(angle).export(file_type="glb"))
    colors = sorted(np.unique(load_model(source).face_rgb, axis=0).tolist(), reverse=True)
    parts = []
    for i, color in enumerate(colors):
        box = trimesh.creation.box(extents=[24, 18, 24])
        box.apply_translation([0, 0, 12 + i * 24])
        parts.append(Part(box, tuple(color), str(i)))
    bundle = tmp_path / "assembly.zip"
    with ZipFile(bundle, "w") as archive:
        archive.writestr("assembly.3mf", assembly_3mf(parts))
    measured = functions["evaluate"](source, bundle)
    assert measured["status"] == "measured"
    assert measured["tested"] == 256 and measured["edges"] == 4
    assert measured["off_surface"] == 0
    if angle == 0:
        assert measured["matches"] == measured["tested"]
        assert measured["advisory"] == "no_warning"
    else:
        assert measured["matches"] < .65 * measured["tested"]
        assert measured["advisory"] == "check_seam"


def test_reports_absent_shared_edges_as_unmeasured(benchmark):
    _, functions = benchmark
    mesh = trimesh.util.concatenate([
        trimesh.creation.box(),
        trimesh.creation.box().apply_translation([2, 0, 0]),
    ])
    palette = np.repeat([[255, 0, 0], [0, 0, 255]], 12, axis=0)
    assert functions["edge_probes"](mesh, palette) is None


def test_warning_is_per_color_not_pooled(benchmark):
    _, functions = benchmark
    red, blue = [235, 47, 64], [35, 92, 235]
    expected = np.array([red] * 4 + [blue] * 4)
    distances = np.array([[0, .1]] * 4 + [[.1, 0]] * 3 + [[0, .1]])
    result = functions["seam_summary"](expected, distances, np.array([red, blue]), warn_below=.85)
    assert result["agreement"] == .875
    assert result["advisory"] == "check_seam"
    assert result["warning_colors"] == ["#235CEB"]
    assert result["by_color"]["#235CEB"]["wrong_color"] == 1


def test_ties_and_off_surface_are_exclusive_and_never_matches(benchmark):
    _, functions = benchmark
    red = [235, 47, 64]
    result = functions["seam_summary"](
        np.array([red] * 4), np.array([[0, 0], [.1, .1], [.1, 0], [0, .1]]),
        np.array([red, [35, 92, 235]]),
    )
    assert [result[k] for k in ("tested", "matches", "wrong_color", "ambiguous", "off_surface")] == [4, 1, 1, 1, 1]


def test_two_sampled_uv_colors_are_not_labeled_as_uniform(tmp_path, benchmark):
    _, functions = benchmark
    source = tmp_path / "source.glb"
    scene = trimesh.creation.box()
    image = Image.new("RGB", (2, 1))
    image.putdata([(255, 0, 0), (0, 0, 255)])
    uv = np.tile([.25, .25], (len(scene.vertices), 1))
    uv[scene.vertices[:, 0] > 0] = [.75, .25]
    scene.visual = trimesh.visual.TextureVisuals(
        uv=uv, material=trimesh.visual.material.PBRMaterial(baseColorTexture=image),
    )
    source.write_bytes(trimesh.exchange.gltf.export_glb(scene))
    model = load_model(source)
    assert len(np.unique(model.face_rgb, axis=0)) == 2
    assert any("UV centroid" in warning for warning in model.warnings)
    result = functions["evaluate"](source, tmp_path / "unused.zip")
    assert result == {"status": "unsupported_uv_textures", "tested": 0, "advisory": "unmeasured"}


def test_multi_distance_detects_narrow_loss_hidden_by_wide_band(tmp_path, benchmark):
    _, functions = benchmark
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "wavy_color_seam.py"
    source = tmp_path / "source.glb"
    source.write_bytes(runpy.run_path(str(script))["fixture"](.3).export(file_type="glb"))
    mesh = load_model(source)
    # Construct a flat 24-mm split with the same cylinder boundary rays.
    colors = sorted(np.unique(mesh.face_rgb, axis=0).tolist(), reverse=True)
    parts = []
    for i, color in enumerate(colors):
        solid = trimesh.creation.cylinder(radius=12, height=24, sections=48)
        solid.apply_translation([0, 0, 12 + i * 24])
        parts.append(Part(solid, tuple(color), str(i)))
    bundle = tmp_path / "assembly.zip"
    with ZipFile(bundle, "w") as archive:
        archive.writestr("assembly.3mf", assembly_3mf(parts))

    wide = functions["evaluate"](source, bundle)
    assert wide["matches"] == 256 and wide["advisory"] == "no_warning"
    report = functions["evaluate_bands"](source, bundle, widths_mm=(.5, .1))
    near, far = report["bands"]
    assert far == wide
    assert near["matches"] < 230 and near["tested"] == far["tested"] == 256
    assert report["tested_per_band"] == 256
    assert "agreement" not in report  # Do not pool scales and hide a failure.
    assert report["warning_bands_mm"] == [.1]
    assert report["advisory"] == "check_seam"


@pytest.mark.parametrize("bands", [(), (.5, .5), (float("nan"),), (.5, 6), tuple(range(1, 10))])
def test_bad_bands_fail_before_file_io(benchmark, bands):
    _, functions = benchmark
    with pytest.raises(ValueError, match="sample bands"):
        functions["evaluate_bands"](Path("not-opened.glb"), Path("not-opened.zip"), widths_mm=bands)
