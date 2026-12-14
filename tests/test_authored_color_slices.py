from pathlib import Path
import runpy

import pytest


def test_box_witness_finds_crossings_not_tangencies(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    fn = runpy.run_path(str(folder / "audit_authored_color_slices.py"))["count_box_crossings"]
    moves = [
        [[-2, .5, .5], [2, .5, .5]],  # passes through, both endpoints outside
        [[-.1, .02, .5], [2, .02, .5]],  # just tangent to the inset
        [[.5, .5, 2], [.5, .5, .4]],  # enters from above
        [[2, .5, .4], [.99, .5, .4]],  # too shallow
        [[-.1, -.1, .5], [.02, .02, .5]],  # touches one corner
    ]
    assert fn(moves, [0, 0, 0], [1, 1, 1]) == 2
    assert fn([], [0, 0, 0], [1, 1, 1]) == 0
    with pytest.raises(ValueError):
        fn(moves, [0, 0, 0], [.01, 1, 1])


def test_cross_slicer_socket_evidence_preserves_fixtures_and_negative_controls():
    import csv
    benchmark = Path(__file__).resolve().parents[1] / "benchmarks"

    with (benchmark / "authored_color_orca_results.csv").open(newline="", encoding="utf-8") as file:
        orca = {(r["case"], r["part"], r["nozzle_mm"]): r for r in csv.DictReader(file)}
    with (benchmark / "authored_color_bambu_results.csv").open(newline="", encoding="utf-8") as file:
        bambu = {(r["case"], r["part"], r["nozzle_mm"]): r for r in csv.DictReader(file)}
    assert set(bambu) == {(case, part, nozzle)
                          for case, part in (("open_025", "host"), ("open_025", "insert"),
                                             ("interfering", "host"), ("enclosed_vented", "host"))
                          for nozzle in ("0.2", "0.4")}
    for key, row in bambu.items():
        assert row["supplied_input_sha256"] == orca[key]["supplied_input_sha256"]
        assert row["source_sha256"] == orca[key]["source_sha256"]
        assert row["status"] == "sliced_clean"
        assert row["physical_print_verified"] == row["supports_enabled"] == "False"
        assert row["changes"] == "0"
    for results in (orca, bambu):
        for nozzle in ("0.2", "0.4"):
            closed = results["enclosed_vented", "host", nozzle]
            assert int(closed["model_nominal_insert_hits"]) == 0
            assert int(closed["model_nominal_upward_sweep_hits"]) > 0
            overlapping = results["interfering", "host", nozzle]
            assert overlapping["original_axial_interference"] == "True"
            assert bool(int(overlapping["model_nominal_insert_hits"])) == (nozzle == "0.2")
