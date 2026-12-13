"""Recheck both straight extraction orders on reimported QA STLs."""

import argparse
import hashlib
from itertools import permutations
import json
from pathlib import Path

import numpy as np
import trimesh

from colorsplit.engine import _intersect, _one


def convex_sweep_bound(moving, fixed, travel):
    """Outer bound of a straight sweep; overlap is inconclusive, never proof of collision."""
    if not np.isfinite(travel) or travel <= 0 or len(moving.vertices) > 60_000:
        raise ValueError("invalid or oversized convex sweep")
    points = np.concatenate((moving.vertices, moving.vertices + [0, 0, travel]))
    hull = trimesh.convex.convex_hull(points)
    if not _one(hull):
        raise ValueError("invalid convex envelope")
    volumes = [_intersect(part, hull) for part in fixed]
    if not np.isfinite(volumes).all():
        raise ValueError("nonfinite swept volume")
    maximum = max(volumes)
    return dict(max_envelope_intersection_mm3=maximum,
                status="no_overlap_above_tolerance" if maximum <= 1e-5 else "inconclusive_overlap")


def sweep_extraction(host, inserts, *, poses=26, bounds_check=False):
    """Sample vertical motions in each order; this is not a continuous proof."""
    if len(inserts) != 2 or type(poses) is not int or not 2 <= poses <= 101:
        raise ValueError("two inserts and 2–101 sampled positions required")
    if not all(_one(p) for p in (host, *inserts)):
        raise ValueError("expected three positive connected solids")
    end = max(p.bounds[1, 2] for p in (host, *inserts))
    orders = []
    for order in permutations(range(2)):
        moving_results = []
        for i, index in enumerate(order):
            original = inserts[index]
            travel = float(end-original.bounds[0, 2]+.5)
            fixed = (host, *(inserts[k] for k in order[i+1:]))
            maximum = 0.
            first_collision = None
            for z in np.linspace(0, travel, poses):
                moved = original.copy().apply_translation([0, 0, z])
                overlap = max(_intersect(part, moved) for part in fixed)
                maximum = max(maximum, overlap)
                if overlap > 1e-5 and first_collision is None:
                    first_collision = float(z)
            motion = dict(insert=index+1, travel_mm=travel, max_intersection_mm3=maximum,
                          first_collision_mm=first_collision)
            if bounds_check:
                motion["convex_sweep"] = convex_sweep_bound(original, fixed, travel)
            moving_results.append(motion)
        orders.append(dict(order=[i+1 for i in order], motions=moving_results,
                           passed=all(x["first_collision_mm"] is None for x in moving_results)))
    return dict(sampled_poses_per_motion=poses, orders=orders)


def inspect(directory, *, bounds_check=False):
    paths = [Path(directory) / f"{n}.stl" for n in ("host", "insert-a", "insert-b")]
    parts = [trimesh.load_mesh(path) for path in paths]
    return dict(stl_sha256=[hashlib.sha256(path.read_bytes()).hexdigest() for path in paths],
                **sweep_extraction(parts[0], parts[1:], bounds_check=bounds_check))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", help="QA directory containing the host and two assembled-coordinate STLs")
    parser.add_argument("--convex-sweep", action="store_true", help="also bound all straight translation positions")
    args = parser.parse_args()
    print(json.dumps(inspect(args.directory, bounds_check=args.convex_sweep)))
