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

from audit_repair_projection import projected_delta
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


def evaluate(source, pitch=.60, levels=(.50, .65, .80, .90)):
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
    for level in levels:
        candidate = surface(mask, pitch, origin, level)
        try:
            candidate = engine._bool("union", candidate, candidate) if engine._one(candidate) else None
        except (ValueError, RuntimeError):
            candidate = None
        if not engine._one(candidate):
            rows.append(dict(occupancy=level, status="not_single_solid"))
            continue
        row = projected_delta(source, candidate)
        del row["views"]
        rows.append(dict(occupancy=level, status="valid_single_solid", faces=len(candidate.faces),
                         volume_mm3=float(candidate.volume), projection=row))
    return {"status": "compared", "variants": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    args = parser.parse_args()
    rows = []
    for path in args.inputs:
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        source = engine._normalize(load_model(path).mesh, 65.)
        rows.append(dict(input=path.name, sha256=digest, **evaluate(source)))
    print(json.dumps(dict(target_mm=65., repair_pitch_mm=.60, projection_pitch_mm=.4,
                          depth_limit_mm=.5, scope="opaque geometry diagnostic only",
                          print_files_exported=False, sliced=False, physically_printed=False,
                          results=rows), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
