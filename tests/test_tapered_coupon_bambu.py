import csv
from pathlib import Path


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def matrix(name):
    with (BENCH / name).open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    data = {(r["part"], r["nozzle_mm"], r["supports"]): r for r in rows}
    assert len(rows) == len(data) == 10
    return data


def test_matched_bambu_coupons_distinguish_flat_support_from_conical():
    bambu = matrix("tapered_fit_coupon_bambu_results.csv")
    orca = matrix("tapered_fit_coupon_slice_results.csv")
    assert bambu.keys() == orca.keys()
    for key, row in bambu.items():
        ref = orca[key]
        assert row["input_sha256"] == row["supplied_input_sha256"] == ref["supplied_input_sha256"]
        assert row["version"] == "02.09.02.65" and row["status"] == "sliced_clean"
        assert not row["warning"] and row["orca_bridge_moves"] == ref["bridge_moves"]
        if row["part"] != "pin":
            assert row["orca_support_peg_core_lines"] == ref["support_peg_core_lines"]
            assert row["model_peg_core_lines"] == row["model_peg_core_possible_arcs"] == "0"
            assert row["model_socket_core_lines"] == row["model_socket_core_possible_arcs"] == "0"
            assert int(row["bridge_moves"]) > 0
            if row["part"] == "socket-flat-0.25" and row["supports"] == "True":
                assert int(row["support_peg_core_lines"]) > 0
                assert int(row["support_peg_core_possible_arcs"]) > 0 and float(row["support_seconds"]) > 0
                continue
            assert row["support_peg_core_lines"] == row["support_peg_core_possible_arcs"] == "0"
        assert row["support_lines"] == row["support_arcs"] == "0"
        assert float(row["support_seconds"]) == 0
