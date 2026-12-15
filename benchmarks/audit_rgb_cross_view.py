"""Audit whether local RGB patch absorption assigns the same surface the same color."""
import argparse
import csv
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from audit_rgb_palette_budget import MODELS, RADIUS
from audit_rgb_palette_patches import PHASES, patch_ids, patch_metrics
from audit_rgb_patch_absorption import absorb
from audit_source_uv_variation import _phase_grid
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster

PITCH = .2
DEPTH_LIMIT = .4
PROBES = 30_000


def register(world, faces, frame, origin, pitch, raster_ids, raster_depth):
    view = world @ frame
    cols, rows = np.floor((view[:, :2] - origin) / pitch + .5).astype(int).T
    inside = (rows >= 0) & (rows < raster_ids.shape[0]) & (cols >= 0) & (cols < raster_ids.shape[1])
    indices = np.flatnonzero(inside)
    r, c = rows[indices], cols[indices]
    same_face = raster_ids[r, c] == faces[indices]
    depth_ok = abs(raster_depth[r, c] - view[indices, 2]) <= DEPTH_LIMIT
    keep = same_face & depth_ok
    return indices[keep], r[keep], c[keep]


def pair_counts(before, after):
    pair = disagree = 0
    affected = np.zeros(before.shape[1], dtype=bool)
    usable = before >= 0
    if not np.array_equal(usable, after >= 0):
        raise ValueError("usable cross-view probe set changed")
    for a, b in combinations(range(len(before)), 2):
        both = usable[a] & usable[b]
        if (before[a, both] != before[b, both]).any():
            raise ValueError("same RGB received different nearest labels")
        different = both & (after[a] != after[b])
        affected |= different
        pair += int(both.sum())
        disagree += int(different.sum())
    multi = usable.sum(axis=0) >= 2
    return dict(multi_view_probes=int(multi.sum()), view_pairs=pair,
                conflicting_probes=int(affected.sum()), conflicting_pairs=disagree)


def build_views(model, source, mask, palette, phase):
    cache = {}
    next_id = 1
    for direction in DIRECTIONS:
        frame = _frame(direction)
        grid = _phase_grid(source, frame, PITCH, phase)
        ids, depth, origin, bary = _raster(source, frame, PITCH, grid=grid, corner_weights=True)
        sampled = ids >= 0
        sampled[sampled] = mask[ids[sampled]]
        rgb = gather(model, ids[sampled], bary[sampled], cache)
        delta = rgb[:, None].astype(np.int32) - palette[None].astype(np.int32)
        d = np.einsum("ijk,ijk->ij", delta, delta)
        closest = d.argmin(axis=1)
        matched = d[np.arange(len(rgb)), closest] <= RADIUS**2
        labels = np.full(ids.shape, -1, dtype=int)
        labels[sampled] = np.where(matched, closest, -1)
        dist = np.zeros((*ids.shape, len(palette)), dtype=np.int16)
        dist[sampled] = np.minimum(d, RADIUS**2 + 1)
        updated, _ = absorb(labels, depth, dist, PITCH)
        pix_rgb = np.zeros((*ids.shape, 3), dtype=np.uint8)
        pix_rgb[sampled] = rgb
        changed = labels != updated
        groups = patch_ids(labels, depth)
        group_ids = np.zeros(int(groups.max())+1, dtype=int)
        unique = np.unique(groups[changed])
        group_ids[unique] = np.arange(next_id, next_id+len(unique))
        move = group_ids[groups]
        if not np.array_equal(move > 0, changed):
            raise ValueError("nonuniform original patch move")
        next_id += len(unique)
        yield frame, ids, depth, origin, pix_rgb, labels, updated, move


def collect_witnesses(model, source, mask, palette, views, seed):
    rng = np.random.default_rng(seed)
    area = np.asarray(source.area_faces)
    faces = rng.choice(len(area), size=PROBES, p=area/area.sum())
    faces = faces[mask[faces]]
    uv = rng.random((len(faces), 2))
    reflected = uv.sum(axis=1) > 1
    uv[reflected] = 1 - uv[reflected]
    weights = np.c_[1 - uv.sum(axis=1), uv]
    world = np.einsum("ni,nij->nj", weights, source.triangles[faces])
    raw_probe = gather(model, faces, weights, {})
    raw_delta = raw_probe[:, None].astype(np.int32) - palette[None].astype(np.int32)
    raw_d = np.einsum("ijk,ijk->ij", raw_delta, raw_delta)
    raw_label = raw_d.argmin(axis=1)
    raw_match = raw_d[np.arange(len(faces)), raw_label] <= RADIUS**2
    before, after, before8, after8, moves, over = [], [], [], [], [], []
    registered = exact_rgb = 0
    for frame, ids, depth, origin, pix_rgb, labels, updated, move in views:
        hit, r, c = register(world, faces, frame, origin, PITCH, ids, depth)
        difference = pix_rgb[r, c].astype(np.int32) - raw_probe[hit].astype(np.int32)
        square = np.einsum("ij,ij->i", difference, difference)
        same = square == 0
        new_labels = np.maximum(updated[r, c], 0)
        stable = ((square <= 8**2) & raw_match[hit] & (labels[r, c] == raw_label[hit])
                  & (updated[r, c] >= 0))
        registered += len(hit)
        exact_rgb += int(same.sum())
        for good, old_rows, new_rows in ((same, before, after), (stable, before8, after8)):
            point, yy, xx = hit[good], r[good], c[good]
            old = np.full(len(faces), -1, dtype=int)
            new = old.copy()
            old[point], new[point] = labels[yy, xx], updated[yy, xx]
            old_rows.append(old)
            new_rows.append(new)
        active = np.zeros(len(faces), dtype=int)
        risk = np.zeros(len(faces), dtype=bool)
        active[hit[stable]] = move[r[stable], c[stable]]
        risk[hit[stable]] = raw_d[hit[stable], new_labels[stable]] > RADIUS**2
        moves.append(active)
        over.append(risk)
    before, after, old, new, moves, over = map(np.stack, (before, after, before8, after8, moves, over))
    stats = dict(probes=PROBES, supported_uv_probes=len(faces), registered_views=registered,
                 exact_rgb_views=exact_rgb, matched_views=int((before >= 0).sum()),
                 near_views=int((old >= 0).sum()), near_after_over_rgb24=int(over.sum()),
                 **pair_counts(before, after),
                 **{"near_"+k:v for k,v in pair_counts(old, new).items()})
    return stats, (old, new, moves, over)


