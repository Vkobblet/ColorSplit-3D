from pathlib import Path
import runpy

import pytest


def test_concave_socket_keeps_notch_without_missing_collision(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    module = runpy.run_path(str(folder / "audit_concave_socket_sweep.py"))
    rows = {(name, row["margin_xy_mm"]): row for name in module["DESIGNS"]
            for row in module["audit_case"](name)}
    assert len(rows) == 16
    for row in rows.values():
        assert row["union_sweep_overlap_mm3"] == pytest.approx(
            row["oracle_sweep_overlap_mm3"], abs=.0001
        )
        assert row["convex_hull_blocked"] == row["product_banded_blocked"] is True
        if row["product_face_sweep_blocked"] is not None:
            assert row["product_face_sweep_blocked"] == row["union_blocked"]
    assert sum(not row["union_blocked"] for row in rows.values()) == 6
    for name in ("L_open", "U_open"):
        assert not rows[name, .125]["union_blocked"]
        assert rows[name, .375]["union_blocked"]
    assert rows["L_roof", 0.]["static_overlap_mm3"] == 0.
    assert rows["L_roof", 0.]["union_blocked"]
    assert rows["U_offset", 0.]["static_overlap_mm3"] > 0.
