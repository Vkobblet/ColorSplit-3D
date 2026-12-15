"""Measure which visible surfaces vanish if non-positive source shells are dropped."""

import argparse
import csv
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess

import numpy as np
import trimesh

from audit_source_uv_variation import _phase_grid
from audit_source_shell_colors import PHASES
from audit_visible_shells import FACE_CAP, WELD_MM, shell_labels, shell_properties
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.visible_color import _raster


def loss_masks(ids, depth, filtered_ids, filtered_depth, retained, tolerance=.00001):
    """Distinguish silhouette loss from a newly exposed, deeper surface."""
    hit = ids >= 0
    removed = hit.copy()
    removed[hit] = ~retained[ids[hit]]
    kept = hit & ~removed
    if np.any((filtered_ids >= 0) & ~hit) or np.any(filtered_ids[kept] < 0):
        raise ValueError("Subset raster unexpectedly changed unaffected silhouette")
    if np.any(np.abs(depth[kept] - filtered_depth[kept]) > tolerance):
        raise ValueError("Subset raster unexpectedly changed a retained first surface")
    silhouette = removed & (filtered_ids < 0)
    comparable = removed & (filtered_ids >= 0)
    recess = comparable.copy()
    delta = depth[comparable] - filtered_depth[comparable]
    if np.any(delta < -tolerance):
        raise ValueError("Subset raster unexpectedly moved a surface toward the camera")
    recess[comparable] = delta > tolerance
    return removed, silhouette, recess


def shell_key(vertices, faces):
    """Fingerprint a welded shell independent of importer face/vertex order."""
    points = np.rint(vertices / WELD_MM).astype(np.int64)
    unique, ids = np.unique(points[faces].reshape(-1, 3), axis=0, return_inverse=True)
    triangles = np.sort(ids.reshape(-1, 3), axis=1)
    triangles = triangles[np.lexsort(triangles.T[::-1])]
    return sha256(unique.astype("<i8").tobytes() + triangles.astype("<i8").tobytes()).hexdigest()


def audit(mesh, pitch):
    if len(mesh.faces) > FACE_CAP:
        raise ValueError("Source exceeds the triangle budget")
    mesh = engine._normalize(mesh.copy(include_visual=False), 65.)
    labels, faces, vertices, order, offsets = shell_labels(mesh)
    shells, solids = shell_properties(faces, vertices, order, offsets)
    keys = [shell_key(vertices, faces[order[a:b]]) for a, b in zip(offsets[:-1], offsets[1:], strict=True)]
    retained = np.isin(labels, list(solids))
    kept = trimesh.Trimesh(mesh.vertices, mesh.faces[retained], process=False)
    rows = []
    for phase in PHASES:
        for i, direction in enumerate(DIRECTIONS):
            frame = _frame(direction)
            grid = _phase_grid(mesh, frame, pitch, phase)
            ids, depth, _ = _raster(mesh, frame, pitch, grid=grid)
            if retained.any():
                other, other_depth, _ = _raster(kept, frame, pitch, grid=grid)
            else:
                other, other_depth = np.full_like(ids, -1), np.empty_like(depth)
            removed, silhouette, recess = loss_masks(ids, depth, other, other_depth, retained)
            hits = labels[ids[removed]]
            losses = []
            for shell, count in zip(*np.unique(hits, return_counts=True), strict=True):
                losses.append(dict(shell=keys[shell], hits=int(count), **shells[shell]))
            losses.sort(key=lambda item: item["shell"])
            displacement = np.abs(depth[recess] - other_depth[recess])
            rows.append(dict(phase=phase, view=i, source_hits=int((ids >= 0).sum()),
                             removed_hits=int(removed.sum()), silhouette_hits=int(silhouette.sum()),
                             recessed_hits=int(recess.sum()),
                             same_depth_hits=int(removed.sum()-silhouette.sum()-recess.sum()),
                             recess_p95_mm=round(float(np.percentile(displacement, 95)), 6)
                             if len(displacement) else None, loss_shells=losses))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    checkout = args.source_tree.resolve()
    git = ["git", "-C", str(checkout)]
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src") or subprocess.check_output(
        [*git, "status", "--porcelain", "--", "src"]
    ):
        parser.error("Use a clean checkout and its PYTHONPATH")
    tree = subprocess.check_output([*git, "rev-parse", "HEAD^{tree}"], text=True).strip()
    with Path(__file__).with_name("inputs.csv").open(newline="", encoding="utf-8") as file:
        pinned = {row["filename"]: row["sha256"] for row in csv.DictReader(file)}
    with args.input.open("rb") as file:
        digest = file_digest(file, "sha256").hexdigest()
    if digest != pinned.get(args.input.name):
        parser.error("Input does not match the pinned manifest")
    mesh = load_model(args.input).mesh
    report = dict(input=args.input.name, sha256=digest, source_tree=tree, size_mm=65,
                  grids=[dict(pitch_mm=p, views=audit(mesh, p)) for p in (.8, .4)])
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, separators=(",", ":"))
        file.write("\n")


if __name__ == "__main__":
    main()
