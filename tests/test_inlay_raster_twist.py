from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit import engine
from colorsplit.io import load_model


def test_twist_preserves_scale_axis_and_source_registration(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    a = runpy.run_path(str(folder / "audit_local_frame_inlay_pair.py"))
    path = tmp_path / "raster-twist.glb"
    a["generate"](path, 37, shear_deg=45, spin_deg=29)
    model = load_model(path, capture_uv=True)
    normal = np.array([-.45, .55, -.5])
    normal /= np.linalg.norm(normal)
    scales = []
    sizes = []
    for twist in (0, 15, 30, 45, 75):
        mesh, size, inverse = a["raster_frame"](model.mesh, normal, twist)
        returned = engine._normalize(mesh, size).apply_transform(inverse)
        assert np.allclose(returned.vertices, model.mesh.vertices, atol=1e-8, rtol=0)
        axis = inverse[:3, 2]
        assert axis / np.linalg.norm(axis) == pytest.approx(normal, abs=1e-8)
        scales.append(np.linalg.norm(axis))
        sizes.append(size)
    assert scales == pytest.approx([scales[0]] * len(scales), abs=1e-8)
    assert max(sizes) - min(sizes) > 1
