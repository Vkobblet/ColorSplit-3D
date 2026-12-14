import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from audit_rgb_palette_budget import cell_cover, greedy_palettes, hits, top_k_bound


def bar(values, counts=None):
    points = np.column_stack((values, np.zeros(len(values), dtype=int),
                              np.zeros(len(values), dtype=int)))
    return points if counts is None else np.repeat(points, counts, axis=0)


def test_greedy_can_find_unobserved_center():
    rgb = bar([0, 48, 110, 190], [35, 35, 20, 10])
    palette = greedy_palettes(rgb, (1, 2, 4))
    assert hits(rgb, palette[1]).sum() == 70
    assert hits(rgb, palette[2]).sum() == 90
    assert hits(rgb, palette[4]).all()
    assert [24, 0, 0] in palette[2]


def test_cell_bounds_optimistic_but_not_necessarily_achievable():
    points = bar([0, 49])
    assert hits(points, [[24, 0, 0]]).sum() == 1
    assert top_k_bound(points, np.ones(2, dtype=int), 8, (1, 2)) == {1: 2, 2: 2}
    assert top_k_bound(points, np.ones(2, dtype=int), 16, (1,)) == {1: 2}


def test_inclusive_integer_aabb_threshold_agrees_with_brute_force():
    points = np.array([[39, 15, 15], [40, 15, 15], [0, 0, 0],
                       [35, 28, 16], [15, 15, 15], [255, 255, 255]])
    grid = np.indices((16, 16, 16)).reshape(3, -1).T
    exact = np.any(np.sum((points[None] - grid[:, None])**2, axis=2) <= 24**2, axis=0)
    cover = cell_cover(points, 16)
    assert np.array_equal(cover[0], np.flatnonzero(exact))
    assert cover[-1].tolist() == [5]


def test_reweighting_certificate_removes_repeat_coverage():
    from audit_rgb_palette_budget import coverage_matrix, reweighted_bound
    matrix = coverage_matrix([np.array([0, k]) for k in (1, 2, 3)], 4)
    weights = np.array([8, 2, 2, 2])
    bound, solved = reweighted_bound(matrix, weights, 2, rounds=2)
    assert solved >= 1
    assert bound == 12


def test_reweighted_certificate_is_valid_for_all_small_cell_unions():
    from itertools import combinations

    import pytest
    from audit_rgb_palette_budget import CERT_SCALE, coverage_matrix, verify_reweighted_bound

    rng = np.random.default_rng(1281)
    for _ in range(10):
        cells = [np.flatnonzero(row) for row in rng.random((7, 9)) > .6]
        matrix = coverage_matrix(cells, 9)
        weights = rng.integers(1, 100, size=9)
        units = rng.integers(0, weights * CERT_SCALE + 1)
        for k in (1, 2, 4):
            exact = max(weights[np.unique(np.concatenate(sel))].sum()
                        for sel in combinations(cells, k))
            assert exact <= verify_reweighted_bound(matrix, weights, k, units) <= weights.sum()
    units[0] = weights[0] * CERT_SCALE + 1
    with pytest.raises(ValueError):
        verify_reweighted_bound(matrix, weights, 2, units)
