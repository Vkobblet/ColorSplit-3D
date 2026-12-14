from pathlib import Path
import runpy

import pytest

from colorsplit.io import load_model


def test_shallow_pair_preserves_nominal_fit_and_measures_paint(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    audit = runpy.run_path(str(folder / "audit_shallow_inlay_pairs.py"))
    path = tmp_path / "separated.glb"
    audit["generate"](path, 0, shear_deg=25)
    model = load_model(path, capture_uv=True)
    deep = audit["probe"](model, .4, (.7, .7))
    shallow = audit["probe"](model, .4, (.5, .5))
    assert shallow["reason"] == deep["reason"] == "nominal_only"
    assert shallow["bound_mm3"] == 0
    assert shallow["blue_samples"] > 1000
    assert shallow["retained_blue"] / shallow["blue_samples"] > .95
    assert shallow["retained_blue"] == pytest.approx(deep["retained_blue"], abs=3)
