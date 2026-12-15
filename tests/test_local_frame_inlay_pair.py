from pathlib import Path
import runpy


def test_cut_in_two_local_frames_and_reject_duplicate_insert(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    audit = runpy.run_path(str(folder / "audit_local_frame_inlay_pair.py"))
    path = tmp_path / "pair.glb"
    audit["generate"](path, 30, shear_deg=35)
    row = audit["probe"](path, 35, 30, .4)
    assert row["reason"] == "nominal_only"
    assert row["floor_loss_mm3"] < 1e-4
    assert row["overlap_mm3"] == row["sampled_mm3"] == row["bound_mm3"] == 0
    assert row["motions"] == 4
    assert row["duplicate_reason"] == "static_overlap"
    assert row["duplicate_overlap_mm3"] > 20
