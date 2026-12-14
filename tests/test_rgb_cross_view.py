from pathlib import Path
import runpy

import numpy as np
import trimesh


def audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_rgb_cross_view.py"))


def test_registration_rejects_occluded_identical_xy(monkeypatch):
    check = audit(monkeypatch)
    triangle = np.array([[0, 0, 0], [3, 0, 1.5], [0, 3, .75]])
    frame = np.eye(3)
    points = np.array([[1.1, 1.1, .825], [1.1, 1.1, .825+.5]])
    faces = np.array([0, 0])
    mesh = trimesh.Trimesh(triangle, [[0, 1, 2]], process=False)
    ids, depth, origin = check["_raster"](mesh, frame, .2)
    hit, _, _ = check["register"](points, faces, frame, origin, .2, ids, depth)
    assert hit.tolist() == [0]
    # The upper plate is closer but should never substitute for the lower face.
    mesh = trimesh.Trimesh(np.vstack([triangle, triangle + [0, 0, .1]]),
                           [[0, 1, 2], [3, 4, 5]], process=False)
    ids, depth, origin = check["_raster"](mesh, frame, .2)
    hit, _, _ = check["register"](points, faces, frame, origin, .2, ids, depth)
    assert len(hit) == 0


def test_one_conflicting_probe_can_have_two_conflicting_pairs(monkeypatch):
    check = audit(monkeypatch)
    before = np.array([[2, 1, -1], [2, -1, 0], [2, 1, 0]])
    after = before.copy()
    after[0, 0] = 3
    assert check["pair_counts"](before, after) == {
        "multi_view_probes": 3, "view_pairs": 5, "conflicting_probes": 1,
        "conflicting_pairs": 2,
    }


def test_consensus_propagates_a_3d_rgb_failure_to_linked_proposals(monkeypatch):
    check = audit(monkeypatch)
    old = np.array([[0, -1, -1, 0], [0, 0, -1, -1], [-1, 0, 0, -1]])
    new = np.where(old >= 0, 2, -1)
    moves = np.array([[1, 0, 0, 4], [2, 2, 0, 0], [0, 3, 3, 0]])
    over = np.zeros_like(old, dtype=bool)
    over[2, 2] = True
    frozen = check["freeze_moves"](old, new, moves, over, 5)
    assert frozen.tolist() == [False, True, True, True, False]
    assert check["consensus_stats"]((old, new, moves, over), frozen)["over_rgb24"] == 0


def test_consensus_rejects_two_different_proposed_labels(monkeypatch):
    check = audit(monkeypatch)
    old = np.array([[0, 0, 0], [0, 0, -1]])
    new = np.array([[2, 2, 3], [3, 0, -1]])
    moves = np.array([[1, 3, 4], [2, 0, 0]])
    over = np.zeros_like(old, dtype=bool)
    frozen = check["freeze_moves"](old, new, moves, over, 5)
    assert frozen.tolist() == [False, True, True, True, False]
    assert check["consensus_stats"]((old, new, moves, over), frozen)["conflicting_probes"] == 0
