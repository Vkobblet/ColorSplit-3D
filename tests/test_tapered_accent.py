import csv
from pathlib import Path
import runpy

import numpy as np
import pytest


def test_triangle_plane_color_area_matches_analytic_subtriangle():
    module = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                              "benchmarks" / "audit_tapered_accent.py"))
    triangles = np.array([[[0., 0., 0.], [2., 0., 0.], [0., 0., 2.]]])
    # Whole area 2; at Z=1 the upper similar triangle has area 0.5.
    result = module["area_below"](triangles, 2, 1.)
    assert result.tolist() == pytest.approx([1.5])


def test_accent_loss_is_not_detectable_from_global_acceptance_alone():
    path = Path(__file__).resolve().parents[1] / "benchmarks" / "tapered_accent_results.csv"
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len({(row["accent_width_mm"], row["palette_budget"]) for row in rows}) == 10
    for row in rows:
        width = float(row["accent_width_mm"])
        if width == 5.:
            assert row["reason"] == "color_threshold" and row["parts"] == "0"
            assert float(row["two_exact_rgb_area_upper_bound"]) < .95
        else:
            assert row["status"] == "accepted" and row["parts"] == "2"
            assert float(row["score"]) >= .95
            assert float(row["rgb24_planar_area_fraction"]) == pytest.approx(
                float(row["two_exact_rgb_area_upper_bound"]), abs=1e-6
            )
            assert float(row["accent_exact_area_fraction"]) == 0.
            assert "#2EEC3E" not in row["exported_palette"]
