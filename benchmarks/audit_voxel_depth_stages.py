"""Trace outward first-hit drift at each stage of the unchanged voxel repair."""

import argparse
import csv
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from audit_repair_projection import projected_delta
from audit_uv_repair_pilot import ASSETS
from colorsplit import engine
from colorsplit.io import load_model
from run import find_input, HERE

BAND_MM = 2.
FIELDS = ("source", "matched", "advanced", "retreated", "missing")


def capture(source, pitch):
    """Observe occupancy arrays and registered origin from this exact repair engine."""
    masks = {}
    close = engine.ndimage.binary_closing
    fill = engine.ndimage.binary_fill_holes
    march = engine.tr.voxel.ops.matrix_to_marching_cubes
    original_voxelized = engine.tr.Trimesh.voxelized
    origins = []

    def voxelize(mesh, *args, **kwargs):
        grid = original_voxelized(mesh, *args, **kwargs)
        origins.append(grid.transform[:3, 3].copy() - 2 * pitch)
        return grid

    def close_observed(mask, *args, **kwargs):
        masks["voxel_shell"] = mask.copy()
        return close(mask, *args, **kwargs)

    def fill_observed(mask, *args, **kwargs):
        masks["closed_shell"] = mask.copy()
        result = fill(mask, *args, **kwargs)
        masks["filled"] = result.copy()
        return result

    with (patch.object(engine.tr.Trimesh, "voxelized", voxelize),
          patch.object(engine.ndimage, "binary_closing", close_observed),
          patch.object(engine.ndimage, "binary_fill_holes", fill_observed)):
        final, method = engine._prepared(source, engine.Config(repair=True, repair_pitch_mm=pitch))
    if method != "voxel_close_fill":
        return {"method": method, "stages": {}}
    if set(masks) != {"voxel_shell", "closed_shell", "filled"} or len(origins) != 1:
        raise RuntimeError("The observed engine repair no longer matches this audit")

    stages = {}
    for name, mask in masks.items():
        surface = march(mask, pitch=pitch).apply_translation(origins[0])
        stages[name] = dict(occupied=int(mask.sum()), projection=projection(source, surface))
    stages["validated"] = dict(occupied=None, projection=projection(source, final))
    return dict(method=method, stages=stages)


def projection(source, candidate):
    return projected_delta(source, candidate, pitch=.4, depth_limit=.5, silhouette_band_mm=BAND_MM)


def write_summary(results, path):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("asset", "voxel_mm", "sha256", "method", "stage", "occupied_voxels",
                         "band", *FIELDS, "depth_match_fraction", "advanced_fraction"))
        for r in results:
            prefix = [r[k] for k in ("asset", "pitch", "sha256", "method")]
            if not r["stages"]:
                writer.writerow(prefix + [""] * 10)
            for name, stage in r["stages"].items():
                views = stage["projection"]["views"]
                for band in ("edge", "interior"):
                    counts = [sum(v["source_silhouette_bands"][band][f] for v in views) for f in FIELDS]
                    source, matched, advanced = counts[:3]
                    writer.writerow(prefix + [name, stage["occupied"], band, *counts,
                                    f"{matched / source:.6f}" if source else "",
                                    f"{advanced / source:.6f}" if source else ""])


def phase_control():
    """Rigid translation of analytic nested shells probes voxel-grid phase only."""
    a = engine.tr.creation.box(extents=[8, 8, 8])
    b = engine.tr.creation.box(extents=[3, 3, 3]).apply_translation([2, 0, 0])
    source = engine.tr.util.concatenate([a, b])
    rows = []
    for pitch, shift in product((.6, .85), (0., .25, .45)):
        measured = capture(source.copy().apply_translation([shift] * 3), pitch)
        stages = measured["stages"]
        p = stages["validated"]["projection"]
        rows.append(dict(voxel_pitch=pitch, shift_xyz=shift, method=measured["method"],
                         before=stages["voxel_shell"]["projection"]["source_depth_match"],
                         after=p["source_depth_match"], silhouette_iou=p["silhouette_iou"],
                         depth_p95_mm=p["common_depth_p95_mm"]))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    with (HERE / "inputs.csv").open(newline="", encoding="utf-8") as file:
        entries = {x["filename"]: x for x in csv.DictReader(file)}
    results = []
    for asset, pitch in product(ASSETS, (.6, .85)):
        entry = entries[f"objects-holdout__{asset}.glb"]
        src = find_input(entry, args.output, [args.input_root], False)
        result = dict(asset=asset, pitch=pitch, sha256=entry["sha256"],
                      **capture(engine._normalize(load_model(src).mesh, 65), pitch))
        results.append(result)
        print(asset, pitch, result["method"], flush=True)
        (args.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_summary(results, args.output / "summary.csv")
    (args.output / "phase-control.json").write_text(json.dumps(phase_control(), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
