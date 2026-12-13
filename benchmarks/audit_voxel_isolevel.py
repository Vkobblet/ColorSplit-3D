"""Test subvoxel surface placement against the existing repair midpoint."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage
from skimage.measure import marching_cubes
import trimesh as tr

from audit_repair_projection import report_projection
from audit_solid_union import shape_samples
from colorsplit import engine
from colorsplit.body_audit import _clean
from colorsplit.io import load_model


def surface(mask, pitch, origin, occupancy):
    """Raise occupancy to retreat along interpolated exterior grid edges."""
    if not 0 < occupancy < 1:
        raise ValueError("Isovalue must be inside the open interval (0, 1).")
    # Use the same inverted field and extra empty margin as Trimesh's
    # midpoint extractor, not its threshold argument (which bins the field).
    field = np.pad(~mask, 1, constant_values=True)
    verts, faces, _, _ = marching_cubes(field, level=1-occupancy, spacing=(pitch,)*3)
    out = tr.Trimesh(vertices=verts + np.asarray(origin) - pitch, faces=faces)
    out.fix_normals(multibody=True)
    return out


def evaluate(source, pitch=.60, levels=(.50, .65, .80, .90), *, raw_probes=0, compare_walls=False, compare_removed=False, patches=False, phases=False):
    work = _clean(source)
    work.fix_normals(multibody=True)
    if engine._one(work):
        return {"status": "single_solid_control"}
    if int(np.prod(np.ceil(work.extents/pitch)+7)) > 1_600_000:
        return {"status": "repair_grid_limit"}
    grid = work.voxelized(pitch=pitch)
    mask = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(grid.matrix, 2), iterations=1))
    if int(mask.sum()) < 2:
        return {"status": "repair_empty"}
    origin = grid.transform[:3, 3]-2*pitch
    rows = []
    baseline_solid = None
    for level in levels:
        candidate = surface(mask, pitch, origin, level)
        try:
            candidate = engine._bool("union", candidate, candidate) if engine._one(candidate) else None
        except (ValueError, RuntimeError):
            candidate = None
        if not engine._one(candidate):
            rows.append(dict(occupancy=level, status="not_single_solid"))
            continue
        row = report_projection(source, candidate, patches=patches, phases=phases)
        metrics = dict(occupancy=level, status="valid_single_solid", faces=len(candidate.faces),
                       volume_mm3=float(candidate.volume), projection=row)
        if raw_probes:
            raw = shape_samples(source, candidate, raw_probes)
            metrics["raw_surface_p95_mm"] = max(x["p95_mm"] for x in raw.values())
            metrics["raw_surface_sample_max_mm"] = max(x["max_mm"] for x in raw.values())
        if level == .50:
            baseline_solid = candidate
        if (compare_walls or compare_removed) and level != .50 and baseline_solid is not None:
            from audit_wall_regression import compare
            checks = {}
            for width in (.2, .4):
                try:
                    guard = compare(baseline_solid, candidate, width, removed=compare_removed)
                except (ValueError, RuntimeError) as error:
                    guard = dict(status="not_checked_geometry", detail=str(error))
                if "flagged_sections" in guard:
                    guard["flagged_sections"] = len(guard["flagged_sections"])
                checks[str(width)] = guard
            metrics["wall_regression_vs_midpoint"] = checks
        rows.append(metrics)
    return {"status": "compared", "variants": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--raw-probes", type=int, default=0,
                        help="also measure raw bidirectional surface distance with N samples per direction")
    parser.add_argument("--compare-walls", action="store_true",
                        help="report thin XY patches newly present relative to the midpoint")
    parser.add_argument("--compare-removed", action="store_true",
                        help="include removed footprint vs midpoint in the XY wall comparison")
    parser.add_argument("--patches", action="store_true", help="report localized per-view damage")
    parser.add_argument("--phases", action="store_true", help="compare four registered raster offsets")
    args = parser.parse_args()
    if args.raw_probes and not 256 <= args.raw_probes <= 4000:
        parser.error("--raw-probes must be 0 (off) or an integer in [256, 4000]")
    rows = []
    for path in args.inputs:
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        source = engine._normalize(load_model(path).mesh, 65.)
        rows.append(dict(input=path.name, sha256=digest, **evaluate(source, raw_probes=args.raw_probes, compare_walls=args.compare_walls, compare_removed=args.compare_removed, patches=args.patches, phases=args.phases)))
    print(json.dumps(dict(target_mm=65., repair_pitch_mm=.60, projection_pitch_mm=.4,
                          depth_limit_mm=.5, raw_probes_per_direction=args.raw_probes, scope="opaque geometry diagnostic only",
                          print_files_exported=False, sliced=False, physically_printed=False,
                          results=rows), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
