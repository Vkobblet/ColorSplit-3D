import json
from pathlib import Path
import runpy
from zipfile import ZipFile

import pytest

from colorsplit.export import _coupon


@pytest.mark.parametrize(("actual_gap", "declared_gap", "expected"), [
    (.1, .1, "nominal_match"),
    (.4, .4, "nominal_match"),
    (.1, .4, "nominal_mismatch"),
])
def test_coupon_measurement_detects_replaced_geometry(tmp_path, actual_gap, declared_gap, expected):
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "fit_coupon_audit.py"
    bundle = tmp_path / "bundle.zip"
    joints = {"gap_mm_each_side": declared_gap, "gap_mm_axial": declared_gap,
              "diameter_mm": 2.7, "length_mm": 3.1}
    with ZipFile(bundle, "w") as archive:
        archive.writestr("report.json", json.dumps({"status": "accepted", "joints": joints}))
        for i, piece in enumerate(_coupon(actual_gap), 1):
            archive.writestr(f"fit-coupon/{i:02d}.stl", piece.export(file_type="stl"))
    report = runpy.run_path(str(script))["audit"](bundle)
    assert report["status"] == expected
    assert report["physical_fit_verified"] is False
    assert report["axial_gap_mm"] == pytest.approx(actual_gap, abs=1e-6)
    assert [s["radial_vertex_gap_mm"] for s in report["sections"]] == pytest.approx([actual_gap] * 3, abs=1e-6)
