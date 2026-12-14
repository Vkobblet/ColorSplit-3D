from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit import engine
from colorsplit.io import load_model


def test_tilted_texture_fixture_preserves_mesh_dimensions_and_volume(tmp_path):
    generate = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                  "benchmarks/texture_island_control.py"))["generate"]
    flat, tilt, explicit_zero = [tmp_path / f"{n}.glb" for n in ("flat", "tilt", "zero")]
    generate(flat)
    generate(explicit_zero, tilt_deg=0)
    assert flat.read_bytes() == explicit_zero.read_bytes()
    generate(tilt, tilt_deg=25)
    meshes = [load_model(p, capture_uv=True) for p in (flat, tilt)]
    assert np.array_equal(meshes[0].face_rgb, meshes[1].face_rgb)
    a, b = [m.mesh for m in meshes]
    assert len(a.faces) == len(b.faces) == 12
    assert np.sort(a.edges_unique_length) == pytest.approx(np.sort(b.edges_unique_length), abs=1e-5)
    assert not np.allclose(a.bounds, b.bounds)
    for m in (a, b):
        host, reason = engine._prepared(engine._normalize(m, 48), engine.Config())
        assert reason == "weld_manifold"
        assert host.volume == pytest.approx(48 * 36 * 8, abs=.01)
    with pytest.raises(ValueError, match="tilt"):
        generate(tilt, tilt_deg=91)
