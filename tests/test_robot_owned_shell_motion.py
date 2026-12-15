from pathlib import Path
import runpy


def test_reassign_only_certified_surfaces_with_unchanged_combined_preview(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    f = runpy.run_path(str(bench / "robot_owned_shell_motion.py"))["eligible_owners"]
    phase = dict(silhouette_changes=0, depth_changes=0, rgb_changes=0)
    state = dict(surface_bounds={"inside":dict(all_surfaces_inside=True,mover="part"),
                                 "unknown":dict(all_surfaces_inside=False,mover="part")},
                 source_preview_omission=[dict(excluded_shells=["inside","unknown"], phases=[phase])])
    assert f(state, ["part"]) == {"inside":"part"}
    assert f(state, ["other-part"]) == {}
    phase["rgb_changes"] = 1
    assert f(state, ["part"]) == {}


def test_round_outer_sweep_clears_a_cube_only_corner(monkeypatch):
    import trimesh
    from colorsplit.clearance_pocket import _frame

    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    mod = runpy.run_path(str(bench / "robot_owned_shell_motion.py"))
    mover = trimesh.creation.box()
    obstacle = trimesh.creation.box(extents=[.01,.01,.2]).apply_translation([.5875,.5875,1.])
    frame = _frame("+Z")
    check = mod["validate_envelope"]
    cubic = mod["motion_envelope"](mover, frame, 2., .1, "cube")
    round_bound = mod["motion_envelope"](mover, frame, 2., .1, "round_outer")
    assert check(cubic, {"obstacle":obstacle}, {})["status"] == "blocked"
    assert check(round_bound, {"obstacle":obstacle}, {})["status"] == "clear_in_model"
