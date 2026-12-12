from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit.engine import Config, split
from colorsplit.export import write_bundle
from colorsplit.io import load_model
from colorsplit.texture_samples import gather


@pytest.fixture
def benchmark(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "subtriangle_texture_control.py"))


@pytest.mark.parametrize("ext", ["obj", "glb"])
def test_clean_split_score_does_not_measure_a_stripe_inside_triangles(tmp_path, benchmark, ext):
    benchmark["generate"](tmp_path, 4)
    source = tmp_path / f"same.{ext}"
    model = load_model(source)
    assert np.unique(model.face_rgb, axis=0, return_counts=True)[1].tolist() == [24, 24]
    result = split(model, Config(target_mm=48))
    assert result.report["status"] == "accepted" and result.report["score"] >= .99
    bundle = write_bundle(result, tmp_path / "output.zip")
    remeasured = benchmark["evaluate"](bundle, 4)
    assert remeasured == {"panel_samples": 768, "panel_matches": 640, "stripe_samples": 128,
                          "stripe_matches": 0, "ambiguous": 0}


def test_projected_glb_sampling_can_see_the_missing_color(tmp_path, benchmark):
    benchmark["generate"](tmp_path, 4)
    model = load_model(tmp_path / "same.glb", capture_uv=True)
    heights = model.mesh.triangles[:, :, 2]
    low = np.isclose(heights, 0)
    high = np.isclose(heights, 24)
    indices = np.flatnonzero(low.any(axis=1) & high.any(axis=1))
    assert len(indices) == 16
    weights = (.5 * low[indices] / low[indices].sum(axis=1)[:, None]
               + .5 * high[indices] / high[indices].sum(axis=1)[:, None])
    assert np.allclose((heights[indices] * weights).sum(axis=1), 12)
    assert np.all(model.face_rgb[indices] == (255, 0, 0))
    assert np.all(gather(model, indices, weights, {}) == (0, 0, 255))
