from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh as tr


def audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_voxel_inward_fit.py"))


def test_inward_fit_is_capped_and_improves_inflated_sphere(monkeypatch):
    a = audit(monkeypatch)
    raw = tr.creation.icosphere(subdivisions=1, radius=4.)
    inflated = raw.copy().apply_scale(1.09)
    v = inflated.vertices.copy()
    normals, targets = a["inward_targets"](raw, inflated, .6)
    fitted, report = a["fit"](inflated, normals, targets, .2)
    assert report["status"] == "measured"
    assert report["max_move_mm"] == pytest.approx(.2)
    assert np.array_equal(v, inflated.vertices)
    assert a["measure"](raw, fitted)["p95_mm"] < a["measure"](raw, inflated)["p95_mm"]
    assert np.array_equal(fitted.faces, inflated.faces)

    # A distant reference below the bounded correspondence radius cannot move the host.
    _, far = a["inward_targets"](raw.copy().apply_translation([20, 0, 0]), inflated, .6)
    assert not np.any(far)


def test_inward_fit_rejects_face_collapse(monkeypatch):
    a = audit(monkeypatch)
    host = tr.creation.icosphere(subdivisions=1, radius=1.)
    candidate, report = a["fit"](host, host.vertices.copy(), np.ones(len(host.vertices)), 1.)
    assert candidate is None
    assert report["status"] == "distorted_faces"

    malformed = host.copy()
    i, j, _ = malformed.faces[0]
    malformed.vertices[i] = malformed.vertices[j]
    candidate, report = a["fit"](malformed, host.vertices.copy(), np.ones(len(host.vertices)), .1)
    assert candidate is None
    assert report["status"] == "degenerate_host"
    assert report["host_bad_faces"] >= 1
