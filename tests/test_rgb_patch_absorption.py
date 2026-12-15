from pathlib import Path
import runpy

import numpy as np


def audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_rgb_patch_absorption.py"))


def fixture():
    labels = np.zeros((7, 7), dtype=int)
    labels[:, -1] = 1
    depth = np.zeros_like(labels, dtype=float)
    distances = np.zeros((*labels.shape, 2), dtype=int)
    distances[:, -1, 0] = 24**2
    return labels, depth, distances


def test_compatible_patch_absorption_includes_rgb_boundary(monkeypatch):
    labels, depth, distances = fixture()
    absorb = audit(monkeypatch)["absorb"]
    out, changed = absorb(labels, depth, distances, .2)
    assert changed == 7
    assert (out == 0).all()
    assert (labels[:, -1] == 1).all()


def test_single_incompatible_vote_prevents_whole_patch_relabel(monkeypatch):
    labels, depth, distances = fixture()
    distances[0, -1, 0] += 1
    out, changed = audit(monkeypatch)["absorb"](labels, depth, distances, .2)
    assert changed == 0
    assert np.array_equal(out, labels)


def test_absorption_cannot_cross_discontinuity_or_use_coreless_anchor(monkeypatch):
    labels, depth, distances = fixture()
    absorb = audit(monkeypatch)["absorb"]
    depth[:, -1] = .81
    out, changed = absorb(labels, depth, distances, .2)
    assert changed == 0
    assert np.array_equal(out, labels)
    labels[:, :-3] = -1
    out, changed = absorb(labels, np.zeros_like(depth), distances, .2)
    assert changed == 0
    assert np.array_equal(out, labels)
