from pathlib import Path
import runpy

import numpy as np
import trimesh


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "audit_shell_loss.py"))


def test_loss_bins_preserve_same_depth_as_separate_case(monkeypatch):
    losses = _module(monkeypatch)["loss_masks"](
        np.array([0, 1, 1, 1, -1]), np.array([4., 4., 4., 4., -np.inf]),
        np.array([0, -1, 0, 0, -1]), np.array([4., -np.inf, 2., 4., -np.inf]),
        np.array([True, False]))
    assert [np.flatnonzero(mask).tolist() for mask in losses] == [[1, 2, 3], [1], [2]]


def test_open_sheet_has_silhouette_and_occlusion_loss(monkeypatch):
    audit = _module(monkeypatch)["audit"]
    box = trimesh.creation.box(extents=[10., 10., 10.])
    sheet = trimesh.Trimesh(vertices=[[-3., -2., 8.], [8., -2., 8.], [0., 4., 8.]],
                           faces=[[0, 1, 2]], process=False)
    rows = audit(trimesh.util.concatenate([box, sheet]), pitch=1.)
    assert any(r["silhouette_hits"] > 0 and r["recessed_hits"] > 0 for r in rows)
    assert all(r["removed_hits"] == r["silhouette_hits"] + r["recessed_hits"]
               + r["same_depth_hits"] for r in rows)
    assert all(s["faces"] == 1 for r in rows for s in r["loss_shells"])
    assert all(r["removed_hits"] == 0 for r in audit(box, pitch=1.))


def test_shell_key_independent_of_face_order_and_winding(monkeypatch):
    key = _module(monkeypatch)["shell_key"]
    box = trimesh.creation.box(extents=[10., 10., 10.])
    assert key(box.vertices, box.faces) == key(box.vertices, box.faces[::-1, ::-1])
    assert key(box.vertices, box.faces) != key(box.vertices * 2, box.faces)
