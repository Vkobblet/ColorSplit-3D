import csv
from itertools import product
from pathlib import Path
import runpy

import numpy as np


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def test_projection_constraints_include_diagonals_and_tangencies():
    audit = runpy.run_path(str(BENCH / "shell_color_interval.py"))
    upper = audit["projection_upper"]
    assert upper(np.array([[0, 0, 0], [48, 0, 0]])) == 2
    assert upper(np.array([[0, 0, 0], [40, 40, 0]])) == 1
    assert upper(np.array([[0, 0, 0], [60, 0, 0], [120, 0, 0]])) == 1
    assert audit["candidate_lower"](np.array([[0, 0, 0], [30, 0, 0]])) == 2


def test_projected_and_feasible_scores_bracket_exhaustive_small_search():
    audit = runpy.run_path(str(BENCH / "shell_color_interval.py"))
    rgb_space = np.array(list(product(range(9), repeat=3)))
    rng = np.random.default_rng(42)
    for _ in range(12):
        points = rng.integers(0, 9, (20, 3))
        true_best = ((np.square(rgb_space[:, None] - points[None]).sum(axis=2) <= 4).sum(axis=1)).max()
        assert audit["candidate_lower"](points, 2) <= true_best <= audit["projection_upper"](points, 2)


def test_pinned_public_interval_results_bound_both_sampling_pitches():
    for pitch in ("0.8", "0.4"):
        with (BENCH / f"source_shell_color_interval_{pitch.replace('.', '')}.csv").open(
            newline="", encoding="utf-8"
        ) as file:
            rows = list(csv.DictReader(file))
        assert len(rows) == 11
        measured = [r for r in rows if r["status"] == "measured"]
        assert len(measured) == 10 and {r["pitch_mm"] for r in measured} == {pitch}
        for row in measured:
            lo, hi, prior = (float(row[k]) for k in ("tested_color_lower_pct",
                            "projection_color_upper_pct", "one_color_per_shell_ceiling_pct"))
            assert 0 < lo <= hi <= prior
            if row["input"].endswith("BarramundiFish.glb"):
                assert 30 < lo <= hi < 32
                assert hi < prior - 30
