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
        f("X",41)

    assert f("X",-40)[0,2] == pytest.approx(-np.sin(np.deg2rad(40)))
    with pytest.raises(ValueError):
        f("Z",21)


def test_scan_extends_only_the_observed_outward_branch(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    spec = runpy.run_path(str(bench / "robot_oblique_scan.py"))["scan_specs"]()
    assert len(spec) == len(set(spec)) == 12
    assert spec[8:] == [("X",-25),("X",-30),("X",-35),("X",-40)]
