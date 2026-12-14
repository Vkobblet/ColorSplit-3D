"""Measure local shell repair versus a whole-model voxel repair baseline."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
import trimesh

from audit_repair_projection import projected_delta
from audit_visible_shells import shell_labels, shell_properties
from colorsplit import engine
from colorsplit.io import load_model

MODELS = ("materials-holdout__BoomBox.glb", "materials-holdout__GlamVelvetSofa.glb",
          "objects-holdout__Avocado.glb")


def shell_mesh(faces, vertices, index):
    unique, ind = np.unique(faces[index], return_inverse=True)
    return trimesh.Trimesh(vertices[unique], ind.reshape(-1, 3), process=False)


def generate_parts(source, config):
    """Do not drop any open, small, or hidden component from a complete result."""
    _, faces, vertices, order, offsets = shell_labels(source)
    if len(offsets) - 1 > 24 or len(faces) > 40_000:
        return [], [dict(state="trial_limit", method="refused")]
    props, solids = shell_properties(faces, vertices, order, offsets)
    closed_candidate, notes = [], []
    for i, record in enumerate(props):
        part = solids.get(i)
        if part is not None:
            # Validate but keep the original closed surface, not the Boolean round trip.
            try:
                valid = engine._one(engine._bool("union", part, part))
            except (ValueError, RuntimeError):
                valid = False
            if not valid:
                part = None
            method = "preserved_closed" if valid else "closed_backend_refused"
        else:
            local = shell_mesh(faces, vertices, order[offsets[i]:offsets[i+1]])
            if local.is_watertight:
                method = "closed_nonpositive_refused"
            elif len(local.faces) < 4:
                method = "too_few_faces_refused"
            else:
                try:
                    part, method = engine._prepared(local, config)
                except (ValueError, RuntimeError, IndexError):
                    method = "local_repair_error"
        closed_candidate.append(part)
        notes.append(dict(**record, method=method))
    return closed_candidate, notes


def _metrics(source, candidate):
    return [dict(phase=list(phase), **projected_delta(source, candidate, pitch=.4, phase=phase))
            for phase in ((0., 0.), (.5, .5))]


def evaluate(model, pitch):
    source = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    config = engine.Config(repair=True, repair_pitch_mm=pitch)
    baseline, base_method = engine._prepared(source, config)
    parts, notes = generate_parts(source, config)
    accepted = [part for part in parts if part is not None]
    row = dict(voxel_pitch_mm=pitch, part_methods=notes, source_shells=len(notes),
               preserved=sum(n["method"] == "preserved_closed" for n in notes),
               preserved_raw_faces=sum(n["faces"] for n in notes if n["method"] == "preserved_closed"),
               parts_validated=len(accepted), baseline_method=base_method)
    row["baseline_projection"] = _metrics(source, baseline) if baseline is not None else None
    if not parts or not all(p is not None for p in parts):
        return dict(**row, status="component_refusal", selective_projection=None)
    try:
        combined = engine._bool("union", *accepted) if len(accepted) > 1 else accepted[0]
    except (ValueError, RuntimeError):
        return dict(**row, status="union_failed", selective_projection=None)
    if not combined.is_volume:
        return dict(**row, status="union_not_positive", selective_projection=None)
    count = len(combined.split(only_watertight=False, repair=False))
    return dict(**row, status="diagnostic_union", union_components=count,
                selective_projection=_metrics(source, combined))


def write_summary(path, rows):
    results = []
    for r in rows:
        row = {k: v for k, v in r.items() if not isinstance(v, (list, dict))}
        row.pop("selective_projection", None)
        row.pop("baseline_projection", None)
        row["component_methods"] = "; ".join(
            f"{method}={sum(p['method'] == method for p in r['part_methods'])}"
            for method in sorted({p["method"] for p in r["part_methods"]}))
        for variant in ("baseline", "selective"):
            for idx, details in enumerate(r[f"{variant}_projection"] or []):
                row.update({f"{variant}_phase{idx}_{key}": details[key]
                            for key in ("source_depth_match", "common_depth_p95_mm", "missing", "extra")})
        results.append(row)
    keys = list(dict.fromkeys(k for row in results for k in row))
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, nargs="+", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    checkout = args.source_tree.resolve()
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src"):
        parser.error("point PYTHONPATH to the target checkout's src")
    if subprocess.check_output(["git", "-C", str(checkout), "status", "--porcelain", "--", "src"]):
        parser.error("target checkout has modified source files")
    tree = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD^{tree}"], text=True).strip()
    with args.manifest.open(newline="", encoding="utf-8") as file:
        hashes = {r["filename"]: r["sha256"] for r in csv.DictReader(file)}
    rows = []
    for name in MODELS:
        path = next((root / name for root in args.root if (root / name).is_file()), None)
        if path is None or sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"{name}: missing or not the pinned asset")
        model = load_model(path)
        for pitch in (.60, .85):
            row = dict(input=name, sha256=hashes[name], **evaluate(model, pitch))
            rows.append(row)
            print(name, pitch, row["status"], row.get("union_components"), flush=True)
    args.output.write_text(json.dumps(dict(source_tree=tree, rows=rows), indent=2,
                                      allow_nan=False) + "\n", encoding="utf-8")
    if args.csv:
        write_summary(args.csv, rows)


if __name__ == "__main__":
    main()
