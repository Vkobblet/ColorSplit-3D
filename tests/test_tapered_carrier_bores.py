import csv
from pathlib import Path
import runpy


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def test_bore_probe_distinguishes_crossing_clearance_and_outside_z(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH))
    count = runpy.run_path(str(BENCH / "audit_tapered_carrier_bores.py"))["bore_witnesses"]
    support = [
        ((-3., 0., 25.), (3., 0., 25.)),  # Crossing despite both endpoints outside.
        ((-3., 2.45, 25.), (3., 2.45, 25.)),  # Inside socket but outside peg.
        ((-3., 0., 28.), (3., 0., 28.)),  # Above both probes.
    ]
    model = [((-3., 0., 27.20), (3., 0., 27.20))]  # Above peg, below socket roof.
    assert count({"support": support, "model": model}, 24.) == {
        "support_peg_core_lines": 1, "support_socket_core_lines": 2,
        "model_peg_core_lines": 0, "model_socket_core_lines": 1,
    }


def test_pinned_orca_bore_matrix_distinguishes_clean_slice_from_clear_socket():
    with (BENCH / "tapered_carrier_bore_results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    with (BENCH / "tapered_carrier_a1_orca_results.csv").open(newline="", encoding="utf-8") as file:
        baseline = {(r["belt_mm"], r["part"], r["nozzle_mm"]): r for r in csv.DictReader(file)}
    keys = {(w, p, n, s) for w in ("2.0", "5.0") for p in ("red-carrier", "red-cap")
            for n in ("0.2", "0.4") for s in ("off", "default", "exclude_bridge")}
    assert len(rows) == len(keys)
    assert {(r["belt_mm"], r["part"], r["nozzle_mm"], r["support_mode"]) for r in rows} == keys
    bodies = {(r["belt_mm"], r["part"], r["nozzle_mm"]): r["print_body_sha256"]
              for r in rows if r["support_mode"] == "off"}
    for r in rows:
        key = r["belt_mm"], r["part"], r["nozzle_mm"]
        prior = baseline[r["belt_mm"], r["part"], r["nozzle_mm"]]
        assert r["input_sha256"] == prior["supplied_input_sha256"]
        assert r["status"] == "sliced_clean"
        assert r["model_peg_core_lines"] == r["model_socket_core_lines"] == "0"
        if r["support_mode"] == "default":
            assert r["print_body_sha256"] != bodies[key]
            assert 0 < int(r["support_peg_core_lines"]) <= int(r["support_socket_core_lines"])
            assert int(r["support_socket_core_lines"]) <= int(r["support_lines"])
            assert float(r["support_g"]) > 0
        else:
            assert r["print_body_sha256"] == bodies[key]
            assert r["support_peg_core_lines"] == r["support_socket_core_lines"] == r["support_lines"] == "0"
            assert float(r["support_g"]) == 0
            assert r["estimated_seconds"] == prior["estimated_seconds"]
            if r["support_mode"] == "off":
                assert r["gcode_sha256"] == prior["gcode_sha256"]
