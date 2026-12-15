from pathlib import Path
import runpy

import numpy as np
import pytest
import trimesh

from colorsplit.io import Model


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "robot_same_color_fusion.py"))


def test_fusion_refuses_mixed_and_unknown_rgb(monkeypatch):
    mod = _module(monkeypatch)
    parts = {"a": trimesh.creation.box(), "b": trimesh.creation.box()}
    for c in (None, [8, 201, 60]):
        with pytest.raises(ValueError, match="verified uniform"):
            mod["fuse_group"](parts, {"a": {"uniform_rgb": [1, 2, 3]}, "b": {"uniform_rgb": c}}, ["a", "b"])


def test_overlapping_same_color_boxes_preserve_projected_appearance(monkeypatch):
    mod = _module(monkeypatch)
    a = trimesh.creation.box(extents=[2., 2., 2.])
    b = a.copy().apply_translation([1., 0., 0.])
    raw = trimesh.util.concatenate([a, b])
    rgb = [10, 20, 30]
    model = Model(raw, np.tile(rgb, (len(raw.faces), 1)).astype(np.uint8))
    props = {k: {"uniform_rgb": rgb} for k in ("a", "b")}
    union, color = mod["fuse_group"]({"a": a, "b": b}, props, ["a", "b"])
    assert union.is_volume and union.volume == pytest.approx(12.)
    base = mod["colored_scene"](raw, {}, [])
    fused = mod["colored_scene"](raw, {"old": np.arange(len(raw.faces))}, [(union, color)])
    report = mod["compare_scenes"](model, raw, base, fused)
    assert all(r["silhouette_changes"] == r["depth_changes"] == r["rgb_changes"] == 0 for r in report)
