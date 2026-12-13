from pathlib import Path

import numpy as np
import pytest


@pytest.mark.parametrize(("wrap", "expected"), [
    (10497, [3, 0, 3, 0, 0]),
    (33071, [0, 0, 3, 3, 3]),
    (33648, [0, 0, 3, 3, 0]),
])
def test_reference_sampler_folds_discrete_indices(monkeypatch, wrap, expected):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "benchmarks"))
    from check_core_sampler_reference import pixel_indices

    indices, near = pixel_indices(np.array([-.125, .125, .875, 1.125, 2.125]), 4, wrap)
    assert indices.tolist() == expected
    assert not near.any()


def test_reference_sampler_separates_grid_ties_from_clamped_exterior(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "benchmarks"))
    from check_core_sampler_reference import pixel_indices

    _, near = pixel_indices(np.array([-.25, .2500001, .375, 1.25]), 4, 33071)
    assert near.tolist() == [False, True, False, False]
