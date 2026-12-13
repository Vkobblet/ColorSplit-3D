"""Measure geometry changes after voxel repair; never split or export a mesh."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from audit_solid_union import shape_samples
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.visible_color import _raster


def projected_delta(source, candidate, pitch=.4, depth_limit=.5):
    """Sample opaque first-hit depths on one registered grid per axis/sign."""
    vertices = np.concatenate([source.vertices, candidate.vertices])
    total = dict(source=0, common=0, missing=0, extra=0, near=0)
    chunks, views = [], []
    for direction in DIRECTIONS:
        axes = _frame(direction)
        xy = (vertices @ axes)[:, :2]
        anchor = xy[:len(source.vertices)].min(axis=0)
        lower = np.floor((xy.min(axis=0) - anchor) / pitch).astype(int)
        upper = np.ceil((xy.max(axis=0) - anchor) / pitch).astype(int)
        grid = (anchor + (lower + .5) * pitch, tuple(np.maximum(1, upper - lower)))
        src_id, src_z, _ = _raster(source, axes, pitch, grid=grid)
        out_id, out_z, _ = _raster(candidate, axes, pitch, grid=grid)
        src, out = src_id >= 0, out_id >= 0
        common = src & out
        delta = np.abs(src_z[common] - out_z[common])
        values = dict(source=int(src.sum()), common=int(common.sum()),
                      missing=int((src & ~out).sum()), extra=int((out & ~src).sum()),
                      near=int((delta <= depth_limit + 1e-9).sum()))
        views.append(dict(direction=direction, **values))
        for key in total:
            total[key] += values[key]
        chunks.append(delta)
    all_depths = np.concatenate(chunks)
    return dict(**total,
                common_depth_p95_mm=float(np.quantile(all_depths, .95)) if len(all_depths) else None,
                source_depth_match=total["near"]/total["source"] if total["source"] else None,
                silhouette_iou=total["common"]/(total["source"]+total["extra"])
                if total["source"]+total["extra"] else None,
                views=views)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    args = parser.parse_args()
    repair_pitches = (.60, .85, 1.20)
    rows = []
    for path in args.inputs:
        source = engine._normalize(load_model(path).mesh, 65.)
        sha = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(chunk)
        for pitch in repair_pitches:
            candidate, method = engine._prepared(source, engine.Config(repair=True, repair_pitch_mm=pitch))
            row = dict(input=path.name, sha256=sha.hexdigest(), repair_pitch_mm=pitch,
                       normalization=method)
            if candidate is not None:
                raw = shape_samples(source, candidate, 2000)
                view = projected_delta(source, candidate)
                del view["views"]
                row.update(raw_bidirectional_p95_mm=max(x["p95_mm"] for x in raw.values()),
                           projection=view)
            rows.append(row)
    report = dict(target_mm=65., projection_pitch_mm=.4, depth_limit_mm=.5,
                  source_surface_samples_per_direction=2000,
                  scope="opaque six-view position only; not texture, color, or print quality",
                  print_files_exported=False, sliced=False, physically_printed=False, results=rows)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
