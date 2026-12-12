from pathlib import Path
import runpy
from zipfile import ZipFile

import numpy as np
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
    else:
        assert measured["matches"] < .65 * measured["tested"]


def test_reports_absent_shared_edges_as_unmeasured(benchmark):
    _, functions = benchmark
    mesh = trimesh.util.concatenate([
        trimesh.creation.box(),
        trimesh.creation.box().apply_translation([2, 0, 0]),
    ])
    palette = np.repeat([[255, 0, 0], [0, 0, 255]], 12, axis=0)
    assert functions["edge_probes"](mesh, palette) is None
