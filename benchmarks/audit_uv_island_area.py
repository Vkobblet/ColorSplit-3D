"""Validate the raster area cutoff on the original rectangular island fixture."""

import argparse
from fractions import Fraction
from itertools import product
import json
from math import ceil, floor

import numpy as np

from audit_source_uv_variation import _phase_grid
from colorsplit.clearance_pocket import _frame
from colorsplit.engine import _normalize
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster

PHASES = tuple(product((.125, .375, .625, .875), repeat=2))


def area_cutoff(width_mm, pitch_mm, nozzle_mm):
    """Exact extreme pixel counts for a half-open axis-aligned square."""
    w, p, n = map(lambda value: Fraction(str(value)), (width_mm, pitch_mm, nozzle_mm))
    if min(w, p, n) <= 0:
        raise ValueError("use positive widths, pitches and nozzle sizes")
    lo, hi = floor(w / p)**2, ceil(w / p)**2
    minimum = max(4, ceil((3*n/p)**2))
    status = "below_in_all_phases" if hi < minimum else (
        "above_or_at_in_all_phases" if lo >= minimum else "phase_sensitive")
    return dict(min_pixels=lo, max_pixels=hi, required_pixels=minimum, status=status)


def evidence(path, width_texels, pitch_mm):
    """Compare actual GLB first hits with the fixture's known image rectangles."""
    if type(width_texels) is not int or not 1 <= width_texels <= 15:
        raise ValueError("use 1–15 width texels")
    if pitch_mm not in (.4, .25):
        raise ValueError("use the .4 or .25 mm diagnostic grid")
    model = load_model(path, capture_uv=True)
    mesh = _normalize(model.mesh, 48)
    frame = _frame("+Z")
    w = width_texels*.4
    spans = [(x*.4-24, 18-y*.4) for x, y in ((18, 21), (87, 55))]
    phases = []
    cache = {}
    for phase in PHASES:
        grid = _phase_grid(mesh, frame, pitch_mm, phase)
        ids, _, origin, bary = _raster(mesh, frame, pitch_mm, grid=grid, corner_weights=True)
        yy, xx = np.indices(ids.shape)
        xx, yy = origin[0]+xx*pitch_mm, origin[1]+yy*pitch_mm
        refs = [(xx >= x) & (xx < x+w) & (yy > y-w) & (yy <= y) for x,y in spans]
        eligible = ids >= 0
        actual = np.zeros_like(eligible)
        actual[eligible] = (gather(model, ids[eligible], bary[eligible], cache) == [24,48,220]).all(axis=1)
        expected = refs[0] | refs[1]
        phases.append(dict(phase=list(phase), expected=[int(r.sum()) for r in refs],
                           observed=[int((actual & r).sum()) for r in refs],
                           stray_pixels=int((actual & ~expected).sum()),
                           missing_pixels=int((expected & ~actual).sum())))
    meta = dict(width_mm=round(w, 6), grid_mm=pitch_mm, phases=phases)
    if any(p["stray_pixels"] or p["missing_pixels"] for p in phases):
        return dict(meta, status="fixture_mismatch", area_only=[])
    verdicts = []
    for nozzle in (.2, .4):
        cutoff = area_cutoff(round(w, 6), pitch_mm, nozzle)
        count = cutoff["required_pixels"]
        verdicts.append(dict(nozzle_mm=nozzle, **cutoff, empirical_pair_passes=sum(
            min(phase["observed"]) >= count for phase in phases)))
    return dict(meta, status="fixture_verified", area_only=verdicts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture")
    parser.add_argument("--width-texels", type=int, required=True)
    parser.add_argument("--grid", type=float, default=.25)
    args = parser.parse_args()
    print(json.dumps(evidence(args.fixture, args.width_texels, args.grid)))
