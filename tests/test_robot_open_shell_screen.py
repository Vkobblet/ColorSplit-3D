from pathlib import Path
import runpy

import numpy as np
import trimesh


def _screen(monkeypatch, triangles):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    mod = runpy.run_path(str(bench / "robot_open_shell_screen.py"))
    return mod["screen_shell"](trimesh.creation.box(), np.asarray(triangles))


def test_diagonal_open_face_rejects_an_aabb_false_alarm(monkeypatch):
    result = _screen(monkeypatch, [[[1.1,0,0], [0,1.1,0], [1.1,1.1,0]]])
    assert result["status"] == "separate_from_padded_hull"
    assert result["candidate_triangles"] == 1
    assert result["witness_points"] == 0


def test_surface_witness_is_distinct_from_hull_only_overlap(monkeypatch):
    crossing = [[0,0,0], [1,0,0], [0,1,0]]
    r = _screen(monkeypatch, [crossing])
    assert r["status"] == "triangle_sample_in_envelope"
    assert r["witness_points"] > 0
    pair = [[[x,-1,-1], [x,1,-1], [x,0,1]] for x in (-1,1)]
    r = _screen(monkeypatch, pair)
    assert r["status"] == "unresolved_hull_overlap"
    assert r["witness_points"] == 0 and r["padded_hull_overlap_mm3"] > 0


def test_installed_pose_separates_gap_failure_and_path_penetration(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    mod = runpy.run_path(str(bench / "robot_open_shell_screen.py"))
    mover = trimesh.creation.box()
    tri = np.asarray([[[.55,-.1,-.1], [.55,.1,-.1], [.55,0,.1]]])
    result = mod["screen_installed_pose"](mover, tri, [1.,0.,0.], .1)
    first, second = result["stations"][:2]
    assert first["penetrations"] == 0
    assert first["outside_within_gap"] == result["sample_count"]
    assert first["max_signed_distance_mm"] == -.05
    assert second["penetrations"] == result["sample_count"]
    assert second["max_signed_distance_mm"] == .05
