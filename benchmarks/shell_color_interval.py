"""Feasible and certified optimistic scores for one RGB per fixed shell."""

from itertools import product
from math import isqrt

import numpy as np


DIRECTIONS = np.asarray([d for d in product((-1, 0, 1), repeat=3)
                         if next((x for x in d if x), 0) > 0], dtype=np.int32)


def projection_upper(rgb, radius=24):
    """Integer RGB hits within any Euclidean ball are in each projected window."""
    if not len(rgb):
        return 0
    upper = len(rgb)
    indices = np.arange(len(rgb))
    # For an integer projection, floor(2*r*||d||) is safe and exact;
    # use integer arithmetic so neither diagonals nor tangencies round down.
    for direction in DIRECTIONS:
        values = np.sort(rgb.astype(np.int32) @ direction)
        width = isqrt(4 * radius**2 * int(direction @ direction))
        counts = np.searchsorted(values, values + width, side="right") - indices
        upper = min(upper, int(counts.max()))
    return upper


def candidate_rgb(rgb, radius=24):
    """Select an RGB and count its matches, without claiming optimality."""
    if not len(rgb):
        return None, 0
    points, counts = np.unique(rgb.astype(np.int32), axis=0, return_counts=True)
    by_freq = np.argsort(-counts, kind="stable")[:12]
    coarse, ids, c = np.unique(points // 16, axis=0, return_inverse=True, return_counts=True)
    coarse_counts = np.bincount(ids, weights=counts, minlength=len(c))
    by_bin = np.argsort(-coarse_counts, kind="stable")[:12]
    seeds = [*points[by_freq], *np.minimum(coarse[by_bin]*16 + 8, 255),
             np.rint(np.mean(rgb, axis=0)).astype(np.int32),
             np.rint(np.median(rgb, axis=0)).astype(np.int32)]

    def score(p):
        delta = points - p
        return int(counts[np.einsum("ni,ni->n", delta, delta) <= radius**2].sum())

    best = max(seeds, key=score)
    for step in (16, 8, 4, 2, 1):
        shifts = np.eye(3, dtype=np.int32) * step
        best = max([best, *np.clip(best + shifts, 0, 255), *np.clip(best - shifts, 0, 255)],
                   key=score)
    return best, score(best)


def candidate_lower(rgb, radius=24):
    return candidate_rgb(rgb, radius)[1]


def group_interval(labels, rgb, positive, radius=24):
    """Sum independent bounds for all shells and for existing closed shells."""
    order = np.argsort(labels, kind="stable")
    limits = np.r_[0, np.cumsum(np.bincount(labels, minlength=len(positive)))]
    counts = np.array([
        (candidate_lower(values, radius), projection_upper(values, radius))
        for a, b in zip(limits[:-1], limits[1:], strict=True)
        for values in (rgb[order[a:b]],)
    ])
    if np.any(counts[:, 0] > counts[:, 1]):
        raise AssertionError("an evaluated RGB beat the proven upper bound")
    return counts.sum(axis=0), counts[positive].sum(axis=0)
