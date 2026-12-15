from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "robot_secondary_relief.py"))


def test_relief_accepts_small_cut_but_rejects_large_cut(monkeypatch):
    cut = _module(monkeypatch)["relief_cut"]
    body = trimesh.creation.box(extents=[2., 2., 2.])
    tool = trimesh.creation.box(extents=[1., .5, .5]).apply_translation([1., 0., 0.])
    part, measurements = cut(body, tool)
    assert part.is_volume
    assert measurements["removed_mm3"] == pytest.approx(.125)
    with pytest.raises(ValueError, match="removal budget"):
        cut(body, tool, budget=.01)


def test_preview_keeps_unmodified_open_faces(monkeypatch):
    replace = _module(monkeypatch)["scene_replacement"]
    body = trimesh.creation.box()
    sheet = trimesh.Trimesh(vertices=[[3., 1., 1.], [3., 0., 0.], [3., 0., 1.]],
                           faces=[[0, 1, 2]], process=False)
    raw = trimesh.util.concatenate([body, sheet])
    smaller = trimesh.creation.box(extents=[.8, .8, .8])
    preview = replace(raw, {"body": np.arange(len(body.faces))}, {"body": smaller})
    assert len(preview.faces) == len(smaller.faces) + 1
    assert np.array_equal(preview.triangles[0], sheet.triangles[0])
