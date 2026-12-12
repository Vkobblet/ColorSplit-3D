"""Estimate sample-level GLB texture agreement against an existing ColorSplit ZIP."""

import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from colorsplit.io import load_model
from colorsplit.texture_samples import gather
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--size", type=float, default=48)
    parser.add_argument("--samples", type=int, default=2048)
    parser.add_argument("--surface-mm", type=float, default=.05)
    args = parser.parse_args()
    try:
        result = audit(args.source, args.bundle, size_mm=args.size, count=args.samples,
                       surface_mm=args.surface_mm)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
