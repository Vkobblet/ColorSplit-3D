"""Audit whether existing shells account for visible geometry before doing repair."""
import argparse
import csv
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

from audit_source_uv_variation import _phase_grid
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.engine import _intersect, _normalize
from colorsplit.io import load_model
from colorsplit.visible_color import _raster

PAIR_LIMIT = 40
FACE_CAP = 60_000
WELD_MM = .00001


def shell_labels(source):
    """Weld positions for topology only; preserve raw face indices for visibility."""
    keys = np.rint(source.vertices / WELD_MM).astype(np.int64)
    _, keep, inverse = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    faces = inverse[source.faces]
    edges = np.sort(faces[:, ((0, 1), (1, 2), (2, 0))], axis=2).reshape(-1, 2)
    _, roots, edge_ids = np.unique(edges, axis=0, return_index=True, return_inverse=True)
    current = np.repeat(np.arange(len(faces)), 3)
    peers = roots[edge_ids] // 3
    graph = coo_matrix((np.ones(len(current), dtype=np.int8), (current, peers)),
                       shape=(len(faces), len(faces))).tocsr()
    count, labels = connected_components(graph, directed=False)
    vertices = source.vertices[keep]
    # Group faces in one sort instead of scanning all faces once per shell.
    order = np.argsort(labels, kind="stable")
    offsets = np.r_[0, np.cumsum(np.bincount(labels, minlength=count))]
    return labels, faces, vertices, order, offsets


def shell_properties(faces, vertices, order, offsets):
    result, solids = [], {}
    for idx, (lo, hi) in enumerate(zip(offsets[:-1], offsets[1:], strict=True)):
        indices = order[lo:hi]
        if len(indices) < 4:
            result.append(dict(state="open_or_degenerate", faces=len(indices)))
            continue
        local, inv = np.unique(faces[indices], return_inverse=True)
        mesh = trimesh.Trimesh(vertices[local], inv.reshape(-1, 3), process=False)
        if not np.all(mesh.area_faces > 1e-12):
            state = "open_or_degenerate"
        elif not mesh.is_watertight:
            state = "open_or_nonmanifold"
        elif not mesh.is_volume:
            state = "closed_nonpositive"
        else:
            state = "positive"
            solids[idx] = mesh
        result.append(dict(state=state, faces=len(indices)))
    return result, solids


def visible_counts(mesh, labels, size, *, pitch, phase):
    all_hits = np.zeros(size, dtype=int)
    per_view = []
    for direction in DIRECTIONS:
        frame = _frame(direction)
        grid = _phase_grid(mesh, frame, pitch, phase)
        face, _, _ = _raster(mesh, frame, pitch, grid=grid)
        hits = np.bincount(labels[face[face >= 0]], minlength=size)
        all_hits += hits
        per_view.append(hits)
    return all_hits, per_view


def overlap_report(solids, visible):
    # Check only pairings of positive shells seen in either six-view phase.
    active = {i: s for i, s in solids.items() if visible[i]}
    if len(active) > 40:
        return dict(pair_state="bounded_shell_count", checked=0)
    pairs = [(i, j) for i, j in combinations(active, 2)
             if np.all(np.minimum(active[i].bounds[1], active[j].bounds[1])
                       > np.maximum(active[i].bounds[0], active[j].bounds[0]))]
    if len(pairs) > PAIR_LIMIT:
        return dict(pair_state="bounded_pair_count", candidate_pairs=len(pairs), checked=0)
    values, failures = [], 0
    for i, j in pairs:
        try:
            values.append(_intersect(active[i], active[j]))
        except (ValueError, RuntimeError):
            failures += 1
    return dict(pair_state="measured" if not failures else "boolean_incomplete",
                candidate_pairs=len(pairs), visible_positive_shells=len(active),
                checked=len(values), boolean_failures=failures,
                positive_pairs=sum(v > 1e-5 for v in values),
                max_overlap_mm3=max(values, default=0.))


def audit(model, *, size_mm=65., pitch=.8):
    if len(model.mesh.faces) > FACE_CAP:
        return dict(status="triangle_limit", source_faces=len(model.mesh.faces))
    mesh = _normalize(model.mesh.copy(include_visual=False), size_mm)
    labels, faces, vertices, order, offsets = shell_labels(mesh)
    shells, solids = shell_properties(faces, vertices, order, offsets)
    flags = np.asarray([s["state"] == "positive" for s in shells])
    phases, visible = [], np.zeros(len(shells), dtype=bool)
    for phase in ((0., 0.), (.5, .5)):
        counts, views = visible_counts(mesh, labels, len(shells), pitch=pitch, phase=phase)
        visible |= counts > 0
        view_pct = [float(100 * v[flags].sum()/v.sum()) for v in views if v.sum()]
        phases.append(dict(phase=list(phase), hits=int(counts.sum()),
                           positive_hits=int(counts[flags].sum()),
                           minimum_view_positive_percent=min(view_pct, default=None)))
    return dict(status="measured", source_faces=len(mesh.faces), shells=len(shells),
                positive_shells=len(solids), visible_shells=int(visible.sum()),
                positive_visible_shells=int(np.count_nonzero(visible & flags)),
                dominant_shells=sorted([dict(**s, visible=bool(visible[i]))
                                       for i, s in enumerate(shells)],
                                       key=lambda s: (-s["faces"], s["state"], not s["visible"]))[:8],
                phases=phases, overlap=overlap_report(solids, visible))


def write_summary(path, report):
    rows = []
    for r in report["rows"]:
        summary = {k: v for k, v in r.items() if not isinstance(v, (list, dict))}
        summary["source_tree"] = report["source_tree"]
        summary.update(r.get("overlap", {}))
        for i, phase in enumerate(r.get("phases", [])):
            hits = phase["hits"]
            summary[f"phase{i}_sampled_hits"] = hits
            summary[f"phase{i}_positive_pct"] = round(100 * phase["positive_hits"] / hits, 4) if hits else None
            minimum = phase["minimum_view_positive_percent"]
            summary[f"phase{i}_worst_view_pct"] = round(minimum, 4) if minimum is not None else None
        rows.append(summary)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, nargs="+", required=True, help="directories with pinned inputs")
    parser.add_argument("--partition", nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--source-tree", type=Path, required=True)
    args = parser.parse_args()
    checkout = args.source_tree.resolve()
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src"):
        parser.error("point PYTHONPATH to the target checkout's src")
    if subprocess.check_output(["git", "-C", str(checkout), "status", "--porcelain", "--", "src"]):
        parser.error("the source checkout has changed source files")
    tree = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD^{tree}"], text=True).strip()
    with args.manifest.open(newline="", encoding="utf-8") as file:
        entries = [r for r in csv.DictReader(file) if r["partition"] in args.partition]
    if not 1 <= len(entries) <= 35:
        parser.error("select 1–35 pinned files")
    rows = []
    for row in entries:
        base = row["filename"]
        path = next((root / base for root in args.root if (root / base).is_file()), None)
        if path is None or sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"{base}: missing or not the pinned asset")
        try:
            result = audit(load_model(path))
        except (ValueError, RuntimeError) as error:
            result = dict(status="diagnostic_refused", reason=str(error))
        rows.append(dict(input=base, sha256=row["sha256"], **result))
        print(base, result.get("status"), flush=True)
    report = dict(scope="geometric opaque first hits only, no colors or geometry export",
                  source_tree=tree,
                  size_mm=65., pitch_mm=.8, weld_mm=WELD_MM, rows=rows)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    if args.csv:
        write_summary(args.csv, report)


if __name__ == "__main__":
    main()
