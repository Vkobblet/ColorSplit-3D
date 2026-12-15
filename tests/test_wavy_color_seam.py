from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit.io import load_model


@pytest.mark.parametrize("amplitude", [0, 1, 3])
def test_wavy_source_is_closed_and_moves_only_paint_boundary(tmp_path, amplitude):
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "wavy_color_seam.py"
    source = tmp_path / "cylinder.glb"
    source.write_bytes(runpy.run_path(str(script))["fixture"](amplitude).export(file_type="glb"))
    model = load_model(source)
    model.mesh.merge_vertices(merge_tex=True, merge_norm=True)
    assert model.mesh.is_volume
    assert np.allclose(model.mesh.extents, [24, 24, 48])
    expected_volume = 48 * 48 / 2 * 12**2 * np.sin(2 * np.pi / 48)
    assert model.mesh.volume == pytest.approx(expected_volume, rel=1e-6)
    assert len(np.unique(model.face_rgb, axis=0)) == 2
    pairs = model.mesh.face_adjacency
    differing = np.any(model.face_rgb[pairs[:, 0]] != model.face_rgb[pairs[:, 1]], axis=1)
    seam = model.mesh.vertices[model.mesh.face_adjacency_edges[differing]]
    assert len(seam) == 48
    assert np.allclose([seam[..., 2].min(), seam[..., 2].max()], [24 - amplitude, 24 + amplitude])
