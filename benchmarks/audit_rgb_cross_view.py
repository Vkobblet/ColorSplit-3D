"""Audit whether local RGB patch absorption assigns the same surface the same color."""
import argparse
import csv
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import subprocess

import numpy as np

from audit_rgb_palette_budget import MODELS, RADIUS
from audit_rgb_palette_patches import PHASES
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


def inspect(model, palette, phase):
    source = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    mask = np.zeros(len(source.faces), dtype=bool)
    for span in model.texture_spans:
        mask[span.start:span.end] = True
    rng = np.random.default_rng(81531)
    area = np.asarray(source.area_faces)
    faces = rng.choice(len(area), size=PROBES, p=area/area.sum())
    faces = faces[mask[faces]]
    uv = rng.random((len(faces), 2))
    reflected = uv.sum(axis=1) > 1
    uv[reflected] = 1 - uv[reflected]
    weights = np.c_[1 - uv.sum(axis=1), uv]
    world = np.einsum("ni,nij->nj", weights, source.triangles[faces])
    cache = {}
    raw_probe = gather(model, faces, weights, cache)
    raw_delta = raw_probe[:, None].astype(np.int32) - palette[None].astype(np.int32)
    raw_d = np.einsum("ijk,ijk->ij", raw_delta, raw_delta)
    raw_label = raw_d.argmin(axis=1)
    raw_match = raw_d[np.arange(len(faces)), raw_label] <= RADIUS**2
    before, after, before8, after8 = [], [], [], []
    registered = exact_rgb = over_at_probe = 0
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
        hit, r, c = register(world, faces, frame, origin, PITCH, ids, depth)
        difference = pix_rgb[r, c].astype(np.int32) - raw_probe[hit].astype(np.int32)
        square = np.einsum("ij,ij->i", difference, difference)
        same = square == 0
        # The relaxed screen still holds the original nearest label fixed.
        # New colors outside tolerance at the 3D point are counted separately.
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
        # Keep out-of-tolerance relabels as separate evidence, not omissions.
        over_at_probe += int((stable & (raw_d[hit, new_labels] > RADIUS**2)).sum())
    before, after = np.stack(before), np.stack(after)
    return dict(probes=PROBES, supported_uv_probes=len(faces), registered_views=registered,
                exact_rgb_views=exact_rgb, matched_views=int((before >= 0).sum()),
                near_views=int((np.stack(before8) >= 0).sum()), near_after_over_rgb24=over_at_probe,
                **pair_counts(before, after),
                **{"near_"+k:v for k,v in pair_counts(np.stack(before8), np.stack(after8)).items()})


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
            row = inspect(model, palette, phase)
            rows.append(dict(input=name, sha256=digest, source_tree=tree, pitch_mm=PITCH,
                             phase_x=phase[0], phase_y=phase[1], **row))
            print(name, phase, row, flush=True)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
