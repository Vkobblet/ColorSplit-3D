from pathlib import Path
import runpy

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from colorsplit.engine import Config, split
from colorsplit.export import write_bundle
from colorsplit.io import load_model


@pytest.fixture
def runner(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "rigid_orientation.py"))


@pytest.mark.parametrize("angle", [15, 45, 90, 180])
def test_alignment_is_rigid_and_places_two_color_seam_on_z(runner, angle):
    vertices, low, high = runner["geometry"]()
    faces = low + high
    labels = [0] * len(low) + [1] * len(high)
    rotated = Rotation.from_euler("x", angle, degrees=True).apply(vertices)
    frame = runner["planar_boundary_frame"](rotated, faces, labels)
    assert np.linalg.det(frame) == pytest.approx(1)
    assert np.allclose(frame.T @ frame, np.eye(3))
    assert np.allclose(rotated @ frame.T, vertices)


def test_alignment_refuses_nonplanar_boundary(runner):
    vertices, low, high = runner["geometry"]()
    vertices[8, 2] += 1
    with pytest.raises(ValueError, match="not planar"):
        runner["planar_boundary_frame"](vertices, low + high, [0] * len(low) + [1] * len(high))


def test_aligned_glb_passes_export_round_trip(runner, tmp_path):
    vertices, low, high = runner["geometry"]()
    rotated = Rotation.from_euler("x", 45, degrees=True).apply(vertices)
    frame = runner["planar_boundary_frame"](rotated, low + high, [0] * len(low) + [1] * len(high))
    source = tmp_path / "aligned.glb"
    runner["write_glb"](source, rotated @ frame.T, (low, high))
    result = split(load_model(source), Config(target_mm=48))
    assert result.report["status"] == "accepted"
    assert result.report["score"] >= .99
    assert runner["audit"](write_bundle(result, tmp_path / "aligned.zip"))["verified"]
