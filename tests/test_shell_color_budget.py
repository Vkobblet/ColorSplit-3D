import csv
from itertools import combinations
from pathlib import Path
import runpy

import numpy as np


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def _audit(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH))
    return runpy.run_path(str(BENCH / "shell_color_budget.py"))


def test_window_budget_matches_exhaustive_weighted_distinct_interval_unions(monkeypatch):
    choose = _audit(monkeypatch)["window_budget"]
    rng = np.random.default_rng(42)
    for _ in range(12):
        points = rng.integers(-7, 9, 20)
        counts = choose(points, 3, 4)
        for k, count in enumerate(counts, 1):
            coverage = max(
                np.logical_or.reduce([(p <= points) & (points <= p+3) for p in starts]).sum()
                for starts in combinations(np.unique(points), k)
            )
            assert count == coverage
    assert choose(np.array([], dtype=int), 3, 4).tolist() == [0]*4


def test_multi_color_interval_keeps_one_color_case_and_can_cover_distinct_colors(monkeypatch):
    audit = _audit(monkeypatch)
    points = np.array([[0, 0, 0], [1, 0, 0], [125, 0, 0], [250, 0, 0]])
    for method in ("palette_upper", "palette_lower"):
        assert audit[method](points, 4).tolist() == [2, 3, 4, 4]


def test_real_model_budget_is_monotone_and_includes_prior_single_color_bounds():
    with (BENCH / "source_shell_color_budget_04.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    with (BENCH / "source_shell_color_interval_04.csv").open(newline="", encoding="utf-8") as file:
        prior = {(r["input"], r["phase"]): r for r in csv.DictReader(file)}
    assert len(rows) == len(prior) == 11
    for row in rows:
        before = prior[row["input"], row["phase"]]
        assert row["input_sha256"] == before["input_sha256"]
        if row["status"] != "measured":
            assert row["status"] == before["status"] == "diagnostic_refused"
            continue
        assert row["k1_lower_pct"] == before["tested_color_lower_pct"]
        assert row["k1_upper_pct"] == before["projection_color_upper_pct"]
        for prefix in ("", "closed_"):
            lo = [float(row[f"k{k}_{prefix}lower_pct"]) for k in range(1, 5)]
            hi = [float(row[f"k{k}_{prefix}upper_pct"]) for k in range(1, 5)]
            assert lo == sorted(lo) and hi == sorted(hi)
            assert all(0 <= l <= h <= 100 for l, h in zip(lo, hi, strict=True))
