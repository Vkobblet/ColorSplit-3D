"""Reproduce a bounded isolated-host repair experiment without exporting parts."""

import argparse
import json
from pathlib import Path

import numpy as np
import trimesh as tr

from colorsplit.engine import (
    OVERLAP_TOL_MM3, Config, _bool, _cap_inside_concave_host, _closest,
    _intersect, _normalize, _one, _planar_cap_triangles, _prepared, _sample,
)
from colorsplit.io import load_model


def _cap(part):
    incidence = np.bincount(part.edges_unique_inverse)
    boundary = part.edges[incidence[part.edges_unique_inverse] == 1]
    if not 3 <= len(boundary) <= 64 or np.any(incidence > 2):
        return None
    successors = dict(boundary)
    if len(successors) != len(boundary) or set(successors) != set(successors.values()):
        return None
    loop = [min(successors)]
    for _ in range(len(successors) - 1):
        loop.append(successors[loop[-1]])
    if len(set(loop)) != len(successors):
        return None
    indices = np.array(loop[::-1])
    faces = _planar_cap_triangles(part.vertices[indices])
    return None if faces is None else indices[faces]


def audit(mesh, anchors, *, size=65., pitch=.85, sample_count=2000, witnesses=()):
    if not 1 <= len(anchors) <= 4 or any(i < 0 or i >= len(mesh.faces) for i in anchors):
        raise ValueError("Choose one to four valid zero-based source face indices.")
    if not 15 <= size <= 250 or not .4 <= pitch <= 2 or not 1 <= sample_count <= 2000:
        raise ValueError("Size, pitch or sample count is outside the diagnostic bounds.")
    witness_indices = np.asarray(witnesses, dtype=int)
    if np.any((witness_indices < 0) | (witness_indices >= sample_count)):
        raise ValueError("Witness indices must refer to the reverse samples.")
    source = _normalize(mesh, size)
    welded = source.copy()
    welded.merge_vertices(merge_tex=True, merge_norm=True)
    groups = tr.graph.connected_components(welded.face_adjacency, nodes=np.arange(len(welded.faces)))
    selected = [group for group in groups if np.isin(anchors, group).any()]
    keep = np.setdiff1d(np.arange(len(welded.faces)), np.concatenate(selected))
    report = {"status": "diagnostic_only", "print_files_exported": False,
              "size_mm": size, "pitch_mm": pitch, "reason": None}

    def refuse(reason):
        report["reason"] = reason
        return report

    if len(keep) < 4:
        return refuse("host_unavailable")
    config = Config(repair=True, repair_pitch_mm=pitch)
    host, method = _prepared(welded.submesh([keep], append=True, repair=False), config)
    report["host_method"] = method
    if host is None:
        return refuse("host_unavailable")
    attachments = []
    for group in selected:
        part = welded.submesh([group], append=True, repair=False)
        cap = _cap(part)
        if cap is None:
            return refuse("invalid_attachment_rim")
        if not all(_cap_inside_concave_host(t, host) for t in part.vertices[cap]):
            return refuse("cap_not_buried")
        part.faces = np.vstack((part.faces, cap))
        part.fix_normals()
        if not _one(part):
            return refuse("invalid_attachment_volume")
        try:
            overlap = _intersect(host, part)
        except (ValueError, RuntimeError):
            return refuse("attachment_intersection_failed")
        if overlap <= OVERLAP_TOL_MM3:
            return refuse("attachment_does_not_overlap")
        if overlap >= part.volume - OVERLAP_TOL_MM3:
            return refuse("attachment_has_no_exterior")
        attachments.append(part)
    try:
        hybrid = _bool("union", host, *attachments)
    except (ValueError, RuntimeError):
        return refuse("hybrid_union_failed")
    if not _one(hybrid):
        return refuse("hybrid_not_single_solid")

    reverse, _ = _sample(source, sample_count, 289)

    def measure(body):
        points, _ = _sample(body, sample_count * 2, 288)
        forward, _ = _closest(source, points)
        back, _ = _closest(body, reverse)
        return {"p95_mm": {
                    "prepared_to_source": round(float(np.percentile(forward, 95)), 4),
                    "source_to_prepared": round(float(np.percentile(back, 95)), 4),
                },
                "witness_mm": np.round(back[witness_indices], 4).tolist()}

    baseline, method = _prepared(source, config)
    report["baseline_method"] = method
    report["baseline"] = measure(baseline) if baseline is not None else None
    report["hybrid"] = measure(hybrid)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--face", type=int, action="append", required=True)
    parser.add_argument("--pitch", type=float, default=.85)
    parser.add_argument("--size", type=float, default=65.)
    parser.add_argument("--witness", type=int, action="append", default=[])
    args = parser.parse_args()
    try:
        report = audit(load_model(args.model).mesh, args.face, size=args.size,
                       pitch=args.pitch, witnesses=args.witness)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
