"""Diagnostic-only test of removing exactly zero-area triangles from welded shells."""

import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
import subprocess

import numpy as np
import trimesh

from audit_shell_loss import shell_key
from audit_source_shell_colors import PHASES
from audit_source_uv_variation import _phase_grid
from audit_visible_shells import FACE_CAP, WELD_MM, shell_labels, shell_properties
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster


def remove_zero(source, welded, vertices, indices):
    """Require exact zero area both before and after the topology weld."""
    local, inverse = np.unique(welded[indices], return_inverse=True)
    part = trimesh.Trimesh(vertices[local], inverse.reshape(-1, 3), process=False)
    drop = (part.area_faces == 0) & (source.area_faces[indices] == 0)
    if not drop.any():
        return None, indices[:0]
    part.update_faces(~drop)
    part.remove_unreferenced_vertices()
    if not part.is_volume or not (part.area_faces > 1e-12).all():
        return None, indices[:0]
    return part, indices[drop]


def scene_appearance(model, mesh, kept_faces, *, pitch, phase):
    source_hits = mask_changes = face_changes = depth_changes = rgb_changes = 0
    kept = trimesh.Trimesh(mesh.vertices, mesh.faces[kept_faces], process=False)
    cache = {}
    for direction in DIRECTIONS:
        frame = _frame(direction)
        grid = _phase_grid(mesh, frame, pitch, phase)
        a, za, _, wa = _raster(mesh, frame, pitch, grid=grid, corner_weights=True)
        b, zb, _, wb = _raster(kept, frame, pitch, grid=grid, corner_weights=True)
        common = (a >= 0) & (b >= 0)
        source_hits += int((a >= 0).sum())
        mask_changes += int(np.count_nonzero((a >= 0) != (b >= 0)))
        ai, bi = a[common], kept_faces[b[common]]
        face_changes += int(np.count_nonzero(ai != bi))
        depth_changes += int(np.count_nonzero(np.abs(za[common] - zb[common]) > .00001))
        rgb_changes += int(np.count_nonzero(np.any(gather(model, ai, wa[common], cache) !=
                                                  gather(model, bi, wb[common], cache), axis=1)))
    return dict(source_hits=source_hits, mask_changes=mask_changes, face_changes=face_changes,
                depth_changes=depth_changes, rgb_changes=rgb_changes)


def audit(model):
    if len(model.mesh.faces) > FACE_CAP or model.face_rgb is None:
        raise ValueError("Source outside triangle/color scope")
    mesh = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    labels, faces, vertices, order, offsets = shell_labels(mesh)
    shells, solids = shell_properties(faces, vertices, order, offsets)
    before = len(solids)
    kept = np.ones(len(faces), dtype=bool)
    repaired, checks, shifts = [], [], {}
    for i, (a, b) in enumerate(zip(offsets[:-1], offsets[1:], strict=True)):
        if i in solids:
            continue
        indices = order[a:b]
        part, removed = remove_zero(mesh, faces, vertices, indices)
        if part is not None:
            shift = float(np.linalg.norm(vertices[faces[indices]] -
                                         mesh.vertices[mesh.faces[indices]], axis=2).max())
            if shift > np.sqrt(3) * WELD_MM + 1e-10:
                raise ValueError("Unexpected vertex displacement from topology weld")
            shifts[i] = round(shift, 10)
            kept[removed] = False
            solids[i] = part
            repaired.append(i)
    keys = [shell_key(vertices, faces[order[a:b]]) for a, b in zip(offsets[:-1], offsets[1:], strict=True)]
    checked = set()
    for i in repaired:
        for j in solids:
            pair = tuple(sorted((i, j)))
            if i == j or pair in checked:
                continue
            a, b = solids[i], solids[j]
            if not np.all(np.minimum(a.bounds[1], b.bounds[1]) > np.maximum(a.bounds[0], b.bounds[0])):
                continue
            if len(checked) >= 80:
                raise ValueError("Repaired shell pair budget exceeded")
            checked.add(pair)
            try:
                volume = round(float(engine._intersect(a, b)), 8)
            except (ValueError, RuntimeError):
                volume = None
            checks.append(dict(pair=sorted((keys[i], keys[j])), overlap_mm3=volume))
    rows = []
    for phase in PHASES:
        frame_counts = [0, 0, 0]
        for direction in DIRECTIONS:
            frame = _frame(direction)
            grid = _phase_grid(mesh, frame, .4, phase)
            ids, _, _ = _raster(mesh, frame, .4, grid=grid)
            hit = labels[ids[ids >= 0]]
            frame_counts[0] += len(hit)
            frame_counts[1] += int(np.isin(hit, list(solids)).sum())
            frame_counts[2] += int(np.isin(hit, repaired).sum())
        rows.append(dict(phase=phase, source_hits=frame_counts[0], positive_after=frame_counts[1],
                         newly_positive_hits=frame_counts[2]))
    return dict(shell_count=len(shells), positive_before=before, positive_after=len(solids),
                deleted_faces=int((~kept).sum()),
                repairs=sorted([dict(key=keys[i], original_faces=shells[i]["faces"],
                                     max_vertex_weld_shift_mm=shifts[i],
                                     volume_mm3=round(float(solids[i].volume), 8)) for i in repaired],
                               key=lambda v: v["key"]),
                overlap_checks=sorted(checks, key=lambda v: v["pair"]),
                projected_positive_coverage=rows,
                raw_appearance=[dict(pitch=p, phase=phase, **scene_appearance(
                    model, mesh, np.flatnonzero(kept), pitch=p, phase=phase))
                    for p in (.8, .4) for phase in PHASES])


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
    report = dict(input=args.input.name, sha256=digest, source_tree=tree, size_mm=65,
                  **audit(load_model(args.input, capture_uv=True)))
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
