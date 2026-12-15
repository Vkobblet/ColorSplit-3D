"""Palette-only bounds with K free RGB values per unchanged source shell."""

from math import isqrt

import numpy as np

from shell_color_interval import DIRECTIONS, candidate_rgb


def window_budget(projected, width, budget):
    """Max counts covered by up to K equal-width intervals on a 1-D histogram."""
    values, counts = np.unique(projected, return_counts=True)
    prefix = np.r_[0, np.cumsum(counts)]
    right = np.searchsorted(values, values + width, side="right")
    dp = np.zeros(len(values) + 1, dtype=np.int64)
    results = []
    for _ in range(budget):
        # If starting at i, include [i, right[i]) once, then score later
        # points independently. The suffix max handles skipping start bins.
        choices = prefix[right] - prefix[:-1] + dp[right]
        dp[:-1] = np.maximum.accumulate(choices[::-1])[::-1]
        results.append(int(dp[0]))
    return np.asarray(results, dtype=np.int64)


def palette_upper(rgb, budget, radius=24):
    bound = np.full(budget, len(rgb), dtype=np.int64)
    for direction in DIRECTIONS:
        width = isqrt(4 * radius**2 * int(direction @ direction))
        np.minimum(bound, window_budget(rgb.astype(np.int32) @ direction, width, budget), out=bound)
    return bound


def palette_lower(rgb, budget, radius=24):
    remain = rgb.astype(np.int32)
    count, results = 0, []
    for _ in range(budget):
        if len(remain):
            point, found = candidate_rgb(remain, radius)
            delta = remain - point
            matches = np.einsum("ni,ni->n", delta, delta) <= radius**2
            if int(matches.sum()) != found:
                raise AssertionError("candidate scoring disagree")
            count += found
            remain = remain[~matches]
        results.append(count)
    return np.asarray(results, dtype=np.int64)


def group_budget(labels, rgb, positive, budget=4, radius=24):
    order = np.argsort(labels, kind="stable")
    limits = np.r_[0, np.cumsum(np.bincount(labels, minlength=len(positive)))]
    counts = np.array([
        (palette_lower(values, budget, radius), palette_upper(values, budget, radius))
        for a, b in zip(limits[:-1], limits[1:], strict=True)
        for values in (rgb[order[a:b]],)
    ])
    if np.any(counts[:, 0] > counts[:, 1]):
        raise AssertionError("a tested palette beat the optimistic bound")
    return counts.sum(axis=0), counts[positive].sum(axis=0)
