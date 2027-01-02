"""Bound source surface area blocked by an independently seated solid."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import trimesh as tr

from colorsplit.body_audit import _solid_occupancy, _subdivide_triangles, _triangle_areas
from colorsplit.engine import _closest

_MARGIN_MM = 1e-5


def interior_ownership_bound(source, solid, *, limit=1.5, gap=.10, budget=100_000):
    """Return a conservative area bound for interior points deeper than limit minus gap.

    A stationary host with the requested clearance is outside the seated solid.
    A path from an interior source point to that host must first cross the solid
    boundary, then travel at least the clearance distance.
    """
    if (not np.isfinite([limit, gap]).all() or not 0 <= gap <= limit or limit <= 0
            or not isinstance(budget, (int, np.integer)) or budget < 1):
        raise ValueError("Expected a positive shape limit, a gap within it and a positive budget.")
    if not solid.is_volume:
        raise ValueError("Expected a closed, consistently oriented obstruction.")
    triangles = source.triangles
    areas = _triangle_areas(triangles)
    total_area = float(areas.sum())
    if not np.isfinite(total_area) or total_area <= 0:
        raise ValueError("Expected positive finite source surface area.")

    threshold = limit - gap
    blocked = excluded = 0.
    pending = triangles
    while len(pending) and budget > 0:
        if len(pending) > budget:
            selected = np.argsort(-areas, kind="stable")[:budget]
            pending, areas = pending[selected], areas[selected]
        budget -= len(pending)
        centers = pending.mean(axis=1)
        distances, _ = _closest(solid, centers)
        if not np.isfinite(distances).all():
            break
        radii = np.linalg.norm(pending - centers[:, None], axis=2).max(axis=1)
        shallow = distances + radii + _MARGIN_MM <= threshold
        separated = ~shallow & (distances > radii + _MARGIN_MM)
        sides = np.zeros(len(centers), dtype=np.int8)
        sides[separated] = _solid_occupancy(solid, centers[separated])
        deep = (sides == 1) & (distances - radii - _MARGIN_MM > threshold)
        outside = shallow | (sides == -1)
        blocked += float(areas[deep].sum())
        excluded += float(areas[outside].sum())
        undecided = pending[~(deep | outside)]
        if not budget or not len(undecided):
            break
        # Limit temporary subdivision to faces that can still use the budget.
        if len(undecided) > budget:
            order = np.argsort(-_triangle_areas(undecided), kind="stable")
            undecided = undecided[order[:budget]]
        pending = _subdivide_triangles(undecided)
        areas = _triangle_areas(pending)

    return {
        "source_area_mm2": total_area,
        "interior_conflict_fraction": min(1., blocked / total_area),
        "excluded_from_bound_fraction": min(1., excluded / total_area),
        "unresolved_fraction": max(0., 1. - (blocked + excluded) / total_area),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Source surface in millimeters")
    parser.add_argument("solid", type=Path, help="Seated obstruction in the same millimeter frame")
    parser.add_argument("--limit", type=float, default=1.5)
    parser.add_argument("--gap", type=float, default=.10)
    parser.add_argument("--budget", type=int, default=100_000)
    args = parser.parse_args()
    source = tr.load_mesh(args.source)
    solid = tr.load_mesh(args.solid)
    try:
        report = interior_ownership_bound(source, solid, limit=args.limit, gap=args.gap, budget=args.budget)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
