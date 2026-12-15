from pathlib import Path
import runpy


def test_pocket_probe_detects_model_centerlines_and_keeps_floor_control(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    measure = runpy.run_path(str(folder / "audit_uv_island_pockets.py"))["measure_bands"]
    clean = ["G90", "M83", "; FEATURE: Support probe target",
             "G0 X-1 Y0 Z6.8", "G1 X1 E.1", "G0 X-1 Z7.5", "G0 X1"]
    dimensions = ([0., 0., 7.], [0., 0., 8.], [0., 0., 6.7], .2, .1)
    assert measure(clean, *dimensions) == (0, 1)
    assert measure([*clean, "G1 X-1 E.1"], *dimensions) == (1, 1)
    # A hit in the one-layer exclusion just above the floor is not open-core evidence.
    assert measure([*clean, "G0 Z7.05", "G1 X-1 E.1"], *dimensions) == (0, 1)
