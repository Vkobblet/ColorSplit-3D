from pathlib import Path
import runpy

import numpy as np
import pytest


def test_box_sweep_clearance_matches_analytic_volume(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    audit = runpy.run_path(str(folder / "audit_authored_clearance.py"))
    fixtures = runpy.run_path(str(folder / "audit_authored_color_parts.py"))
    for name in audit["CASES"]:
        host, insert = fixtures["fixture"](name)
        for margin in audit["MARGINS"]:
            expected = audit["analytic_reference"](name, margin)
            actual = audit["lateral_sweep"](host, insert, margin)
            assert np.allclose(actual, expected, atol=1e-4, rtol=0)
        expected = audit["analytic_reference"](name, .15)
        assert np.allclose(audit["lateral_sweep"](host.copy().apply_translation([11, -7, 4]),
                                                  insert.copy().apply_translation([11, -7, 4]), .15),
                           expected, atol=1e-4, rtol=0)


def test_lateral_margin_distinguishes_contact_and_blocks_invalid_inputs(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    audit = runpy.run_path(str(folder / "audit_authored_clearance.py"))
    fixtures = runpy.run_path(str(folder / "audit_authored_color_parts.py"))
    sweep = audit["lateral_sweep"]
    host, insert = fixtures["fixture"]("tangent")
    assert sweep(host, insert, 0.) == (0., 0.)
    assert sweep(host, insert, .01)[1] > 1.
    with pytest.raises(ValueError, match="nonnegative"):
        sweep(host, insert, -.01)
    rotated = insert.copy().apply_transform(fixtures["trimesh"].transformations.rotation_matrix(
        np.pi / 4, [0, 0, 1]))
    with pytest.raises(ValueError, match="rectangular"):
        sweep(host, rotated, 0.)
