from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit.engine import Config, split
from colorsplit.io import load_model


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    directory = tmp_path_factory.mktemp("format-parity")
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "format_parity_control.py"
    runpy.run_path(str(script))["generate"](directory)
    return directory


@pytest.fixture(scope="module")
def reference(files):
    return split(load_model(files / "same.3mf"), Config(target_mm=48)).report


@pytest.mark.parametrize("filename", [
    "same.glb", "same.gltf", "same.obj", "texture.obj", "same.ply", "same.3mf", "plain.stl",
])
def test_same_solid_geometry_and_real_face_materials(files, reference, filename):
    model = load_model(files / filename)
    welded = model.mesh.copy()
    welded.merge_vertices(merge_tex=True, merge_norm=True)
    assert welded.is_volume and len(welded.faces) == 48
    assert np.allclose(welded.extents, [24, 24, 48], atol=1e-6)
    assert welded.volume == pytest.approx(19152, rel=1e-6)
    result = split(model, Config(target_mm=48))
    if filename.endswith(".stl"):
        assert model.face_rgb is None
        assert result.report["reason"] == "no_source_colors"
        assert not result.parts
    else:
        red = np.all(model.face_rgb == [255, 0, 0], axis=1)
        blue = np.all(model.face_rgb == [0, 0, 255], axis=1)
        lower = model.mesh.triangles_center[:, 2] < 24
        assert sum(red) == sum(blue) == 24
        assert np.array_equal(red, lower) and np.array_equal(blue, ~lower)
        assert result.report["status"] == "accepted"
        assert result.report["score"] >= .95
        for key in ("score", "insert_axis", "cut_mm"):
            assert result.report[key] == reference[key]
