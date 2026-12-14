from pathlib import Path
import runpy

import numpy as np


def audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_rgb_palette_patches.py"))


def test_coreless_stripe_and_wide_patch_are_distinguished(monkeypatch):
    measure = audit(monkeypatch)["patch_metrics"]
    labels = np.full((14, 14), -1)
    labels[2:12, 2] = 0
    labels[2:12, 6:11] = 0
    got = measure(labels, np.zeros_like(labels, dtype=float), .2)
    assert got["patches"] == 2
    assert got["no_core_40_hits"] == got["no_core_80_hits"] == 10
    assert got["no_core_120_hits"] == 60
    assert "no_core_40_hits" not in measure(labels, np.zeros_like(labels), .4)


def test_same_rgb_across_depth_jump_does_not_merge(monkeypatch):
    measure = audit(monkeypatch)["patch_metrics"]
    labels = np.zeros((5, 5), dtype=int)
    depth = np.zeros_like(labels, dtype=float)
    flat = measure(labels, depth, .2)
    assert flat["patches"] == 1
    assert flat["no_core_80_hits"] == 0
    depth[:, 2:] += .81
    step = measure(labels, depth, .2)
    assert step["patches"] == 2
    assert step["no_core_80_hits"] == 25


def test_outside_rgb_tolerance_does_not_create_matched_core(monkeypatch):
    evaluate = audit(monkeypatch)["evaluate"]
    rgb = np.zeros((25, 3), dtype=np.uint8)
    rgb.reshape(5, 5, 3)[:, 2, :] = [25, 0, 0]
    depth = np.zeros((5, 5))
    views = [(depth, np.ones_like(depth, dtype=bool), rgb, 25)]
    got = evaluate(views, np.array([[0, 0, 0]]), .2)
    assert got["uv_hits"] == 25 and got["matched_hits"] == 20
    assert got["all_no_core_80_hits"] == 0
    assert got["matched_no_core_80_hits"] == 20
