from pathlib import Path
import runpy

import pytest


def test_convex_socket_cases_match_planar_oracle_and_keep_negative_controls(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    module = runpy.run_path(str(folder / "audit_convex_socket_sweep.py"))
    rows = {(name, row["margin_x_y_mm"]): row for name in module["DESIGNS"]
            for row in module["audit_case"](name)}
    assert len(rows) == 25
    assert sum(r["bbox_blocked"] and not r["convex_blocked"] for r in rows.values()) == 5
    for row in rows.values():
        assert row["convex_sweep_overlap_mm3"] == pytest.approx(
            row["oracle_sweep_overlap_mm3"], abs=.0001
        )
        assert row["convex_blocked"] == row["product_banded_blocked"]
        if row["product_face_sweep_blocked"] is not None:
            assert row["convex_blocked"] == row["product_face_sweep_blocked"]
    for blocked in ("octagon_misindexed", "octagon_offset", "octagon_roof"):
        assert rows[blocked, 0.]["convex_blocked"]
    assert rows["octagon_roof", 0.]["rest_overlap_mm3"] == 0.
