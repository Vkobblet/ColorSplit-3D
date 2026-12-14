from pathlib import Path
import runpy


def test_repair_pilot_keeps_inlay_result_and_host_shape_separate(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    generator = runpy.run_path(str(folder / "texture_island_control.py"))["generate"]
    source = tmp_path / "islands.glb"
    generator(source)

    import audit_uv_screen_holdout
    def refusal(tree, asset, mode, timeout, *, repair_pitch):
        assert asset == source and mode == "uv" and repair_pitch == .6
        return {"digital_pair": False, "reason": "no_joint_candidate_passed"}, None
    monkeypatch.setattr(audit_uv_screen_holdout, "trial", refusal)

    assess = runpy.run_path(str(folder / "audit_uv_repair_pilot.py"))["assess"]
    report = assess(source, tmp_path, .6)
    assert report["screen"]["digital_pair"] is False
    assert report["measured_host_method"] == "weld_manifold"
    assert report["projection"]["source_depth_match"] > .995
    assert report["surface"]["raw_source_to_union"]["p95_mm"] < 1e-5
