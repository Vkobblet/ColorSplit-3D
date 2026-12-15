"""QA-only alignment and world-space extraction checks for flat island fixtures."""

import argparse
import csv
from dataclasses import replace
from itertools import permutations, product
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import trimesh

from audit_tilted_texture_islands import trial
from colorsplit import auto_inlays, engine
from colorsplit.io import load_model
from colorsplit.visible_color import analyze
from texture_island_control import generate


def panel_frame(mesh):
    """Fixture heuristic: the largest upward triangle gives its panel normal."""
    candidates = np.flatnonzero(mesh.face_normals[:, 2] > 1e-6)
    if not len(candidates):
        raise ValueError("fixture has no upward face")
    idx = candidates[np.argmax(mesh.area_faces[candidates])]
    normal = mesh.face_normals[idx]
    axis = np.cross(normal, [0., 0., 1.])
    length = np.linalg.norm(axis)
    matrix = (trimesh.transformations.rotation_matrix(np.arctan2(length, normal[2]), axis)
              if length > 1e-10 else np.eye(4))
    rotated = mesh.copy().apply_transform(matrix)
    if abs(max(rotated.extents) - 48) > .001:
        raise ValueError("fixture scale differs from the 48 mm panel")
    anchor = np.array([*rotated.bounds.mean(axis=0)[:2], rotated.bounds[0, 2]])
    return rotated, np.linalg.inv(matrix) @ trimesh.transformations.translation_matrix(anchor), normal


def sweep(parts, normal, poses=26):
    """Check transformed geometry directly, with a common or per-insert axis and a convex sweep bound."""
    if len(parts) != 3 or not all(engine._one(p) for p in parts):
        raise ValueError("expected three positive connected solids")
    axes = np.broadcast_to(np.asarray(normal, dtype=float), (2, 3))
    if not np.all(np.isfinite(axes)) or not np.allclose(np.linalg.norm(axes, axis=1), 1):
        raise ValueError("expected unit extraction axes")
    results = []
    for order in permutations((1, 2)):
        for i,k in enumerate(order):
            direction = axes[k-1]
            end = max((p.vertices @ direction).max() for p in parts)
            part = parts[k]
            fixed = (parts[0], *(parts[j] for j in order[i+1:]))
            travel = float(end - (part.vertices @ direction).min() + .5)
            hull = trimesh.convex.convex_hull(np.concatenate(
                [part.vertices, part.vertices + travel * direction]))
            bound = max(engine._intersect(hull, f) for f in fixed)
            hits = [max(engine._intersect(part.copy().apply_translation(d * direction), f) for f in fixed)
                    for d in np.linspace(0, travel, poses)]
            results.append(dict(order=list(order), insert=k, sampled_max_mm3=max(hits),
                                envelope_max_mm3=bound, travel_mm=travel))
    return results


def aligned(path, grid):
    model = load_model(path, capture_uv=True)
    rotated, to_world, normal = panel_frame(model.mesh)
    captured = []
    choose = auto_inlays.choose_two

    def observe(*args, **kwargs):
        answer = choose(*args, **kwargs)
        captured.append(answer[1])
        return answer

    with patch.object(auto_inlays, "choose_two", observe):
        result = analyze(replace(model, mesh=rotated), size=48, pitch=grid, bins=2, nozzle=.4,
                         sample_uv=True, auto_inlays=True)["inlay_trial"]
    if not result["passed"] or len(captured) != 1:
        return dict(reason=result["reason"], direction=normal.tolist(), motions=[])
    parts = [p.copy().apply_transform(to_world) for p in captured[0]]
    motions = sweep(parts, normal)
    raw_host, method = engine._prepared(model.mesh, engine.Config())
    if method != "weld_manifold":
        raise ValueError("fixture must be closed without repair")
    # Inserts and fitted host should all remain inside the original panel.
    excess = [max(0., p.volume - engine._intersect(p, raw_host)) for p in parts]
    return dict(reason=result["reason"], direction=normal.tolist(), motions=motions,
                max_part_outside_raw_mm3=max(excess))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows, evidence = [], []
    for angle, grid in product((0, 15, 25, 45, 70), (.4, .25)):
        path = args.output / f"tilt-{angle}.glb"
        generate(path, tilt_deg=angle)
        base = trial(path, grid)
        fit = aligned(path, grid)
        motions = fit["motions"]
        evidence.append(dict(tilt=angle, baseline=base, aligned=fit))
        row = dict(tilt=angle, grid=grid, sha256=base["sha256"],
                   baseline=base["reason"], aligned=fit["reason"], motions=len(motions),
                   sample_mm3=max((m["sampled_max_mm3"] for m in motions), default=None),
                   bound_mm3=max((m["envelope_max_mm3"] for m in motions), default=None),
                   outside_mm3=fit.get("max_part_outside_raw_mm3"))
        rows.append(row)
        print(json.dumps(row), flush=True)
    (args.output / "results.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        w = csv.DictWriter(file, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
