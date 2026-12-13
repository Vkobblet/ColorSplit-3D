"""Measure intra-face RGB variation on imported source meshes, without requiring an export."""
import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np

from colorsplit.io import load_model
from colorsplit.texture_samples import gather


def counts(a, b):
    delta = a.astype(np.int32) - b.astype(np.int32)
    square = np.einsum("ni,ni->n", delta, delta)
    return int(np.count_nonzero(square)), int(np.count_nonzero(square > 24**2))


def measure(model, *, count=8192, seeds=(2831, 907)):
    if not 128 <= count <= 16384 or not 1 <= len(seeds) <= 4:
        raise ValueError("use 128–16384 samples and one to four seeds")
    areas = np.asarray(model.mesh.area_faces, dtype=float)
    total = areas.sum()
    result = dict(faces=len(areas), supported_faces=0, supported_area_fraction=None, trials=[])
    if not np.isfinite(areas).all() or total <= 0 or not np.isfinite(total):
        return dict(result, status="invalid_source_area")
    eligible = np.zeros(len(areas), dtype=bool)
    for span in model.texture_spans:
        eligible[span.start:span.end] = True
    result.update(supported_faces=int(eligible.sum()), supported_area_fraction=float(areas[eligible].sum()/total))
    if model.face_rgb is None or result["supported_area_fraction"] == 0:
        return dict(result, status="no_supported_texture_samples")
    pixels = {}
    for seed in seeds:
        rng = np.random.default_rng(seed)
        face = rng.choice(len(areas), size=count, p=areas/total)
        uv = rng.random((count, 2))
        keep = eligible[face]
        ids, uv = face[keep], uv[keep]
        uv[uv.sum(axis=1) > 1] = 1 - uv[uv.sum(axis=1) > 1]
        weights = np.c_[1-uv.sum(axis=1), uv]
        row = dict(seed=seed, all_samples=count, uv_samples=len(ids))
        if len(ids):
            interpolated = gather(model, ids, weights, pixels)
            same_sampler_centroid = gather(model, ids, np.full_like(weights, 1/3), pixels)
            face_rgb = model.face_rgb[ids]
            for label, a, b in (
                ("within_face", interpolated, same_sampler_centroid),
                ("against_imported_centroid", interpolated, face_rgb),
                ("centroid_sampler_mismatch", same_sampler_centroid, face_rgb),
            ):
                exact, above = counts(a, b)
                row[label] = dict(different_rgb=exact, over_rgb_distance_24=above)
        result["trials"].append(row)
    status = "measured" if any(r["uv_samples"] for r in result["trials"]) else "no_uv_hits"
    return dict(result, status=status)


VIEW_PHASES = ((0., 0.), (.5, 0.), (0., .5), (.5, .5))


def _phase_grid(mesh, frame, pitch, phase):
    xy = (mesh.vertices @ frame)[:, :2]
    shift = np.asarray(phase, dtype=float)
    lower = np.floor(-shift).astype(int)
    upper = np.ceil(np.ptp(xy, axis=0)/pitch - shift).astype(int)
    return (xy.min(axis=0) + (lower + .5 + shift)*pitch,
            tuple(np.maximum(1, upper-lower)))


