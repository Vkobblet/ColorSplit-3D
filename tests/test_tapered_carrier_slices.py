import csv
import json
from pathlib import Path
import runpy

import pytest


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"
PARTS = {"blue-base", "red-carrier", "green-ring", "red-cap"}


def test_pinned_orca_carrier_evidence_covers_both_complete_assemblies():
    with (BENCH / "tapered_carrier_a1_orca_results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    expected = {(width, part, nozzle) for width in ("2.0", "5.0") for part in PARTS
                for nozzle in ("0.2", "0.4")}
    assert len(rows) == len(expected)
    assert {(row["belt_mm"], row["part"], row["nozzle_mm"]) for row in rows} == expected
    assert len({row["supplied_input_sha256"] for row in rows}) == 7
    for row in rows:
        assert row["version"] == "2.5.3" and row["status"] == "sliced_clean"
        assert not row["plate_warning"] and not json.loads(row["warnings"])
        assert row["monochrome_toolpath"] == "True" and row["supports"] == "False"
        assert float(row["support_g"]) == 0
        assert float(row["estimated_seconds"]) > 0 and float(row["estimated_filament_g"]) > 0
        assert int(row["layers"]) == int(row["outer_wall_layers"]) > 0
        if row["part"] == "green-ring":
            assert int(row["layers"]) == round(float(row["belt_mm"]) / float(row["nominal_layer_mm"]))


def test_changed_staged_mesh_is_rejected_before_launching_orca(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH))
    module = runpy.run_path(str(BENCH / "audit_tapered_carrier_slices.py"))
    stage = tmp_path / "carrier-2.0"
    stage.mkdir()
    (stage / "manifest.json").write_text(json.dumps({
        "status": "qa_staged_not_sliced",
        "width_mm": 2.0,
        "parts": [{"name": name, "sha256": "0" * 64} for name in module["PARTS"]],
    }))
    (stage / "blue-base.stl").write_bytes(b"changed")
    with pytest.raises(ValueError, match="staged input SHA differs before slicing"):
        module["run"](tmp_path / "not-installed", tmp_path, tmp_path, tmp_path / "out")
