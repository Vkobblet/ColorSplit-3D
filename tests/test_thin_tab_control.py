from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh

from colorsplit.engine import Config, split
from colorsplit.export import write_bundle
from colorsplit.io import load_model


@pytest.fixture
def benchmark(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return (runpy.run_path(str(folder / "thin_tab_control.py")),
            runpy.run_path(str(folder / "audit_thin_tab.py")))


@pytest.mark.parametrize("width", [.15, .45, .80])
def test_control_tab_has_analytic_volume_and_two_materials(benchmark, tmp_path, width):
    fixture, _ = benchmark
    vertices, groups = fixture["fixture"](width)
    mesh = trimesh.Trimesh(vertices, groups[0] + groups[1], process=False)
    assert mesh.is_volume
    assert mesh.volume == pytest.approx(16 * 16 * 48 + 9 * 24 * width)
    source = tmp_path / "tab.glb"
    fixture["write_glb"](source, vertices, groups)
    model = load_model(source)
    model.mesh.merge_vertices(merge_tex=True, merge_norm=True)
    assert model.mesh.is_volume
    assert len(np.unique(model.face_rgb, axis=0)) == 2


def test_tiny_tab_survives_strict_export_geometry(benchmark, tmp_path):
    import io
    from zipfile import ZipFile
    fixture, _ = benchmark
    source = tmp_path / "thin.glb"
    fixture["write_glb"](source, *fixture["fixture"](.15))
    result = split(load_model(source), Config(target_mm=48))
    assert result.report["status"] == "accepted"
    with ZipFile(write_bundle(result, tmp_path / "split.zip")) as bundle:
        mesh = trimesh.load_mesh(io.BytesIO(bundle.read("print/01-base.stl")), file_type="stl")
    x = mesh.bounds[1, 0] - 2
    assert mesh.is_volume
    assert mesh.contains([[x, .07, 10], [x, .10, 10]]).tolist() == [True, False]


def test_arranged_transform_and_wall_filter(benchmark):
    _, probe = benchmark
    transformed = probe["apply_3mf_transform"](
        [[8, 0, 3]], "0 1 0 -1 0 0 0 0 1 128 128 1",
    )
    assert np.allclose(transformed, [[128, 136, 4]])
    lines = ["G90\n", "M83\n", "G0 X128 Y134 Z4\n", "; FEATURE: Sparse infill\n",
             "G1 Y137 E.2\n", "; FEATURE: Outer wall\n", "G1 Y135 E.2\n"]
    result = probe["audit"](probe["perimeter_roles"](lines), x=128, y=136,
                            radius=.5, low=3, high=5)
    assert result["socket_linear_hits"] == 1


def test_gap_fill_is_counted_separately_from_walls(benchmark):
    _, probe = benchmark
    lines = ["G90\n", "M83\n", "G0 X128 Y134 Z4\n", "; FEATURE: Gap infill\n",
             "G1 Y137 E.2\n", "; FEATURE: Support\n", "G1 Y135 E.2\n"]
    def hit(enabled):
        return probe["audit"](probe["perimeter_roles"](lines, include_model_fill=enabled),
                              x=128, y=136, radius=.5, low=3, high=5)["socket_linear_hits"]
    assert hit(False) == 0
    assert hit(True) == 1
