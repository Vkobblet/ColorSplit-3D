"""QA comparison of concave keyed prism sweeps against a rectangle-union oracle."""
import argparse
import csv
from pathlib import Path

import numpy as np
import trimesh

from audit_authored_color_parts import EPS, box
from colorsplit import engine
from colorsplit.local_inlays import _sweep_blocked


SHAPES = {
    "L": ((-2., -2., 2., -.75), (-2., -2., -.75, 2.)),
    "U": ((-2., -2., 2., -.75), (-2., -2., -.75, 2.), (.75, -2., 2., 2.)),
}
DESIGNS = {
    "L_open": ("L", .25, 0., False),
    "U_open": ("U", .25, 0., False),
    "U_offset": ("U", .25, .375, False),
    "L_roof": ("L", .25, 0., True),
}
MARGINS = (0., .125, .25, .375)


def expanded(items, margin=0., shift=0.):
    return [(x+shift-margin, y-margin, X+shift+margin, Y+margin)
            for x, y, X, Y in items]


def extruded(items, low, high):
    meshes = [box((x, y, low), (X, Y, high)) for x, y, X, Y in items]
    return engine._bool("union", *meshes)


def planar_areas(grown, cavity):
    """Independent 2D exact area by unique rectangle edge coordinates."""
    xs = sorted({x for x, _, X, _ in grown+cavity for x in (x, X)})
    ys = sorted({y for _, y, _, Y in grown+cavity for y in (y, Y)})
    total, outside = 0., 0.
    for x, X in zip(xs, xs[1:]):
        for y, Y in zip(ys, ys[1:]):
            px, py = (x+X)/2, (y+Y)/2
            def inside(rectangles):
                return any(lx < px < rx and ly < py < ry for lx, ly, rx, ry in rectangles)

            if inside(grown):
                cell = (X-x)*(Y-y)
                total += cell
                if not inside(cavity):
                    outside += cell
    return total, outside


def audit_case(case):
    shape, gap, shift, roof = DESIGNS[case]
    moving = expanded(SHAPES[shape], shift=shift)
    cavity = expanded(SHAPES[shape], margin=gap)
    cuts = [extruded(cavity, 3., 9. if roof else 13.)]
    if roof:
        # Vent lies below the nominal insert and even the tested Z padding.
        cuts.append(box((1.5, -1.6, 3.02), (9., -1.2, 3.10)))
    host = engine._bool("difference", box((-8., -8., 0.), (8., 8., 12.)), *cuts)
    insert = extruded(moving, 3.5, 7.5)
    if not engine._one(host) or not engine._one(insert):
        raise ValueError("fixture must have one positive host and one positive insert")
    for margin in MARGINS:
        grown = expanded(moving, margin)
        padded = extruded(grown, 3.5, 7.5)
        swept = extruded(grown, 3.5, 12.5)
        hull = trimesh.convex.convex_hull(swept.vertices)
        rest, direct, convex = [engine._intersect(host, solid) for solid in (padded, swept, hull)]
        area, outside = planar_areas(grown, cavity)
        expected = 5.5*outside + 3*area if roof else 8.5*outside
        if (not np.allclose((rest, direct, swept.volume), (4*outside, expected, 9*area),
                            atol=1e-4, rtol=0) or convex+1e-4 < direct):
            raise ValueError(f"{case} margin {margin}: sweep disagrees with planar oracle")
        # Face sweep cannot run at gap zero. The internal banded helper is
        # deliberately exercised there, not a claim about UI-supported values.
        banded = _sweep_blocked(insert, host, "+Z", margin)
        face = _sweep_blocked(insert, host, "+Z", margin, nonconvex=True) if margin else None
        yield dict(case=case, margin_xy_mm=margin, gap_xy_mm=gap, offset_x_mm=shift,
                   static_overlap_mm3=round(rest, 6), union_sweep_overlap_mm3=round(direct, 6),
                   oracle_sweep_overlap_mm3=round(expected, 6),
                   convex_hull_sweep_overlap_mm3=round(convex, 6), union_blocked=direct > EPS,
                   convex_hull_blocked=convex > EPS, product_banded_blocked=banded,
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