def freeze_moves(old, new, moves, over, size):
    """Solve exact equality constraints for the fixed set of witnessed binary moves."""
    frozen = np.zeros(size, dtype=bool)
    frozen[moves[over]] = True
    pairs = []
    for a, b in combinations(range(len(old)), 2):
        both = (old[a] >= 0) & (old[b] >= 0)
        if np.any(both & (old[a] != old[b])):
            raise ValueError("inconsistent original labels")
        disagree = both & (new[a] != new[b])
        frozen[moves[a, disagree]] = True
        frozen[moves[b, disagree]] = True
        agree_move = both & (moves[a] > 0) & (moves[b] > 0) & (new[a] == new[b])
        pairs.append(np.column_stack((moves[a, agree_move], moves[b, agree_move])))
    edges = np.concatenate(pairs) if pairs else np.empty((0, 2), dtype=int)
    graph = coo_matrix((np.ones(len(edges), dtype=bool), (edges[:, 0], edges[:, 1])),
                       shape=(size, size)).tocsr()
    _, group = connected_components(graph, directed=False, return_labels=True)
    bad = np.zeros(size, dtype=bool)
    bad[group[frozen]] = True
    selected = bad[group]
    selected[0] = False
    return selected


def consensus_stats(data, frozen):
    old, new, moves, over = data
    final = np.where(frozen[moves], old, new)
    result = pair_counts(old, final)
    result["over_rgb24"] = int((over & ~frozen[moves]).sum())
    return result


def inspect(model, palette, phase, *, consensus=False):
    source = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    mask = np.zeros(len(source.faces), dtype=bool)
    for span in model.texture_spans:
        mask[span.start:span.end] = True
    views = list(build_views(model, source, mask, palette, phase))
    stats, train = collect_witnesses(model, source, mask, palette, views, 81531)
    if not consensus:
        return stats
    size = 1 + max(int(v[-1].max()) for v in views)
    frozen = freeze_moves(*train, size)
    checked = consensus_stats(train, frozen)
    if checked["conflicting_probes"] or checked["over_rgb24"]:
        raise ValueError("witness constraints violated")
    hold_stats, hold = collect_witnesses(model, source, mask, palette, views, 91531)
    checked_hold = consensus_stats(hold, frozen)
    plain = kept = before_coreless = after_coreless = 0
    for _, _, depth, _, _, labels, updated, move in views:
        final = np.where(frozen[move], labels, updated)
        plain += int((labels != updated).sum())
        kept += int((labels != final).sum())
        before_coreless += patch_metrics(labels, depth, PITCH)["no_core_80_hits"]
        after_coreless += patch_metrics(final, depth, PITCH)["no_core_80_hits"]
    stats.update(proposed_pixels=plain, kept_pixels=kept, frozen_patch_moves=int(frozen.sum()),
                 before_coreless=before_coreless, after_coreless=after_coreless,
                 train_conflicts_after=checked["conflicting_probes"], train_over_after=checked["over_rgb24"],
                 hold_multi_view_probes=hold_stats["near_multi_view_probes"],
                 hold_near_views=hold_stats["near_views"],
                 hold_conflicts_before=hold_stats["near_conflicting_probes"],
                 hold_conflicts_after=checked_hold["conflicting_probes"],
                 hold_over_before=hold_stats["near_after_over_rgb24"], hold_over_after=checked_hold["over_rgb24"])
    return stats

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, nargs="+", required=True)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--consensus", action="store_true")
    args = parser.parse_args()
    checkout = args.source_tree.resolve()
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src"):
        parser.error("point PYTHONPATH to the target checkout's src")
    if subprocess.check_output(["git", "-C", str(checkout), "status", "--porcelain", "--", "src"]):
        parser.error("target checkout has modified source files")
    tree = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD^{tree}"], text=True).strip()
    with Path(__file__).with_name("rgb_palette_patch_results.csv").open(newline="", encoding="utf-8") as file:
        prior = {r["input"]: r for r in csv.DictReader(file) if r["budget"] == "15"}
    rows = []
    for name in MODELS:
        path = next((root / name for root in args.root if (root / name).is_file()), None)
        if path is None:
            raise ValueError(f"{name}: missing")
        with path.open("rb") as file:
            digest = file_digest(file, "sha256").hexdigest()
        if (digest, tree) != (prior[name]["sha256"], prior[name]["source_tree"]):
            raise ValueError(f"{name}: not the pinned asset and importer")
        model = load_model(path, capture_uv=True)
        palette = np.asarray(json.loads(prior[name]["palette"]))
        for phase in PHASES:
            row = inspect(model, palette, phase, consensus=args.consensus)
            rows.append(dict(input=name, sha256=digest, source_tree=tree, pitch_mm=PITCH,
                             phase_x=phase[0], phase_y=phase[1], **row))
            print(name, phase, row, flush=True)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
