from pathlib import Path
import runpy

import pytest


def test_box_witness_finds_crossings_not_tangencies(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    fn = runpy.run_path(str(folder / "audit_authored_color_slices.py"))["count_box_crossings"]
    moves = [
        [[-2, .5, .5], [2, .5, .5]],  # passes through, both endpoints outside
        [[-.1, .02, .5], [2, .02, .5]],  # just tangent to the inset
        [[.5, .5, 2], [.5, .5, .4]],  # enters from above
        [[2, .5, .4], [.99, .5, .4]],  # too shallow
        [[-.1, -.1, .5], [.02, .02, .5]],  # touches one corner
    ]
    assert fn(moves, [0, 0, 0], [1, 1, 1]) == 2
    assert fn([], [0, 0, 0], [1, 1, 1]) == 0
    with pytest.raises(ValueError):
        fn(moves, [0, 0, 0], [.01, 1, 1])
