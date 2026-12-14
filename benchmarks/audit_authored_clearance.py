"""Measure continuous axial sweep under a lateral tolerance budget for QA boxes."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np

from audit_authored_color_parts import CASES, EPS, box, separate_flat_colors
from colorsplit import engine
from colorsplit.io import load_model


MARGINS = (0., .01, .05, .10, .15, .20, .25, .30)


def lateral_sweep(host, insert, margin):
    """Expand the rectangle in XY only; measure intersection at rest and over +Z travel."""
    if not np.isfinite(margin) or margin < 0:
        raise ValueError("expected finite nonnegative lateral margin")
    lo, hi = insert.bounds
    if not insert.is_volume or not np.isclose(np.prod(hi-lo), insert.volume, rtol=1e-7, atol=EPS):
        raise ValueError("expected a solid axis-aligned rectangular insert")
    offset = np.array([margin, margin, 0.])
    lower, upper = lo-offset, hi+offset
    sweep_top = upper.copy()
    sweep_top[2] = max(upper[2], host.bounds[1, 2]+.5)
    return (engine._intersect(host, box(lower, upper)),
            engine._intersect(host, box(lower, sweep_top)))


def analytic_reference(name, margin):
    """Volume oracle from fixture dimensions; valid only for the declared margins."""
    gap, trapped = CASES[name]
    if not np.isfinite(margin) or not 0 <= margin <= .30:
        raise ValueError("margin outside fixture oracle range")
    width = 4 + 2*margin
    cavity_width = 4 + 2*gap
    rim = max(0., width**2 - cavity_width**2)
    if trapped:
        vent = max(0., margin-gap)*.6*.6
        return rim*4 - vent, rim*5.65 + width**2*3 - vent
    return rim*4, rim*8.65


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with Path(__file__).with_name("authored_color_parts_results.csv").open(
        newline="", encoding="utf-8"
    ) as file:
        known = {r["case"]: r["source_sha256"] for r in csv.DictReader(file) if r["format"] == "glb"}
    rows = []
    for case in CASES:
        path = args.cases / (case + ".glb")
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != known[case]:
            raise ValueError("fixture inputs differ from the pinned GLB files")
        host, insert = separate_flat_colors(load_model(path))
        prior = (0., 0.)
        for margin in MARGINS:
            static, sweep = measured = lateral_sweep(host, insert, margin)
            analytic = analytic_reference(case, margin)
            if not np.allclose(measured, analytic, atol=1e-4, rtol=0):
                raise ValueError(f"{case}: sweep differs from volume oracle at {margin}: {measured}")
            if any(new+EPS < old for new, old in zip(measured, prior, strict=True)):
                raise ValueError("an increasing margin cannot reduce overlap")
            prior = measured
            rows.append(dict(case=case, source_sha256=digest, side_margin_mm=margin,
                             nominal_side_gap_mm=CASES[case][0],
                             rest_overlap_mm3=round(static, 6), sweep_overlap_mm3=round(sweep, 6),
                             oracle_rest_mm3=round(analytic[0], 6),
                             oracle_sweep_mm3=round(analytic[1], 6),
                             positive_sweep_overlap=sweep > EPS))
    with args.output.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
