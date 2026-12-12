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


def evaluate(source, bundle, *, target_mm=48, steps=128, width_mm=.5):
    model = load_model(source)
    if model.face_rgb is None or len(np.unique(model.face_rgb, axis=0)) != 2:
        return {"status": "unsupported_palette", "tested": 0}
    mesh = model.mesh.copy()
    mesh.apply_translation(-np.r_[mesh.bounds.mean(axis=0)[:2], mesh.bounds[0, 2]])
    mesh.apply_scale(target_mm / max(mesh.extents))
    sampled = edge_probes(mesh, model.face_rgb, steps=steps, width_mm=width_mm)
    if sampled is None:
        return {"status": "no_indexed_material_edges", "tested": 0}
    points, expected, report = sampled
    parts = read_parts(bundle)
    colors = np.array([[int(color[i:i+2], 16) for i in (1, 3, 5)] for _, color in parts])
    distances = np.stack([
        trimesh.proximity.closest_point(part, points)[1] for part, _ in parts
    ], axis=1)
    ties = np.abs(distances[:, 0] - distances[:, 1]) <= 1e-6
    missing = (distances.min(axis=1) > .05) & ~ties
    actual = colors[np.argmin(distances, axis=1)]
    correct = np.linalg.norm(actual - expected, axis=1) <= 24
    return dict(report, status="measured", tested=len(points),
                matches=int(np.count_nonzero(correct & ~ties & ~missing)),
                ambiguous=int(np.count_nonzero(ties)), off_surface=int(np.count_nonzero(missing)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--size", type=float, default=48)
    parser.add_argument("--steps", type=int, default=128)
    parser.add_argument("--band", type=float, default=.5)
    args = parser.parse_args()
    if not 20 <= args.size <= 250:
        parser.error("--size must be 20–250 mm")
    print(json.dumps(evaluate(args.source, args.bundle, target_mm=args.size,
                              steps=args.steps, width_mm=args.band)))


if __name__ == "__main__":
    main()
