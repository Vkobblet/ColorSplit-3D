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
