"""Estimate local two-color fidelity at material edges in exported assemblies."""

import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from colorsplit.io import load_model
from measure_ledge_collar import read_parts


def edge_probes(mesh, face_rgb, *, steps=128, width_mm=.5):
    """Sample by edge length, with paired interior probes at each position."""
    if not 1 <= steps <= 2048 or not .001 <= width_mm <= 5:
        raise ValueError("use 1–2048 edge positions and a sample band of 0.001–5 mm")
    # Weld exact duplicates only. No post-weld face filtering or reordering.
    xyz, remap = np.unique(mesh.vertices, axis=0, return_inverse=True)
    indexed = trimesh.Trimesh(xyz, remap[mesh.faces], process=False)
    pairs = indexed.face_adjacency
    if len(pairs) == 0:
        return None
    changed = np.any(face_rgb[pairs[:, 0]] != face_rgb[pairs[:, 1]], axis=1)
    pairs = pairs[changed]
    edge_ids = indexed.face_adjacency_edges[changed]
    endpoints = xyz[edge_ids]
    vector = endpoints[:, 1] - endpoints[:, 0]
    lengths = np.linalg.norm(vector, axis=1)
    pair_faces = indexed.faces[pairs]
    other_mask = np.all(pair_faces[..., None] != edge_ids[:, None, None, :], axis=3)
    valid = (lengths > 1e-8) & np.all(other_mask.sum(axis=2) == 1, axis=1)
    pairs, endpoints, vector, lengths = (a[valid] for a in (pairs, endpoints, vector, lengths))
    third = xyz[pair_faces[valid][other_mask[valid]].reshape(-1, 2)]
    if not len(lengths):
        return None
    unit = vector / lengths[:, None]
    delta = third - endpoints[:, :1]
    altitude = np.linalg.norm(np.cross(delta, unit[:, None]), axis=2)
    valid = (altitude > 1e-8).all(axis=1)
    pairs, endpoints, vector, lengths, third, altitude = (
        a[valid] for a in (pairs, endpoints, vector, lengths, third, altitude)
    )
    if not len(lengths):
        return None
    cumulative = np.cumsum(lengths)
    samples = (np.arange(steps) + .5) * cumulative[-1] / steps
    edge = np.searchsorted(cumulative, samples)
    start = np.r_[0, cumulative[:-1]][edge]
    point = endpoints[edge, 0, :] + vector[edge] * ((samples - start) / lengths[edge])[:, None]
    frac = np.minimum(.2, width_mm / altitude[edge])
    probes = (1 - frac[..., None]) * point[:, None] + frac[..., None] * third[edge]
    return probes.reshape(-1, 3), face_rgb[pairs[edge]].reshape(-1, 3), {
        "edges": len(lengths), "eligible_edge_mm": float(cumulative[-1]),
        "band_mm_requested": width_mm,
        "band_mm_min": float(np.min(frac * altitude[edge])),
    }


def seam_summary(expected, distances, palette, *, warn_below=.9):
    """Report each source color separately; uncertainty never counts as a match."""
    if not 0 < warn_below <= 1:
        raise ValueError("warning threshold must be in (0, 1]")
    closest = distances.min(axis=1)
    off_surface = closest > .05
    ties = (np.abs(distances[:, 0] - distances[:, 1]) <= 1e-6) & ~off_surface
    actual = palette[np.argmin(distances, axis=1)]
    correct = (np.linalg.norm(actual - expected, axis=1) <= 24) & ~ties & ~off_surface
    wrong = ~correct & ~ties & ~off_surface

    def tally(mask):
        tested = int(np.count_nonzero(mask))
        matches = int(np.count_nonzero(correct & mask))
        return {"tested": tested, "matches": matches, "agreement": matches / tested,
                "wrong_color": int(np.count_nonzero(wrong & mask)),
                "ambiguous": int(np.count_nonzero(ties & mask)),
                "off_surface": int(np.count_nonzero(off_surface & mask))}

    by_color = {
        "#{:02X}{:02X}{:02X}".format(*rgb): tally(np.all(expected == rgb, axis=1))
        for rgb in np.unique(expected, axis=0)
    }
    warning_colors = [rgb for rgb, result in by_color.items() if result["agreement"] < warn_below]
    return dict(tally(np.ones(len(expected), dtype=bool)), by_color=by_color,
                advisory="check_seam" if warning_colors else "no_warning",
                warning_colors=warning_colors, warn_below=warn_below)


def evaluate(source, bundle, *, target_mm=48, steps=128, width_mm=.5, warn_below=.9):
    if not 15 <= target_mm <= 250:
        raise ValueError("target size must be 15–250 mm")
    if not 0 < warn_below <= 1:
        raise ValueError("warning threshold must be in (0, 1]")
    model = load_model(source)
    # The default importer samples UV centroids without retaining texture spans.
    # Do not mistake two sampled RGBs for two uniform face colors in that case.
    if model.texture_spans or any(w.startswith((
        "Texture color uses the UV centroid", "Diffuse textures are sampled",
        "Material image has no supported texture coordinates",
        "PLY external texture maps", "Missing glTF image:", "Missing material texture:",
    )) for w in model.warnings):
        return {"status": "unsupported_uv_textures", "tested": 0, "advisory": "unmeasured"}
    if (model.face_rgb is None or np.any(model.face_rgb < 0)
            or len(np.unique(model.face_rgb, axis=0)) != 2):
        return {"status": "unsupported_palette", "tested": 0, "advisory": "unmeasured"}
    mesh = model.mesh.copy()
    mesh.apply_translation(-np.r_[mesh.bounds.mean(axis=0)[:2], mesh.bounds[0, 2]])
    extent = max(mesh.extents)
    if not np.isfinite(extent) or extent <= 0:
        return {"status": "invalid_extent", "tested": 0, "advisory": "unmeasured"}
    mesh.apply_scale(target_mm / extent)
    sampled = edge_probes(mesh, model.face_rgb, steps=steps, width_mm=width_mm)
    if sampled is None:
        return {"status": "no_indexed_material_edges", "tested": 0, "advisory": "unmeasured"}
    points, expected, report = sampled
    parts = read_parts(bundle)
    colors = np.array([[int(color[i:i+2], 16) for i in (1, 3, 5)] for _, color in parts])
    distances = np.stack([
        trimesh.proximity.closest_point(part, points)[1] for part, _ in parts
    ], axis=1)
    return dict(report, status="measured", **seam_summary(
        expected, distances, colors, warn_below=warn_below,
    ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--size", type=float, default=48)
    parser.add_argument("--steps", type=int, default=128)
    parser.add_argument("--band", type=float, default=.5)
    parser.add_argument("--warn-below", type=float, default=.9,
                        help="Advisory threshold per source color (default: 0.9)")
    args = parser.parse_args()
    if not 15 <= args.size <= 250:
        parser.error("--size must be 15–250 mm")
    if not 0 < args.warn_below <= 1:
        parser.error("--warn-below must be in (0, 1]")
    print(json.dumps(evaluate(args.source, args.bundle, target_mm=args.size,
                              steps=args.steps, width_mm=args.band, warn_below=args.warn_below)))


if __name__ == "__main__":
    main()
