"""Recheck both straight extraction orders on reimported QA STLs."""

import argparse
import hashlib
from itertools import permutations, product
import json
from pathlib import Path

import numpy as np
import trimesh

from colorsplit.engine import _intersect, _one


def convex_sweep_bound(moving, fixed, travel, *, xy_margin=0.):
    """Outer bound of a straight sweep; overlap is inconclusive, never proof of collision."""
    if not np.isfinite(travel) or travel <= 0 or len(moving.vertices) > 60_000:
        raise ValueError("invalid or oversized convex sweep")
    if not np.isfinite(xy_margin) or not 0 <= xy_margin <= 1:
        raise ValueError("use a lateral margin between 0 and 1 mm")
    offsets = [(x,y,z) for x,y in product((-xy_margin, xy_margin), repeat=2)
               for z in (0, travel)] if xy_margin else [(0, 0, 0), (0, 0, travel)]
    points = np.concatenate([moving.vertices + offset for offset in offsets])
    hull = trimesh.convex.convex_hull(points)
    if not _one(hull):
        raise ValueError("invalid convex envelope")
    volumes = [_intersect(part, hull) for part in fixed]
    if not np.isfinite(volumes).all():
        raise ValueError("nonfinite swept volume")
    maximum = max(volumes)
    return dict(max_envelope_intersection_mm3=maximum,
                status="no_overlap_above_tolerance" if maximum <= 1e-5 else "inconclusive_overlap")


def sweep_extraction(host, inserts, *, poses=26, bounds_check=False, xy_margin=0.):
    """Sample vertical motions in each order; this is not a continuous proof."""
    if len(inserts) != 2 or type(poses) is not int or not 2 <= poses <= 101:
        raise ValueError("two inserts and 2–101 sampled positions required")
    if xy_margin and not bounds_check:
        raise ValueError("lateral margin requires a convex sweep")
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
                motion["convex_sweep"] = convex_sweep_bound(original, fixed, travel, xy_margin=xy_margin)
            moving_results.append(motion)
        orders.append(dict(order=[i+1 for i in order], motions=moving_results,
                           passed=all(x["first_collision_mm"] is None for x in moving_results)))
    result = dict(sampled_poses_per_motion=poses, orders=orders)
    if xy_margin:
        result["swept_xy_margin_per_axis_mm"] = xy_margin
    return result


def inspect(directory, *, bounds_check=False, xy_margin=0.):
    paths = [Path(directory) / f"{n}.stl" for n in ("host", "insert-a", "insert-b")]
    parts = [trimesh.load_mesh(path) for path in paths]
    return dict(stl_sha256=[hashlib.sha256(path.read_bytes()).hexdigest() for path in paths],
                **sweep_extraction(parts[0], parts[1:], bounds_check=bounds_check, xy_margin=xy_margin))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", help="QA directory containing the host and two assembled-coordinate STLs")
    parser.add_argument("--convex-sweep", action="store_true", help="also bound all straight translation positions")
    parser.add_argument("--xy-margin", type=float, default=0.,
                        help="also bound lateral shifts up to ±this amount in each axis (mm)")
    args = parser.parse_args()
    if args.xy_margin and not args.convex_sweep:
        parser.error("--xy-margin requires --convex-sweep")
    print(json.dumps(inspect(args.directory, bounds_check=args.convex_sweep, xy_margin=args.xy_margin)))
