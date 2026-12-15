from pathlib import Path
import runpy

import numpy as np
import trimesh

from colorsplit.face_sweep import boolean64


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "robot_residual_provenance.py"))


def test_identical_outer_shape_can_change_visible_owner(monkeypatch):
    mod = _module(monkeypatch)
    a = trimesh.creation.box(extents=[2., 2., 2.])
    b = a.copy().apply_translation([1., 0., 0.])
    raw = trimesh.util.concatenate([a,b])
    ids = {"a": np.arange(len(a.faces)), "b": np.arange(len(a.faces), len(raw.faces))}
    before = mod["tagged_scene"](raw, ids, {"a": a, "b": b}, set(), {})
    change = mod["tagged_scene"](raw, ids, {"a": boolean64("difference", a, b), "b": b}, {"a"}, {})
    overlap = boolean64("intersection", a, b)
    report = mod["assess"](raw, before, change, overlap, ["a", "b"], pitch=.2)
    assert all(r["silhouette_changes"] == r["depth_changes"] == 0 for r in report)
    assert all(r["same_depth_owner_changes"] > 0 and r["exterior_overlap_hits"] > 0 for r in report)


def test_group_fingerprint_is_not_truncated(monkeypatch):
    mod = _module(monkeypatch)
    a = trimesh.creation.box()
    key = "a"*64 + "+" + "b"*64
    _, owners = mod["tagged_scene"](a, {"a": np.arange(len(a.faces))}, {key: a}, {key}, {key: ["a"]})
    assert set(owners) == {key}
