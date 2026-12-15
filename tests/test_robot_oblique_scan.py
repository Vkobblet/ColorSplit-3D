from pathlib import Path
import runpy

import numpy as np
import pytest


def test_tilted_frames_are_right_handed_and_keep_the_pull_angle(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    f = runpy.run_path(str(bench / "robot_oblique_scan.py"))["tilted_frame"]
    for axis,p in (("X",0),("Z",2)):
        for angle in (-20,-10,0,10,20):
            frame = f(axis,angle)
            assert np.allclose(frame.T @ frame,np.eye(3))
            assert np.linalg.det(frame) == pytest.approx(1.)
            assert frame[p,2] == pytest.approx(np.sin(np.deg2rad(angle)))
            assert frame[1,2] == pytest.approx(-np.cos(np.deg2rad(angle)))
    with pytest.raises(ValueError):
        f("X",21)
