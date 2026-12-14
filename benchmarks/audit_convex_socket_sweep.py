"""QA comparison of exact convex, box, and production sweeps on keyed prisms."""
import argparse
import csv
from itertools import product
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
import trimesh

from audit_authored_color_parts import EPS, box
from colorsplit import engine
from colorsplit.local_inlays import _sweep_blocked


DESIGNS = {
    "diamond_open": (4, .25, 0., 0., False),
    "octagon_open": (8, .10, 0., 0., False),
    "octagon_misindexed": (8, .10, 22.5, 0., False),
    "octagon_offset": (8, .10, 0., .20, False),
    "octagon_roof": (8, .25, 0., 0., True),
}
MARGINS = (0., .05, .10, .20, .30)


def corners(n, radius, rotation=0.):
    theta = np.arange(n) * (2*np.pi/n) + np.deg2rad(rotation)
    return radius * np.column_stack((np.cos(theta), np.sin(theta)))


def prism(points, low, high):
    vertices = np.vstack([np.column_stack((points, np.full(len(points), z)))
                          for z in (low, high)])
    return trimesh.convex.convex_hull(vertices)


def cross(a, b):
    return float(a[0]*b[1] - a[1]*b[0])


def area(points):
    return abs(sum(cross(a, b) for a, b in zip(points, np.roll(points, -1, axis=0)))) / 2


def clipped_area(subject, clipper):
    """Independent planar reference via convex polygon clipping, then shoelace area."""
    polygon = list(subject)
    for start, finish in zip(clipper, np.roll(clipper, -1, axis=0)):
        old, polygon = polygon, []
        for a, b in zip(old, old[1:]+old[:1]):
            u, v = cross(finish-start, a-start), cross(finish-start, b-start)
            if (u >= 0) != (v >= 0):
                polygon.append(a + (b-a)*u/(u-v))
            if v >= 0:
                polygon.append(b)
        if not polygon:
            return 0.
    return area(polygon)


def convex_margin(points, margin):
    enlarged = (points[:, None] + margin*np.array(list(product((-1, 1), repeat=2)))).reshape(-1, 2)
    return enlarged[ConvexHull(enlarged).vertices]


def fixture(name):
    n, gap, rotation, shift, roof = DESIGNS[name]
    insert_xy = corners(n, 2., rotation) + [shift, 0.]
    cavity_xy = corners(n, 2.+gap)
    cuts = [prism(cavity_xy, 3., 9. if roof else 13.)]
    if roof:
        # Vent below the nominal insert; it cannot change the lateral-only oracle.
        cuts.append(box((1.5, -.2, 3.05), (9., .2, 3.2)))
    host = engine._bool("difference", box((-8, -8, 0), (8, 8, 12)), *cuts)
    insert = prism(insert_xy, 3.35, 7.35)
    if not engine._one(host) or not engine._one(insert):
        raise ValueError("fixture must have a positive host and insert")
    return host, insert, insert_xy, cavity_xy, roof


def audit_case(name):
    host, insert, xy, cavity, roof = fixture(name)
    for margin in MARGINS:
        grown = convex_margin(xy, margin)
        padded = prism(grown, 3.35, 7.35)
        # Convex solid + straight segment: hull of the two endpoint poses
        # is the exact sweep. Here it equals footprint extrusion up to 12.5.
        moved = padded.vertices + [0., 0., 12.5-7.35]
        sweep = trimesh.convex.convex_hull(np.vstack((padded.vertices, moved)))
        outside = max(0., area(grown)-clipped_area(grown, cavity))
        expected_rest = 4*outside
        expected_sweep = 5.65*outside + 3*area(grown) if roof else 8.65*outside
        at_rest, axial = (engine._intersect(host, solid) for solid in (padded, sweep))
        low, high = sweep.bounds
        aabb = engine._intersect(host, box(low, high))
        normalized = max(0., axial)
        if (not np.allclose((at_rest, axial, sweep.volume),
                            (expected_rest, expected_sweep, area(grown)*9.15), atol=1e-4, rtol=0)
                or aabb+1e-4 < normalized):
            raise ValueError(f"{name} margin {margin}: geometry disagrees with planar oracle")
        direction = "+Z"
        legacy = _sweep_blocked(insert, host, direction, margin)
        face = _sweep_blocked(insert, host, direction, margin, nonconvex=True) if margin >= .10 else None
        yield dict(case=name, margin_x_y_mm=margin, radius_gap_mm=DESIGNS[name][1],
                   input_rotation_deg=DESIGNS[name][2], input_offset_x_mm=DESIGNS[name][3],
                   rest_overlap_mm3=round(at_rest, 6), convex_sweep_overlap_mm3=round(axial, 6),
                   oracle_sweep_overlap_mm3=round(expected_sweep, 6),
                   bbox_sweep_overlap_mm3=round(aabb, 6), convex_blocked=axial > EPS,
                   bbox_blocked=aabb > EPS, product_banded_blocked=legacy,
                   product_face_sweep_blocked=face)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = [r for case in DESIGNS for r in audit_case(case)]
    with args.output.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
