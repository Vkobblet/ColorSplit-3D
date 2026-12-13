"""Estimate sample-level GLB texture agreement against an existing ColorSplit ZIP."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import trimesh

from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from audit_repair_projection import largest_patch
from audit_source_uv_variation import VIEW_PHASES, _phase_grid
from measure_ledge_collar import read_parts


def compare_samples(uv_rgb, face_rgb, output_rgb, distances, *, surface_mm):
    """Keep ambiguous geometry and changed color distinct; never count a tie as a match."""
    close = distances.min(axis=1) <= surface_mm
    ties = close & (np.abs(distances[:, 0] - distances[:, 1]) <= 1e-6)
    usable = close & ~ties
    actual = output_rgb[np.argmin(distances, axis=1)].astype(float)
    uv_matches = np.linalg.norm(actual - uv_rgb, axis=1) <= 24
    centroid_matches = np.linalg.norm(actual - face_rgb, axis=1) <= 24
    disagreements = np.linalg.norm(uv_rgb.astype(float) - face_rgb, axis=1) > 24
    return {
        "uv_matches": int(np.count_nonzero(usable & uv_matches)),
        "centroid_matches": int(np.count_nonzero(usable & centroid_matches)),
        "wrong_uv_color": int(np.count_nonzero(usable & ~uv_matches)),
        "false_centroid_matches": int(np.count_nonzero(usable & centroid_matches & ~uv_matches)),
        "uv_disagrees_with_centroid": int(np.count_nonzero(disagreements)),
        "ambiguous": int(np.count_nonzero(ties)),
        "off_surface": int(np.count_nonzero(~close)),
    }


def audit(source, bundle, *, size_mm=48, count=2048, surface_mm=.05):
    if not 15 <= size_mm <= 250 or not 128 <= count <= 4096 or not .001 <= surface_mm <= .5:
        raise ValueError("use size 15–250 mm, 128–4096 samples, and surface tolerance 0.001–0.5 mm")
    if Path(source).suffix.lower() not in (".glb", ".gltf"):
        return {"status": "unsupported_source_format", "tested": 0}
    model = load_model(source, capture_uv=True)
    if not model.texture_spans or model.face_rgb is None:
        return {"status": "no_supported_texture_samples", "tested": 0}

    mesh = model.mesh.copy()
    extent = max(mesh.extents)
    if not np.isfinite(extent) or extent <= 0:
        return {"status": "invalid_source_extent", "tested": 0}
    mesh.apply_translation(-np.r_[mesh.bounds.mean(axis=0)[:2], mesh.bounds[0, 2]])
    mesh.apply_scale(size_mm / extent)
    points, faces = trimesh.sample.sample_surface(mesh, count, seed=2831)
    textured = np.zeros(len(mesh.faces), dtype=bool)
    for span in model.texture_spans:
        textured[span.start:span.end] = True
    is_textured = textured[faces]
    points, sampled_faces = points[is_textured], faces[is_textured]
    if not len(points):
        return {"status": "no_texture_in_sample", "tested": 0, "source_samples": count}
    bary = trimesh.triangles.points_to_barycentric(mesh.triangles[sampled_faces], points)
    uv_rgb = gather(model, sampled_faces, bary, {})
    centroid = model.face_rgb[sampled_faces]
    parts = read_parts(bundle)
    colors = np.array([[int(color[i:i + 2], 16) for i in (1, 3, 5)] for _, color in parts])
    # Small chunks cap the number of near-triangle candidates stored per query.
    distances = np.stack([
        np.concatenate([trimesh.proximity.closest_point(part, points[i:i + 128])[1]
                        for i in range(0, len(points), 128)])
        for part, _ in parts
    ], axis=1)
    return dict(status="measured_sample", tested=len(points), source_samples=count,
                surface_mm=surface_mm, seed=2831,
                **compare_samples(uv_rgb, centroid, colors, distances, surface_mm=surface_mm))


def _assembled_model(bundle):
    """Read only the aligned 3MF, using the bounded core importer."""
    limit = 32 * 1024**2
    if Path(bundle).stat().st_size > 128 * 1024**2:
        raise ValueError("Bundle exceeds the audit input limit.")
    with ZipFile(bundle) as archive, TemporaryDirectory() as tmp:
        entries = [item for item in archive.infolist() if item.filename == "assembly.3mf"]
        if len(entries) != 1 or not 0 < entries[0].file_size <= limit:
            raise ValueError("Expected one bounded assembly.3mf in the bundle.")
        path = Path(tmp) / "assembly.3mf"
        with archive.open(entries[0]) as source:
            data = source.read(limit+1)
        if len(data) != entries[0].file_size:
            raise ValueError("Assembled 3MF size does not match the ZIP entry.")
        path.write_bytes(data)
        return load_model(path)


def audit_views(source, bundle, *, size_mm=48, pitch_mm=.4, depth_mm=.05, view_phases=False, view_patches=False):
    """Compare visible opaque colors at depth-aligned hits, without re-registering the output."""
    from colorsplit.engine import _normalize

    if not 15 <= size_mm <= 120 or not .2 <= pitch_mm <= 1 or not .001 <= depth_mm <= .5:
        raise ValueError("use size 15–120 mm, pitch 0.2–1 mm and depth tolerance 0.001–0.5 mm")
    meta = dict(size_mm=size_mm, pitch_mm=pitch_mm, depth_mm=depth_mm, views=[])
    if Path(source).suffix.lower() not in (".glb", ".gltf"):
        return dict(meta, status="unsupported_source_format")
    model = load_model(source, capture_uv=True)
    if not model.texture_spans or model.face_rgb is None:
        return dict(meta, status="no_supported_texture_samples")
    aligned = _normalize(model.mesh, size_mm)
    assembly = _assembled_model(bundle)
    if assembly.face_rgb is None:
        return dict(meta, status="assembly_without_complete_colors")
    if len(assembly.mesh.faces) > 100_000:
        raise ValueError("Assembled view audit is limited to 100,000 triangles.")
    textured = np.zeros(len(aligned.faces), dtype=bool)
    for span in model.texture_spans:
        textured[span.start:span.end] = True
    cache = {}
    canonical = _compare_view_phase(model, aligned, assembly, textured, cache, pitch_mm, depth_mm,
                                    patches=view_patches)
    result = {**meta, **canonical}
    if view_phases:
        result["phases"] = [
            dict(phase=list(phase), **(canonical if phase == VIEW_PHASES[0] else
                 _compare_view_phase(model, aligned, assembly, textured, cache,
                                     pitch_mm, depth_mm, phase, patches=view_patches)))
            for phase in VIEW_PHASES
        ]
    return result


def _compare_view_phase(model, aligned, assembly, textured, cache, pitch_mm, depth_mm,
                        phase=VIEW_PHASES[0], *, patches=False):
    from colorsplit.clearance_pocket import DIRECTIONS, _frame
    from colorsplit.visible_color import _raster

    views = []
    for direction in DIRECTIONS:
        frame = _frame(direction)
        grid = None if phase == VIEW_PHASES[0] else _phase_grid(aligned, frame, pitch_mm, phase)
        ids, source_depth, origin, bary = _raster(aligned, frame, pitch_mm, grid=grid, corner_weights=True)
        other, output_depth, _ = _raster(assembly.mesh, frame, pitch_mm, grid=(origin, ids.shape[::-1]))
        mask = ids >= 0
        mask[mask] = textured[ids[mask]]
        common = mask & (other >= 0)
        near = np.zeros_like(common)
        near[common] = np.abs(source_depth[common] - output_depth[common]) <= depth_mm+1e-9
        row = dict(direction=direction, source_hits=int((ids >= 0).sum()), uv_hits=int(mask.sum()),
                   missing_output=int((mask & ~common).sum()),
                   outside_depth=int((common & ~near).sum()), compared=int(near.sum()))
        if patches:
            row["color_patches"] = None
        if row["compared"]:
            face = ids[near]
            uv_rgb = gather(model, face, bary[near], cache).astype(float)
            rgb = assembly.face_rgb[other[near]].astype(float)
            uv_match = np.linalg.norm(rgb-uv_rgb, axis=1) <= 24
            centroid_match = np.linalg.norm(rgb-model.face_rgb[face], axis=1) <= 24
            missed = centroid_match & ~uv_match
            row.update(uv_matches=int(uv_match.sum()), wrong_uv_color=int((~uv_match).sum()),
                       centroid_matches=int(centroid_match.sum()),
                       false_centroid_matches=int(missed.sum()))
            if patches:
                bad = np.zeros_like(near)
                bad[near] = ~uv_match
                false = np.zeros_like(near)
                false[near] = missed
                row["color_patches"] = dict(
                    wrong_uv=largest_patch(bad, origin, pitch_mm),
                    false_centroid=largest_patch(false, origin, pitch_mm),
                )
        views.append(row)
    if any(v["compared"] for v in views):
        status = "measured_views"
    else:
        status = "no_comparable_depth_hits" if any(v["uv_hits"] for v in views) else "no_supported_first_hits"
    return dict(status=status, views=views)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--size", type=float, default=48)
    parser.add_argument("--samples", type=int, default=2048)
    parser.add_argument("--surface-mm", type=float, default=.05)
    parser.add_argument("--view-pitch", type=float, help="compare six registered opaque views at this pitch")
    parser.add_argument("--view-phases", action="store_true", help="repeat views at four grid origins")
    parser.add_argument("--view-patches", action="store_true", help="locate the largest connected color error per view")
    args = parser.parse_args()
    if (args.view_phases or args.view_patches) and args.view_pitch is None:
        parser.error("--view-phases and --view-patches require --view-pitch")
    try:
        if args.view_pitch is None:
            result = audit(args.source, args.bundle, size_mm=args.size, count=args.samples,
                           surface_mm=args.surface_mm)
        else:
            result = audit_views(args.source, args.bundle, size_mm=args.size,
                                 pitch_mm=args.view_pitch, depth_mm=args.surface_mm,
                                 view_phases=args.view_phases, view_patches=args.view_patches)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
