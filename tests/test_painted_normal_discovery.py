from pathlib import Path
import runpy

import pytest

from colorsplit.io import load_model


@pytest.mark.parametrize("paint_side", [True, False])
def test_witness_normals_follow_paint_not_unpainted_facets(monkeypatch, tmp_path, paint_side):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    a = runpy.run_path(str(folder / "audit_painted_normal_discovery.py"))
    path = tmp_path / "blind.glb"
    a["generate"](path, 30, shear_deg=35, paint_side=paint_side)
    model = load_model(path, capture_uv=True)
    expected = list(a["normal_views"](35, 30).values())[:1 + paint_side]
    row = a["compare"](model, .4, expected, sample_uv=True)
    assert row["proposals"] == row["matched"] == 1 + paint_side
    assert row["extra"] == 0
    assert row["worst_error_deg"] < .01
    assert a["discover"](model, .4, sample_uv=False) == []


def test_coplanar_paint_islands_do_not_create_duplicate_axes(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    a = runpy.run_path(str(folder / "audit_painted_normal_discovery.py"))
    fixture = runpy.run_path(str(folder / "texture_island_control.py"))
    path = tmp_path / "coplanar.glb"
    fixture["generate"](path, tilt_deg=42)
    model = load_model(path, capture_uv=True)
    axes = a["discover"](model, .4)
    assert len(axes) == 1
    assert a["angular_error"](axes[0][0], a["normal_views"](0, 42)["top"]) < .01
