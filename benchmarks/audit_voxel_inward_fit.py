"""Experimental, bounded source-near fitting of repaired meshes. Never export."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from audit_repair_projection import projected_delta
from audit_voxel_origin_phase import ASSETS, PITCHES, distal_span, rib_source
from colorsplit import engine
from colorsplit.io import load_model
from run import find_input, HERE

CAPS = (0., .25, .50)


def inward_targets(source, host, pitch):
    """Move along host normals only; skip distant or substantially oblique targets."""
    v = host.vertices
    nearest = np.concatenate([engine.tr.proximity.closest_point(source, v[i:i+192])[0]
                              for i in range(0, len(v), 192)])
    delta = v - nearest
    d = np.linalg.norm(delta, axis=1)
    normals = host.vertex_normals.copy()
    normal_distance = np.einsum("ij,ij->i", delta, normals)
    use = (d > 1e-8) & (d <= 1.5 * pitch) & (normal_distance >= .7 * d)
    return normals, np.where(use, normal_distance, 0.)


def fit(host, normals, distance, limit):
    host_bad = ~np.isfinite(host.area_faces) | (host.area_faces <= 1e-9)
    if np.any(host_bad):
        return None, dict(status="degenerate_host", host_bad_faces=int(host_bad.sum()))
    move = np.minimum(distance, limit)
    candidate = host.copy()
    candidate.vertices = host.vertices - normals * move[:, None]
    area = candidate.area_faces
    facing = np.einsum("ij,ij->i", host.face_normals, candidate.face_normals)
    data = dict(host_bad_faces=0, moved_vertices=int(np.count_nonzero(move)), total_vertices=len(move),
                max_move_mm=float(move.max()), min_face_cosine=float(facing.min()),
                area_ratio_min=float(np.min(area / host.area_faces)))
    if np.any(~np.isfinite(area)) or np.any(area <= 1e-9) or np.any(facing < .1):
        return None, dict(data, status="distorted_faces")
    if not engine._one(candidate):
        return None, dict(data, status="invalid_volume")
    try:
        checked = engine._bool("union", candidate, candidate)
    except (ValueError, RuntimeError):
        return None, dict(data, status="backend_refused")
    if not engine._one(checked) or not np.isclose(checked.volume, candidate.volume, rtol=1e-4):
        return None, dict(data, status="backend_changed_volume")
    return candidate, dict(data, status="measured")


def measure(source, candidate, *, rib=False):
    p = projected_delta(source, candidate, pitch=.4, depth_limit=.5, patches=True)
    return dict(depth_match=p["source_depth_match"], p95_mm=p["common_depth_p95_mm"],
                silhouette_iou=p["silhouette_iou"], missing_pixels=p["missing"],
                largest_missing_mm2=max(v["patches"]["silhouette_missing"]["largest_area_mm2"]
                                        for v in p["views"]),
                rib_span_mm=distal_span(candidate) if rib else None)


def variants(source, pitch, *, rib=False):
    host, method = engine._prepared(source, engine.Config(repair=True, repair_pitch_mm=pitch))
    if method != "voxel_close_fill":
        return [dict(method=method, status="no_repaired_host")]
    normals, distance = inward_targets(source, host, pitch)
    rows = []
    for cap in CAPS:
        if cap:
            mesh, data = fit(host, normals, distance, cap * pitch)
        else:
            mesh, data = host, dict(status="measured", moved_vertices=0, total_vertices=len(distance),
                                   max_move_mm=0., min_face_cosine=1., area_ratio_min=1.,
                                   host_bad_faces=int(np.count_nonzero(~np.isfinite(host.area_faces) |
                                                                    (host.area_faces <= 1e-9))))
        if mesh is not None:
            data.update(measure(source, mesh, rib=rib))
        rows.append(dict(method=method, cap_voxel=cap, **data))
    return rows


def write_summary(results, path):
    columns = ("asset", "source_sha256", "voxel_mm", "method", "cap_voxel", "status",
               "host_bad_faces", "moved_vertices", "total_vertices", "max_move_mm", "min_face_cosine", "area_ratio_min",
               "depth_match", "p95_mm", "silhouette_iou", "missing_pixels", "largest_missing_mm2",
               "rib_span_mm")
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        for result in results:
            writer.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in result.items()})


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

    def inputs():
        for asset in ASSETS:
            entry = entries[f"objects-holdout__{asset}.glb"]
            src = find_input(entry, args.output, [args.input_root], False)
            yield asset, entry["sha256"], engine._normalize(load_model(src).mesh, 65), False
        for width in (1, 2, 3):
            yield f"rib-{width}", None, rib_source(width), True

    results = []
    for asset, digest, source, rib in inputs():
        for pitch in PITCHES:
            rows = [dict(asset=asset, source_sha256=digest, voxel_mm=pitch, **r)
                    for r in variants(source, pitch, rib=rib)]
            results.extend(rows)
            print(json.dumps(rows), flush=True)
            (args.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_summary(results, args.output / "summary.csv")


if __name__ == "__main__":
    main()
