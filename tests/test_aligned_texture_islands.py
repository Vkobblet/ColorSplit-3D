from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit import engine
from colorsplit.io import load_model


def test_panel_frame_inverts_transform_without_using_input_angle(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    a = runpy.run_path(str(folder / "audit_aligned_texture_islands.py"))
    path = tmp_path / "panel.glb"
    a["generate"](path, tilt_deg=45)
    raw = load_model(path).mesh
    aligned, inverse, normal = a["panel_frame"](raw)
    assert aligned.extents == pytest.approx([48, 36, 8], abs=1e-5)
    assert normal == pytest.approx([0, -2**-.5, 2**-.5], abs=1e-6)
    returned = engine._normalize(aligned, 48).apply_transform(inverse)
    assert np.allclose(returned.vertices, raw.vertices, rtol=0, atol=1e-5)


def test_world_space_sweep_detects_oblique_roof(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    a = runpy.run_path(str(folder / "audit_aligned_texture_islands.py"))
    import trimesh
    normal = np.array([0., -2**-.5, 2**-.5])
    insert = trimesh.creation.box()
    roof = insert.copy().apply_translation(2 * normal)
    other = insert.copy().apply_translation([3., 0., 0.])
    rows = a["sweep"]([roof, insert, other], normal)
    assert len(rows) == 4
    assert all(r["sampled_max_mm3"] > .01 and r["envelope_max_mm3"] > .01
               for r in rows if r["insert"] == 1)
    assert all(r["envelope_max_mm3"] == 0 for r in rows if r["insert"] == 2)
