"""Trim two measured RobotExpressive collision pairs, without exporting parts."""

import argparse
from hashlib import file_digest
from itertools import product
import json
from pathlib import Path
import subprocess

import numpy as np
import trimesh

from audit_shell_loss import shell_key
from audit_source_shell_colors import PHASES
from audit_source_uv_variation import _phase_grid
from audit_visible_shells import shell_labels, shell_properties
from audit_zero_area_shells import remove_zero
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.visible_color import _raster


EPS_VOLUME = .00001
INPUT_REPORT = Path(__file__).with_name("robot_zero_area.json")


def trim_pair(a, b, keep):
    """Ownership: leave one solid unchanged; cut its exact volume from the other."""
    if keep == 0:
        return a, engine._bool("difference", b, a)
    if keep == 1:
        return engine._bool("difference", a, b), b
    raise ValueError("Invalid owner")


def pair_raster(parts, frame, grid, pitch):
    a = parts[0]
    mesh = trimesh.util.concatenate(parts)
    ids, depth, _ = _raster(mesh, frame, pitch, grid=grid)
    return ids >= 0, depth, ids >= len(a.faces)


def appearance(original, parts, pitch=.2):
    reference = trimesh.util.concatenate(original)
    result = []
    for phase in PHASES:
        totals = dict(source_hits=0, silhouette_changes=0, depth_changes=0, owner_changes=0)
        for direction in DIRECTIONS:
            frame = _frame(direction)
            grid = _phase_grid(reference, frame, pitch, phase)
            a, za, ca = pair_raster(original, frame, grid, pitch)
            b, zb, cb = pair_raster(parts, frame, grid, pitch)
            common = a & b
            totals["source_hits"] += int(a.sum())
            totals["silhouette_changes"] += int(np.count_nonzero(a != b))
            totals["depth_changes"] += int(np.count_nonzero(np.abs(za[common] - zb[common]) > .00001))
            totals["owner_changes"] += int(np.count_nonzero(ca[common] != cb[common]))
        result.append(dict(phase=phase, **totals))
    return result


def sampled_withdrawal(moving, fixed, steps=32):
    """Sample translations only, with the original contact pose at t=0."""
    span = float(np.linalg.norm(np.ptp(np.vstack((moving.bounds, fixed.bounds)), axis=0)) + .5)
    results = []
    for raw in product((-1, 0, 1), repeat=3):
        if raw == (0, 0, 0):
            continue
        vector = np.array(raw) / np.linalg.norm(raw)
        for step in range(1, steps+1):
            t = span * step / steps
            moved = moving.copy().apply_translation(t * vector)
            try:
                volume = engine._intersect(moved, fixed)
            except (ValueError, RuntimeError):
                results.append(dict(direction=raw, first_collision_mm=None, status="boolean_error"))
                break
            if volume > EPS_VOLUME:
                results.append(dict(direction=raw, first_collision_mm=round(t, 6), status="collision"))
                break
        else:
            results.append(dict(direction=raw, first_collision_mm=None, status="sampled_clear"))
    return dict(sample_step_mm=round(span / steps, 6), paths=results)


def audit(model, source):
    mesh = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    _, faces, vertices, order, offsets = shell_labels(mesh)
    _, solids = shell_properties(faces, vertices, order, offsets)
    keys = [shell_key(vertices, faces[order[a:b]]) for a, b in zip(offsets[:-1], offsets[1:], strict=True)]
    wanted = {v["key"] for v in source["repairs"]}
    rows = []
    for collision in source["overlap_checks"]:
        volume = collision["overlap_mm3"]
        if volume is None or volume <= EPS_VOLUME:
            continue
        entries, colors = {}, {}
        repaired, neighbor = sorted(collision["pair"], key=lambda k: k not in wanted)
        for key in (repaired, neighbor):
            i = keys.index(key)
            ids = order[offsets[i]:offsets[i+1]]
            if any(np.any((ids >= span.start) & (ids < span.end)) for span in model.texture_spans):
                raise ValueError("Texture data is outside this uniform RGB control")
            palette = np.unique(model.face_rgb[ids], axis=0)
            if len(palette) != 1:
                raise ValueError("Non-uniform shell outside this control")
            colors[key] = palette[0].tolist()
            if key in wanted:
                part, _ = remove_zero(mesh, faces, vertices, ids)
            else:
                part = solids[i]
            if part is None:
                raise ValueError("Pinned repair no longer closes")
            entries[key] = part
        original = (entries[repaired], entries[neighbor])
        baseline = engine._intersect(*original)
        if abs(baseline - volume) > EPS_VOLUME:
            raise ValueError("Original overlap does not match pinned audit")
        variants = []
        for i in range(2):
            parts = trim_pair(*original, keep=i)
            if not all(engine._one(p) for p in parts):
                raise ValueError("Trim created disconnected or invalid pieces")
            variants.append(dict(owner=i, overlap_after_mm3=round(engine._intersect(*parts), 8),
                                 volumes_mm3=[round(float(p.volume), 8) for p in parts],
                                 union_volume_error_mm3=round(float(abs(sum(p.volume for p in parts) -
                                     (sum(p.volume for p in original) - baseline))), 8),
                                 appearance=appearance(original, parts),
                                 repaired_shell_withdrawal=sampled_withdrawal(parts[0], parts[1])))
        rows.append(dict(shells=[repaired, neighbor], rgb=[colors[repaired], colors[neighbor]],
                         original_overlap_mm3=volume, variants=variants))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    prior = json.loads(INPUT_REPORT.read_text(encoding="utf-8"))
    checkout = args.source_tree.resolve()
    git = ["git", "-C", str(checkout)]
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src") or subprocess.check_output(
        [*git, "status", "--porcelain", "--", "src"]
    ):
        parser.error("Use a clean checkout and its PYTHONPATH")
    tree = subprocess.check_output([*git, "rev-parse", "HEAD^{tree}"], text=True).strip()
    with args.input.open("rb") as file:
        digest = file_digest(file, "sha256").hexdigest()
    if digest != prior["sha256"] or tree != prior["source_tree"]:
        parser.error("Input or source tree does not match the pinned audit")
    rows = audit(load_model(args.input, capture_uv=True), prior)
    report = dict(source_tree=tree, input_sha256=digest, appearance_pitch_mm=.2, rows=rows)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
