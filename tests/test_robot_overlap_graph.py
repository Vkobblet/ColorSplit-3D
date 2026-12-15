from pathlib import Path
import runpy
from types import SimpleNamespace

import numpy as np
import trimesh


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "robot_overlap_graph.py"))


def test_overlap_graph_separates_same_and_different_colors(monkeypatch):
    g = _module(monkeypatch)
    shell = trimesh.creation.box(extents=[2., 2., 2.])
    solids = {k: shell.copy().apply_translation([i, 0., 0.])
              for k, i in [("a", 0), ("b", 1), ("c", 2), ("d", 9)]}
    colors = dict(a=[10, 20, 30], b=[10, 20, 30], c=[20, 100, 30], d=[10, 20, 30])
    graph = g["evaluate"](solids, {k: dict(uniform_rgb=v) for k, v in colors.items()})
    assert graph["overlap_components"] == [["a", "b", "c"]]
    assert graph["same_color_components"] == [["a", "b"]]
    assert [r["relation"] for r in graph["edges"]] == ["same_uniform_rgb", "different_uniform_rgb"]


def test_textured_shell_is_not_called_uniform_by_face_centroids(monkeypatch):
    g = _module(monkeypatch)
    model = SimpleNamespace(face_rgb=np.array([[10, 20, 30]] * 3),
                            texture_spans=[SimpleNamespace(start=1, end=2)])
    assert g["uniform_color"](model, np.array([0, 1])) is None
    assert g["uniform_color"](model, np.array([0, 2])) == [10, 20, 30]
