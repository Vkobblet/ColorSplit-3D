from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit.io import load_model


@pytest.mark.parametrize("angle", [0, 15, -15, 45])
def test_oblique_fixture_keeps_box_shape_and_exact_material_edge(tmp_path, monkeypatch, angle):
    benchmarks = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(benchmarks))
    fixtures = runpy.run_path(str(benchmarks / "oblique_color_seam.py"))
    path = tmp_path / "source.glb"
    path.write_bytes(fixtures["fixture"](angle).export(file_type="glb"))
    model = load_model(path)
    assert model.mesh.extents == pytest.approx((24, 18, 48), abs=1e-5)
    assert len(np.unique(model.face_rgb, axis=0)) == 2

    mesh = model.mesh.copy()
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    assert mesh.is_volume
    assert mesh.volume == pytest.approx(24 * 18 * 48)
    rgb_change = np.any(model.face_rgb[mesh.face_adjacency[:, 0]]
                        != model.face_rgb[mesh.face_adjacency[:, 1]], axis=1)
    edges = mesh.vertices[mesh.face_adjacency_edges[rgb_change]]
    assert len(edges) == 4
    np.testing.assert_allclose(
        edges[:, :, 2], 24 + np.tan(np.deg2rad(angle)) * edges[:, :, 1], atol=1e-5
    )
