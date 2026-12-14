"""Measure fine projected regions after assigning previously measured RGB palettes."""
import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from audit_rgb_palette_budget import MODELS, RADIUS, view_rgb
from audit_source_uv_variation import _phase_grid
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster

DIAMETERS = (.4, .8, 1.2)
PHASES = ((0., .5), (.5, .5))
DEPTH_JUMP_MM = .8


def patch_ids(labels, depth):
    """Four-connected labels with a maximum neighboring first-hit depth jump."""
    positions = np.arange(labels.size, dtype=np.int32).reshape(labels.shape)
    rows, cols = [], []
    for a, b in ((np.s_[:, 1:], np.s_[:, :-1]), (np.s_[1:, :], np.s_[:-1, :])):
        eligible = (labels[a] >= 0) & (labels[a] == labels[b])
        join = np.zeros(eligible.shape, dtype=bool)
        join[eligible] = abs(depth[a][eligible] - depth[b][eligible]) <= DEPTH_JUMP_MM
        rows.append(positions[a][join])
        cols.append(positions[b][join])
    rows, cols = np.concatenate(rows), np.concatenate(cols)
    graph = coo_matrix((np.ones(len(rows), dtype=bool), (rows, cols)),
                       shape=(labels.size, labels.size)).tocsr()
    _, ids = connected_components(graph, directed=False, return_labels=True)
    return np.where(labels >= 0, ids.reshape(labels.shape) + 1, 0)


def disk_core(ids, pitch, diameter):
    rows, cols = ids.shape
    radius = diameter / (2 * pitch)
    extent = int(np.floor(radius + 1e-10))
    padded = np.pad(ids, extent)
    core = ids > 0
    for dr in range(-extent, extent + 1):
        for dc in range(-extent, extent + 1):
            if dr**2 + dc**2 <= radius**2 + 1e-10:
                window = padded[extent+dr:extent+dr+rows, extent+dc:extent+dc+cols]
                core &= ids == window
    return core


def patch_metrics(labels, depth, pitch):
    ids = patch_ids(labels, depth)
    sizes = np.bincount(ids.ravel())
    sizes[0] = 0
    present = sizes > 0
    result = dict(patches=int(present.sum()))
    for diameter in DIAMETERS:
        if diameter + 1e-10 < 2 * pitch:
            continue  # Disk contains only its center; do not report a trivial result.
        core = disk_core(ids, pitch, diameter)
        misses = present.copy()
        misses[ids[core]] = False
        key = str(int(round(diameter * 100)))
        result[f"no_core_{key}_patches"] = int(misses.sum())
        result[f"no_core_{key}_hits"] = int(sizes[misses].sum())
    return result


def view_samples(model, pitch, phase):
    source = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    textured = np.zeros(len(source.faces), dtype=bool)
    for span in model.texture_spans:
        textured[span.start:span.end] = True
    cache = {}
    for direction in DIRECTIONS:
        frame = _frame(direction)
        grid = _phase_grid(source, frame, pitch, phase)
        ids, depth, _, bary = _raster(source, frame, pitch, grid=grid, corner_weights=True)
        sampled = ids >= 0
        first = int(sampled.sum())
        sampled[sampled] = textured[ids[sampled]]
        rgb = gather(model, ids[sampled], bary[sampled], cache)
        yield depth, sampled, rgb, first


def evaluate(views, palette, pitch):
    total = Counter()
    for depth, sampled, rgb, first in views:
        if not len(rgb):
            total["first_hits"] += first
            continue
        delta = rgb[:, None].astype(np.int32) - palette[None].astype(np.int32)
        distances = np.einsum("ijk,ijk->ij", delta, delta)
        closest = distances.argmin(axis=1)
        matched = distances[np.arange(len(rgb)), closest] <= RADIUS**2
        full = np.full(depth.shape, -1, dtype=np.int32)
        full[sampled] = closest
        kept = full.copy()
        kept[sampled] = np.where(matched, closest, -1)
        total.update(first_hits=first, uv_hits=len(rgb), matched_hits=int(matched.sum()))
        for name, labels in (("all", full), ("matched", kept)):
            total.update({name+"_"+k: v for k,v in patch_metrics(labels, depth, pitch).items()})
    return dict(total)


def main(evaluator=evaluate):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, nargs="+", required=True)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    checkout = args.source_tree.resolve()
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src"):
        parser.error("point PYTHONPATH to the target checkout's src")
    if subprocess.check_output(["git", "-C", str(checkout), "status", "--porcelain", "--", "src"]):
        parser.error("target checkout has modified source files")
    tree = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD^{tree}"], text=True).strip()
    with Path(__file__).with_name("rgb_palette_budget_results.csv").open(newline="", encoding="utf-8") as file:
        prior = {(r["input"], int(r["palette_budget"])): r for r in csv.DictReader(file)}
    rows = []
    for name in MODELS:
        path = next((root / name for root in args.root if (root / name).is_file()), None)
        if path is None:
            raise ValueError(f"{name}: missing")
        with path.open("rb") as file:
            digest = file_digest(file, "sha256").hexdigest()
        if (digest, tree) != (prior[name, 8]["sha256"], prior[name, 8]["source_tree"]):
            raise ValueError(f"{name}: not the pinned asset and importer")
        model = load_model(path, capture_uv=True)
        fit, _ = view_rgb(model, (0., 0.))
        for pitch in (.4, .2):
            for phase in PHASES:
                views = list(view_samples(model, pitch, phase))
                for k in (8, 15):
                    old = prior[name, k]
                    greedy = int(old["greedy_hits"]) > int(old["lloyd_hits"])
                    key = "greedy" if greedy else "lloyd"
                    if greedy:
                        palette = np.asarray(json.loads(old["greedy_palette"]))
                    else:
                        palette, _ = engine._cluster(fit, k)
                    row = evaluator(views, palette, pitch)
                    if pitch == .4 and phase == (.5, .5):
                        if (row["uv_hits"], row["matched_hits"]) != (int(old["held_uv"]), int(old[key+"_hits"])):
                            raise ValueError("RGB hit count disagrees with prior palette run")
                    rows.append(dict(input=name, sha256=digest, source_tree=tree, pitch_mm=pitch,
                                     phase_y=phase[1], phase_x=phase[0], budget=k, palette_fit=key,
                                     palette=json.dumps(palette.tolist(), separators=(",", ":")), **row))
                    print(name, pitch, phase, k, row, flush=True)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
