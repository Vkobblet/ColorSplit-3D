"""Bound the colors that unchanged shells can reproduce with one spool each."""

import argparse
import csv
from hashlib import file_digest
from pathlib import Path
import subprocess

import numpy as np

from audit_source_uv_variation import _phase_grid
from audit_visible_shells import FACE_CAP, overlap_report, shell_labels, shell_properties
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.engine import _normalize
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster


NAMES = ("cube-pets__animal-cat.glb", "mini-dungeon__chest.glb", "khronos__ToyCar.glb",
         "threejs__RobotExpressive.glb", "objects-holdout__Avocado.glb",
         "materials-holdout__BarramundiFish.glb")
RADIUS = 24
PHASES = ((0., 0.), (.5, .5))


def incompatible_pairs(rgb, radius=RADIUS):
    """Count disjoint pairs separated by >2r on a channel, a lower bound."""
    n = len(rgb) // 2
    if n == 0:
        return 0
    values = np.sort(np.asarray(rgb, dtype=np.int16), axis=0)
    # Pair extremes in each channel. Use the strongest channel, never sum
    # channels (which could charge a sample more than once).
    differences = values[-1:-1-n:-1] - values[:n]
    return int(np.count_nonzero(differences > 2 * radius, axis=0).max())


def shell_bounds(labels, rgb, positive):
    order = np.argsort(labels, kind="stable")
    limits = np.r_[0, np.cumsum(np.bincount(labels, minlength=len(positive)))]
    counts = np.asarray([
        incompatible_pairs(rgb[order[a:b]]) for a, b in zip(limits[:-1], limits[1:], strict=True)
    ])
    return int(counts.sum()), int(counts[positive].sum())


def audit(model, *, size_mm=65., pitch=.8, interval=False, budget=None):
    if len(model.mesh.faces) > FACE_CAP:
        return [dict(status="triangle_limit", source_faces=len(model.mesh.faces))]
    if model.face_rgb is None:
        return [dict(status="missing_color", source_faces=len(model.mesh.faces))]
    mesh = _normalize(model.mesh.copy(include_visual=False), size_mm)
    labels, faces, vertices, order, offsets = shell_labels(mesh)
    shells, solids = shell_properties(faces, vertices, order, offsets)
    positive = np.array([s["state"] == "positive" for s in shells])
    textured = np.zeros(len(mesh.faces), dtype=bool)
    for span in model.texture_spans:
        textured[span.start:span.end] = True
    rows, pixels = [], {}
    for phase in PHASES:
        sampled_faces, weights = [], []
        for direction in DIRECTIONS:
            frame = _frame(direction)
            grid = _phase_grid(mesh, frame, pitch, phase)
            ids, _, _, bary = _raster(mesh, frame, pitch, grid=grid, corner_weights=True)
            selected = ids >= 0
            sampled_faces.append(ids[selected])
            weights.append(bary[selected])
        ids = np.concatenate(sampled_faces)
        if not len(ids):
            rows.append(dict(status="no_hits", phase="/".join(map(str, phase))))
            continue
        uv = gather(model, ids, np.concatenate(weights), pixels)
        by_shell = labels[ids]
        total, good = shell_bounds(by_shell, uv, positive)
        face_total, face_good = shell_bounds(by_shell, model.face_rgb[ids], positive)
        positive_hits = int(positive[by_shell].sum())
        visible = np.bincount(by_shell, minlength=len(positive)) > 0
        pairs = overlap_report(solids, visible)
        bounds = {}
        if interval:
            from shell_color_interval import group_interval
            (lower, upper), (closed_lower, closed_upper) = group_interval(by_shell, uv, positive)
            if upper > len(ids)-total or closed_upper > positive_hits-good:
                raise AssertionError("projected windows should subsume the channel-pair ceiling")
            bounds = {key + "_pct": round(100 * int(value) / len(ids), 4) for key, value in (
                ("tested_color_lower", lower), ("projection_color_upper", upper),
                ("closed_tested_color_lower", closed_lower), ("closed_projection_color_upper", closed_upper),
            )}
            bounds["pitch_mm"] = pitch
        if budget is not None:
            from shell_color_budget import group_budget
            every, closed = group_budget(by_shell, uv, positive, budget=budget)
            for k, (lo, hi, clo, chi) in enumerate(zip(*every, *closed, strict=True), 1):
                bounds.update({f"k{k}_{key}_pct": round(100 * int(value) / len(ids), 4)
                               for key, value in (("lower", lo), ("upper", hi),
                                                  ("closed_lower", clo), ("closed_upper", chi))})
            bounds["pitch_mm"] = pitch
        rows.append(dict(status="measured", phase="/".join(map(str, phase)), source_faces=len(mesh.faces),
                         shells=len(shells), positive_shells=len(solids),
                         sampled_hits=len(ids), uv_hits=int(textured[ids].sum()),
                         positive_hits=positive_hits, uv_forced_mismatches=total,
                         uv_positive_forced_mismatches=good, face_forced_mismatches=face_total,
                         face_positive_forced_mismatches=face_good,
                         one_color_per_shell_ceiling_pct=round(100*(1-total/len(ids)), 4),
                         closed_only_color_geometry_ceiling_pct=round(100*(positive_hits-good)/len(ids), 4),
                         **pairs, **bounds))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, nargs="+", required=True)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pitch", type=float, choices=(.4, .8), default=.8)
    parser.add_argument("--interval", action="store_true")
    parser.add_argument("--palette-budget", type=int, choices=(2, 3, 4))
    args = parser.parse_args()
    from colorsplit import engine
    checkout = args.source_tree.resolve()
    git = ["git", "-C", str(checkout)]
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src") or subprocess.check_output(
        [*git, "status", "--porcelain", "--", "src"]
    ):
        parser.error("use an exact clean source checkout and its PYTHONPATH")
    tree = subprocess.check_output([*git, "rev-parse", "HEAD^{tree}"], text=True).strip()
    with Path(__file__).with_name("inputs.csv").open(newline="", encoding="utf-8") as file:
        pinned = {row["filename"]: row["sha256"] for row in csv.DictReader(file)}
    rows = []
    for name in NAMES:
        path = next((r/name for r in args.root if (r/name).is_file()), None)
        if path is None:
            raise ValueError(f"{name}: fixture not found")
        with path.open("rb") as file:
            digest = file_digest(file, "sha256").hexdigest()
        if digest != pinned[name]:
            raise ValueError(f"{name}: fixture does not match pinned bytes")
        try:
            values = audit(load_model(path, capture_uv=True), pitch=args.pitch, interval=args.interval,
                           budget=args.palette_budget)
        except (ValueError, RuntimeError) as error:
            values = [dict(status="diagnostic_refused", reason=str(error))]
        rows.extend(dict(input=name, input_sha256=digest, source_tree=tree, **r) for r in values)
        print(name, [(r["status"], r.get("one_color_per_shell_ceiling_pct")) for r in values], flush=True)
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with args.output.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
