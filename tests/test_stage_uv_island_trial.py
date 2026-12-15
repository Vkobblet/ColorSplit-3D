from pathlib import Path
import runpy


def test_uv_pair_stage_checks_refused_and_successful_trials(tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    source = tmp_path / "islands.glb"
    runpy.run_path(str(folder / "texture_island_control.py"))["generate"](source, 2)
    stage = runpy.run_path(str(folder / "stage_uv_island_trial.py"))["stage"]
    blocked = tmp_path / "blocked"
    assert stage(source, blocked, pitch=.25, nozzle=.4)["status"] == "no_trial_parts"
    assert not blocked.exists()
    runpy.run_path(str(folder / "texture_island_control.py"))["generate"](source, 15)
    output = tmp_path / "qa"
    report = stage(source, output, pitch=.4, nozzle=.4)
    assert report["status"] == "qa_staged"
    assert report["reloaded_overlap_mm3"] == [0, 0, 0]
    assert all(part["valid_round_trip"] for part in report["parts"])
    assert sorted(p.name for p in output.iterdir()) == ["host.stl", "insert-a.stl", "insert-b.stl"]
