from pathlib import Path
import runpy

import numpy as np
import pytest


def test_separate_frames_expose_patches_without_claiming_joint_fit(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    audit = runpy.run_path(str(folder / "audit_skew_texture_islands.py"))
    path = tmp_path / "skew.glb"
    audit["generate"](path, 30, shear_deg=35)
    n = audit["normal_views"](35, 30)
    assert np.dot(n["top"], n["side"]) == pytest.approx(-np.sin(np.deg2rad(35)))
    rows = {r["frame"]: r for r in audit["measure"](path, 35, 30, .4)}
    for view in ("top", "side"):
        assert rows[view]["forward_candidates"] == 1
        assert rows[view]["relief_rejections"] >= 1
        assert rows[view]["reason"] == "no_joint_candidate_passed"