def measure_views(model, *, size_mm=65., pitch_mm=.4, phase=(0., 0.)):
    """Six opaque orthographic first-hit grids; never count a fallback RGB as UV."""
    from colorsplit.clearance_pocket import DIRECTIONS, _frame
    from colorsplit.visible_color import _raster

    if not 15 <= size_mm <= 120 or not .2 <= pitch_mm <= 1.:
        raise ValueError("use size 15–120 mm and pitch 0.2–1 mm")
    if phase not in VIEW_PHASES:
        raise ValueError("use a supported raster grid phase")
    meta = dict(size_mm=size_mm, pitch_mm=pitch_mm, views=[])
    if not model.texture_spans or model.face_rgb is None:
        return dict(meta, status="no_supported_texture_samples")
    vertices = model.mesh.vertices
    if not len(vertices) or not np.isfinite(vertices).all():
        return dict(meta, status="invalid_source_extent")
    extent = float(np.ptp(vertices, axis=0).max())
    if not np.isfinite(extent) or extent <= 0:
        return dict(meta, status="invalid_source_extent")
    mesh = model.mesh.copy(include_visual=False)
    mesh.apply_translation(-mesh.bounds[0])
    mesh.apply_scale(size_mm/extent)
    covered = np.zeros(len(mesh.faces), dtype=bool)
    for span in model.texture_spans:
        covered[span.start:span.end] = True
    pixels = {}
    for direction in DIRECTIONS:
        try:
            frame = _frame(direction)
            grid = None if phase == VIEW_PHASES[0] else _phase_grid(mesh, frame, pitch_mm, phase)
            ids, _, _, weights = _raster(mesh, frame, pitch_mm, grid=grid, corner_weights=True)
        except ValueError as exc:
            return dict(meta, status="projection_refused", reason=str(exc))
        first = ids >= 0
        face_ids = ids[first]
        mask = covered[face_ids]
        face_ids, barycentric = face_ids[mask], weights[first][mask]
        row = dict(direction=direction, first_hits=int(first.sum()), uv_hits=len(face_ids))
        if len(face_ids):
            uv_rgb = gather(model, face_ids, barycentric, pixels)
            centroid = gather(model, face_ids, np.full(barycentric.shape, 1/3, dtype=float), pixels)
            exact, above = counts(uv_rgb, centroid)
            row.update(different_rgb=exact, over_rgb_distance_24=above)
        meta["views"].append(row)
    status = "measured" if any(v["uv_hits"] for v in meta["views"]) else "no_supported_first_hits"
    return dict(meta, status=status)


def evidence(path, expected=None, *, count=8192, seeds=(2831, 907), view_pitch=None, view_phases=False):
    with path.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    if expected is not None and digest != expected:
        raise ValueError(f"{path.name}: expected input SHA-256 does not match")
    prefix = dict(file=path.name, sha256=digest)
    if path.suffix.lower() not in {".glb", ".gltf"}:
        return dict(prefix, status="unsupported_format", trials=[])
    try:
        model = load_model(path, capture_uv=True)
    except ValueError as exc:
        return dict(prefix, status="import_refused", reason=str(exc), trials=[])
    result = dict(prefix, **measure(model, count=count, seeds=seeds))
    if view_pitch is not None:
        result["first_hit"] = measure_views(model, pitch_mm=view_pitch)
        if view_phases:
            result["first_hit_phases"] = [
                dict(phase=list(phase), **(result["first_hit"] if phase == VIEW_PHASES[0] else
                                          measure_views(model, pitch_mm=view_pitch, phase=phase)))
                for phase in VIEW_PHASES
            ]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--samples", type=int, default=8192)
    parser.add_argument("--view-pitch", type=float, help="also measure six opaque views at this pitch in mm")
    parser.add_argument("--view-phases", action="store_true", help="repeat views at four grid origins")
    args = parser.parse_args()
    if args.view_phases and args.view_pitch is None:
        parser.error("--view-phases requires --view-pitch")
    pinned = None
    if args.manifest is not None:
        with args.manifest.open(encoding="utf-8", newline="") as f:
            pinned = {row["filename"]: row["sha256"] for row in csv.DictReader(f)}
    if pinned is not None:
        missing = [path.name for path in args.inputs if not pinned.get(path.name)]
        if missing:
            parser.error("inputs missing from SHA-256 manifest: " + ", ".join(missing))
    output = [evidence(path, None if pinned is None else pinned[path.name],
                       count=args.samples, view_pitch=args.view_pitch, view_phases=args.view_phases)
              for path in args.inputs]
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
