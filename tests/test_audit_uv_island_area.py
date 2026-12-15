from pathlib import Path
import runpy


def test_exact_area_cutoff_bounds_for_a_square(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    cutoff = runpy.run_path(str(folder / "audit_uv_island_area.py"))["area_cutoff"]
    assert cutoff(1.2, .4, .4) == {
        "min_pixels": 9, "max_pixels": 9, "required_pixels": 9,
        "status": "above_or_at_in_all_phases",
    }
    assert cutoff(1.2, .25, .4) == {
        "min_pixels": 16, "max_pixels": 25, "required_pixels": 24,
        "status": "phase_sensitive",
    }
    assert cutoff(.8, .25, .4)["status"] == "below_in_all_phases"


def test_glb_matches_independent_area_oracle_in_sampled_phases(tmp_path, monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    source = tmp_path / "islands.glb"
    runpy.run_path(str(folder / "texture_island_control.py"))["generate"](source, 3)
    evidence = runpy.run_path(str(folder / "audit_uv_island_area.py"))["evidence"]
    report = evidence(source, 3, .25)
    assert report["status"] == "fixture_verified"
    assert len(report["phases"]) == 16
    assert all(p["expected"] == p["observed"] for p in report["phases"])
    assert [r["empirical_pair_passes"] for r in report["area_only"]] == [16, 6]
    wrong_fixture = evidence(source, 2, .25)
    assert wrong_fixture["status"] == "fixture_mismatch"
    assert wrong_fixture["area_only"] == []
