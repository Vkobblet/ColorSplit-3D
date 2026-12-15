import csv
from pathlib import Path
import runpy


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def test_fit_coupon_roundtrip_and_negative_controls(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH))
    generate = runpy.run_path(str(BENCH / "audit_tapered_fit_coupons.py"))["generate"]
    staged = tmp_path / "coupons"
    rows, tight, shallow = generate(staged)
    assert len(rows) == 10 and len(list(staged.glob("*.stl"))) == 11
    assert tight > 4 and shallow > 1
    assert len({r["pin_sha256"] for r in rows}) == 1
    for row in rows:
        assert row["roundtrip_radial_error_mm"] < 1e-5
        assert row["seated_overlap_mm3"] < 1e-5 and row["straight_sweep_overlap_mm3"] < 1e-5
        assert row["center_roof_thickness_mm"] >= 1.9
        if row["radial_gap_mm"] == .10:
            assert row["offset_020_sweep_overlap_mm3"] > 1
        else:
            assert row["offset_020_sweep_overlap_mm3"] < 1e-5


def test_bridge_counter_ignores_startup_template_and_nonextruding_moves(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH))
    count = runpy.run_path(str(BENCH / "audit_tapered_coupon_slices.py"))["bridge_counts"]
    payload = """; filament_end_gcode = "; filament end gcode"
; CHANGE_LAYER
; FEATURE: Bridge
G1 X1
G1 E0.5
G1 X2 E-.03
G1 X3 E.2
; CHANGE_LAYER
; FEATURE: Internal Bridge
G1 Y2 E.4
; filament end gcode
G1 X4 E.6
"""
    assert count(payload) == dict(bridge_moves=1, bridge_layers=1,
                                  internal_bridge_moves=1, internal_bridge_layers=1)


def test_nominal_coupon_matrix_supports_differ_by_roof_without_warnings():
    with (BENCH / "tapered_fit_coupon_slice_results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 10
    assert len({(r["part"], r["nozzle_mm"], r["supports"]) for r in rows}) == 10
    for row in rows:
        assert row["status"] == "sliced_clean" and row["monochrome_toolpath"] == "True"
        if row["part"] == "pin":
            assert row["supports"] == "False" and row["bridge_moves"] == "0"
            continue
        assert row["model_peg_core_lines"] == "0"
        if row["part"] == "socket-flat-0.25":
            assert int(row["bridge_moves"]) > 0
            if row["supports"] == "True":
                assert int(row["support_peg_core_lines"]) > 0 and float(row["support_g"]) > 0
                continue
        assert row["support_peg_core_lines"] == "0" and float(row["support_g"]) == 0
