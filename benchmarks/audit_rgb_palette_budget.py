"""Measure geometry-free RGB24 palette bounds on independent projected UV grids."""
import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree

from audit_source_uv_variation import _phase_grid
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster

RADIUS = 24
BUDGETS = (2, 4, 8, 15)
MODELS = ("objects-holdout__Avocado.glb", "objects-holdout__Corset.glb",
          "materials-holdout__SheenChair.glb")
FIXED = ((224, 185, 82), (81, 119, 28))


def grid_range(step, offset=0):
    axis = np.arange(offset, 256, step)
    return np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), axis=-1).reshape(-1, 3)


def hits(points, centers):
    return (cKDTree(centers).query(points)[0] <= RADIUS)


def cell_cover(points, step):
    """Integer byte centers in a half-open grid cell, represented by inclusive endpoints."""
    lo = grid_range(step)
    hi = np.minimum(lo + step - 1, 255)
    mid = (lo + hi) / 2
    radius = RADIUS + (step - 1) * np.sqrt(3) / 2
    choices = cKDTree(points).query_ball_point(mid, radius + 1e-10)
    indices = [np.asarray(c, dtype=np.intp) for c in choices]
    for i, ids in enumerate(indices):
        v = points[ids]
        d = np.maximum(0, np.maximum(lo[i] - v, v - hi[i]))
        indices[i] = ids[np.sum(d ** 2, axis=1) <= RADIUS ** 2]
    return indices


def top_k_bound(points, weights, step, budgets):
    # Every byte palette chooses at most K cells. The sum ignores duplicate
    # coverage across cells, so is optimistic even when those cells overlap.
    counts = sorted((int(weights[ids].sum()) for ids in cell_cover(points, step)), reverse=True)
    total = int(weights.sum())
    return {k: min(total, sum(counts[:k])) for k in budgets}


def greedy_palettes(rgb, budgets, step=8):
    points, weights = np.unique(rgb.astype(np.int32), axis=0, return_counts=True)
    centers = np.unique(np.vstack((grid_range(step), grid_range(step, step//2), points)), axis=0)
    # Candidates can be non-observed colors. All selected colors are legal RGB bytes.
    ids = cKDTree(points).query_ball_point(centers, RADIUS + 1e-10)
    indptr = np.r_[0, np.cumsum([len(x) for x in ids])]
    cols = np.concatenate(ids).astype(np.int32)
    rows = np.repeat(np.arange(len(centers)), np.diff(indptr))
    allowed = np.sum((points[cols] - centers[rows])**2, axis=1) <= RADIUS**2
    coverage = csr_matrix((np.ones(int(allowed.sum()), dtype=np.int8),
                           (rows[allowed], cols[allowed])), shape=(len(centers), len(points)))
    palette, result = [], {}
    for k in range(1, max(budgets) + 1):
        gains = coverage @ weights
        best = int(gains.argmax())
        if gains[best] > 0:
            palette.append(centers[best].tolist())
            weights[coverage[best].indices] = 0
        if k in budgets:
            result[k] = list(palette)
    return result


def view_rgb(model, phase):
    source = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    mask = np.zeros(len(source.faces), dtype=bool)
    for span in model.texture_spans:
        mask[span.start:span.end] = True
    cache, uv_rgb, first_hits = {}, [], 0
    for direction in DIRECTIONS:
        frame = _frame(direction)
        grid = _phase_grid(source, frame, .4, phase)
        ids, _, _, bary = _raster(source, frame, .4, grid=grid, corner_weights=True)
        sampled = ids >= 0
        first_hits += int(sampled.sum())
        sampled[sampled] = mask[ids[sampled]]
        if sampled.any():
            uv_rgb.append(gather(model, ids[sampled], bary[sampled], cache))
    return np.concatenate(uv_rgb) if uv_rgb else np.empty((0, 3), dtype=np.uint8), first_hits


def inspect(fit, held):
    pixels, weights = np.unique(held.astype(np.int32), axis=0, return_counts=True)
    upper8 = top_k_bound(pixels, weights, 8, BUDGETS)
    upper16 = top_k_bound(pixels, weights, 16, BUDGETS)
    greedy = greedy_palettes(fit, BUDGETS)
    for k in BUDGETS:
        lloyd, _ = engine._cluster(fit, k)
        counts = dict(lloyd_hits=int(hits(held, lloyd).sum()),
                      greedy_hits=int(hits(held, greedy[k]).sum()))
        if max(counts.values()) > min(upper8[k], upper16[k]):
            raise ValueError("feasible palette beats optimistic upper bound")
        yield dict(palette_budget=k, **counts, upper_cell8_hits=upper8[k],
                   upper_cell16_hits=upper16[k],
                   greedy_palette=json.dumps(greedy[k], separators=(",", ":")))


def main():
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
    hashes = {}
    for category in ("object", "materials"):
        path = Path(__file__).with_name(f"khronos_{category}_holdout_results.csv")
        with path.open(newline="", encoding="utf-8") as file:
            hashes.update((r["filename"], r["source_sha256"]) for r in csv.DictReader(file))
    rows = []
    for name in MODELS:
        path = next((root / name for root in args.root if (root / name).is_file()), None)
        if path is None:
            raise ValueError(f"{name}: missing")
        with path.open("rb") as file:
            digest = file_digest(file, "sha256").hexdigest()
        if digest != hashes[name]:
            raise ValueError(f"{name}: not the pinned asset")
        model = load_model(path, capture_uv=True)
        fit, fit_all = view_rgb(model, (0., 0.))
        held, held_all = view_rgb(model, (.5, .5))
        if not len(fit) or not len(held):
            raise ValueError(f"{name}: no supported UV base-color hits")
        for row in inspect(fit, held):
            fixed = int(hits(held, FIXED).sum()) if name == MODELS[0] and row["palette_budget"] == 2 else None
            rows.append(dict(input=name, sha256=digest, source_tree=tree, fit_uv=len(fit),
                             fit_first_hits=fit_all, held_uv=len(held), held_first_hits=held_all,
                             fixed_prior_hits=fixed, **row))
            print(name, row, flush=True)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
