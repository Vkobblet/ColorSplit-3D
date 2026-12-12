from pathlib import Path
import runpy

import numpy as np
import pytest

from colorsplit.engine import Config, split
from colorsplit.export import write_bundle
from colorsplit.io import load_model


@pytest.fixture
def benchmark(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return (runpy.run_path(str(folder / "audit_uv_surface.py")),
            runpy.run_path(str(folder / "subtriangle_texture_control.py")))


@pytest.mark.parametrize("stripe_width", [0, 6])
def test_uv_audit_rechecks_actual_output_while_exposing_centroid_blind_spot(tmp_path, benchmark, stripe_width):
    measure, fixture = benchmark
    fixture["generate"](tmp_path, stripe_width)
    source = tmp_path / "same.glb"
    result = split(load_model(source), Config(target_mm=48))
    bundle = write_bundle(result, tmp_path / "actual.zip")
    report = measure["audit"](source, bundle, count=512)
    assert report["status"] == "measured_sample"
    assert report["tested"] == report["source_samples"] == 512
    assert report["uv_matches"] + report["wrong_uv_color"] + report["ambiguous"] + report["off_surface"] == 512
    if stripe_width == 0:
        assert report["false_centroid_matches"] == 0
    else:
        assert report["false_centroid_matches"] > 40
        assert report["centroid_matches"] > report["uv_matches"]


def test_audit_marks_unsupported_inputs_unmeasured(tmp_path, benchmark):
    measure, _ = benchmark
    assert measure["audit"](tmp_path / "old.obj", tmp_path / "missing.zip") == {
        "status": "unsupported_source_format", "tested": 0,
    }


def test_ambiguous_and_off_surface_samples_do_not_count_as_correct(benchmark):
    measure, _ = benchmark
    red, blue = [255, 0, 0], [0, 0, 255]
    counts = measure["compare_samples"](
        np.array([red, red, blue]), np.array([red, red, red]), np.array([red, blue]),
        np.array([[.001, .001], [.06, .06], [0, .1]]), surface_mm=.05,
    )
    assert counts["ambiguous"] == counts["off_surface"] == counts["false_centroid_matches"] == 1
    assert counts["uv_matches"] == 0
