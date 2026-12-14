from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh as tr


def load_audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_voxel_origin_phase.py"))


def test_voxel_phase_weld_control_stays_registered(monkeypatch):
    audit = load_audit(monkeypatch)
    # Keep rectangle boundaries off the .4-mm raster pixel centers.
    source = tr.creation.box(extents=[8, 6.4, 3.2])
    vertices = source.vertices.copy()
    for phase in audit["PHASES"]:
        report = audit["trial"](source, .85, phase)
        assert report["method"] == "weld_manifold"
        assert report["source_depth_match"] == report["silhouette_iou"] == 1
        assert report["common_depth_p95_mm"] == pytest.approx(0, abs=1e-6)
    assert np.array_equal(vertices, source.vertices)
    with pytest.raises(ValueError):
        audit["trial"](source, .85, 1)


def test_voxel_phase_regression_rib_measurement_is_local(monkeypatch):
    audit = load_audit(monkeypatch)
    mesh = audit["rib_source"](1)
    assert audit["distal_span"](mesh) == pytest.approx(.6, abs=1e-5)
    body = tr.creation.box(extents=[8, 8, 16]).apply_translation([2, 0, 10])
    assert audit["distal_span"](body) is None
