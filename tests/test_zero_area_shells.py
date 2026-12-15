from pathlib import Path
import runpy

import numpy as np
import trimesh


def _remover(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "audit_zero_area_shells.py"))["remove_zero"]


def _candidate(remove, vertices, faces, welded=None):
    raw = trimesh.Trimesh(vertices, faces, process=False)
    return remove(raw, faces if welded is None else welded, vertices, np.arange(len(faces)))


def test_cleanup_restores_box_with_one_exact_zero_area_face(monkeypatch):
    remove = _remover(monkeypatch)
    box = trimesh.creation.box(extents=[2., 3., 4.])
    faces = np.vstack([box.faces, [0, 0, 1]])
    part, dropped = _candidate(remove, box.vertices, faces)
    assert dropped.tolist() == [len(box.faces)]
    assert part.is_volume and part.volume == box.volume
    assert np.array_equal(part.triangles, box.triangles)


def test_cleanup_refuses_open_box_even_after_exact_zero_area_drop(monkeypatch):
    remove = _remover(monkeypatch)
    box = trimesh.creation.box()
    faces = np.vstack([box.faces[1:], [0, 0, 1]])
    part, dropped = _candidate(remove, box.vertices, faces)
    assert part is None and len(dropped) == 0


def test_cleanup_does_not_remove_positive_area_face_collapsed_by_weld(monkeypatch):
    remove = _remover(monkeypatch)
    box = trimesh.creation.box()
    vertices = np.vstack([box.vertices, box.vertices[0] + [1e-6, -1e-6, 0.]])
    faces = np.vstack([box.faces, [0, 8, 1]])
    weld = faces.copy()
    weld[weld == 8] = 0
    assert trimesh.Trimesh(vertices, faces, process=False).area_faces[-1] > 0
    part, dropped = _candidate(remove, vertices, faces, weld)
    assert part is None and len(dropped) == 0
