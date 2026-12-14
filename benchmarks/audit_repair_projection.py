"""Measure geometry changes after voxel repair; never split or export a mesh."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

from audit_solid_union import shape_samples
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.visible_color import _raster


def largest_patch(mask, origin, pitch):
    """Report the largest edge-connected group on this registered view."""
    labels, count = ndimage.label(mask)
    if not count:
        return {"components": 0, "largest_pixels": 0, "largest_area_mm2": 0.,
                "bbox_camera_xy_mm": None}
    sizes = np.bincount(labels.ravel())[1:]
    # ndimage labels in raster order; the first label breaks area ties.
    label = int(np.argmax(sizes)) + 1
    yy, xx = np.where(labels == label)
    lo = np.asarray(origin) + (np.array([xx.min(), yy.min()]) - .5) * pitch
    hi = np.asarray(origin) + (np.array([xx.max(), yy.max()]) + .5) * pitch
    pixels = int(sizes[label-1])
    return {"components": count, "largest_pixels": pixels,
            "largest_area_mm2": pixels*pitch**2,
            "bbox_camera_xy_mm": [lo.tolist(), hi.tolist()]}


RASTER_PHASES = ((0., 0.), (.5, 0.), (0., .5), (.5, .5))


def projected_delta(source, candidate, pitch=.4, depth_limit=.5, *, patches=False, phase=(0., 0.), silhouette_band_mm=None):
    """Sample opaque first-hit depths on one registered grid per axis/sign."""
    if phase not in RASTER_PHASES:
        raise ValueError("Unsupported raster phase")
    if silhouette_band_mm is not None and (not np.isfinite(silhouette_band_mm) or silhouette_band_mm <= 0):
        raise ValueError("Expected a finite positive silhouette band width")
    vertices = np.concatenate([source.vertices, candidate.vertices])
    total = dict(source=0, common=0, missing=0, extra=0, near=0)
    chunks, views = [], []
    for direction in DIRECTIONS:
        axes = _frame(direction)
        xy = (vertices @ axes)[:, :2]
        anchor = xy[:len(source.vertices)].min(axis=0)
        lower = np.floor((xy.min(axis=0) - anchor) / pitch - phase).astype(int)
        upper = np.ceil((xy.max(axis=0) - anchor) / pitch - phase).astype(int)
        grid = (anchor + (lower + .5 + phase) * pitch, tuple(np.maximum(1, upper - lower)))
        src_id, src_z, _ = _raster(source, axes, pitch, grid=grid)
        out_id, out_z, _ = _raster(candidate, axes, pitch, grid=grid)
        src, out = src_id >= 0, out_id >= 0
        common = src & out
        signed = out_z[common] - src_z[common]
        delta = np.abs(signed)
        values = dict(source=int(src.sum()), common=int(common.sum()),
                      missing=int((src & ~out).sum()), extra=int((out & ~src).sum()),
                      near=int((delta <= depth_limit + 1e-9).sum()))
        view = dict(direction=direction, **values)
        if patches or silhouette_band_mm is not None:
            cut = depth_limit + 1e-9
            inward, outward = np.zeros_like(common), np.zeros_like(common)
            inward[common] = signed < -cut
            outward[common] = signed > cut
            if patches:
                masks = dict(silhouette_missing=src & ~out, silhouette_added=out & ~src,
                             depth_retreated=inward, depth_advanced=outward)
                view["patches"] = {name: dict(pixels=int(mask.sum()), **largest_patch(mask, grid[0], pitch))
                                   for name, mask in masks.items()}
            if silhouette_band_mm is not None:
                # A false border is needed even on grids fully covered by the source.
                d = ndimage.distance_transform_edt(np.pad(src, 1))[1:-1, 1:-1] * pitch
                fields = dict(source=src, missing=src & ~out, advanced=outward, retreated=inward,
                              matched=common & ~(outward | inward))
                view["source_silhouette_bands"] = {
                    name: {k: int((mask & zone).sum()) for k, mask in fields.items()}
                    for name, zone in (("edge", d <= silhouette_band_mm + 1e-9),
                                       ("interior", d > silhouette_band_mm + 1e-9))
                }
        views.append(view)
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


def report_projection(source, candidate, *, patches=False, phases=False, pitch=.4):
    """Keep canonical counts and report independent per-phase maxima, never pooled."""
    result = projected_delta(source, candidate, pitch=pitch, patches=patches or phases)
    if phases:
        samples = []
        for phase in RASTER_PHASES:
            view = result if phase == RASTER_PHASES[0] else projected_delta(
                source, candidate, pitch=pitch, patches=True, phase=phase)
            maxima = {}
            for name in view["views"][0]["patches"]:
                worst = max(view["views"], key=lambda v: v["patches"][name]["largest_pixels"])
                maxima[name] = dict(direction=worst["direction"],
                                    **worst["patches"][name])
            samples.append(dict(offset_pitch=list(phase),
                                source_depth_match=view["source_depth_match"],
                                silhouette_iou=view["silhouette_iou"],
                                max_patch_by_class=maxima))
        result["raster_phase_samples"] = samples
    if not patches:
        del result["views"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--patches", action="store_true", help="report localized per-view damage")
    parser.add_argument("--phases", action="store_true", help="compare four registered raster offsets")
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
                view = report_projection(source, candidate, patches=args.patches, phases=args.phases)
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
