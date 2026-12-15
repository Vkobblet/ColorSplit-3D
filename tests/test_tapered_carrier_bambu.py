import csv
from pathlib import Path


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def read_matrix(name):
    with (BENCH / name).open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    matrix = {(r["belt_mm"], r["part"], r["nozzle_mm"], r["support_mode"]): r for r in rows}
    assert len(rows) == len(matrix) == 24
    return matrix


def test_bambu_intrusion_uses_same_stl_as_orca_and_is_not_reported_as_warning():
    bambu = read_matrix("tapered_carrier_bambu_results.csv")
    orca = read_matrix("tapered_carrier_bore_results.csv")
    assert bambu.keys() == orca.keys()
    for key, row in bambu.items():
        ref = orca[key]
        assert row["input_sha256"] == row["supplied_input_sha256"] == ref["input_sha256"]
        assert row["status"] == "sliced_clean" and not row["warning"]
        assert row["version"] == "02.09.02.65"
        assert row["orca_support_peg_core_lines"] == ref["support_peg_core_lines"]
        assert row["model_peg_core_lines"] == row["model_peg_core_possible_arcs"] == "0"
        assert row["model_socket_core_lines"] == row["model_socket_core_possible_arcs"] == "0"
        if row["support_mode"] == "default":
            assert float(row["support_seconds"]) > 0
            assert 0 < int(row["support_peg_core_lines"]) <= int(row["support_socket_core_lines"])
        else:
            assert float(row["support_seconds"]) == 0
            assert row["support_lines"] == row["support_arcs"] == "0"
            assert row["support_peg_core_lines"] == row["support_peg_core_possible_arcs"] == "0"
            assert row["support_socket_core_lines"] == row["support_socket_core_possible_arcs"] == "0"
