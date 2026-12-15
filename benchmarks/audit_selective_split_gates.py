"""Feed two connected selective repairs to the unchanged axial split gates."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np
import trimesh

from audit_selective_shell_repair import generate_parts
from audit_source_uv_variation import _phase_grid
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster

MODELS = ("materials-holdout__GlamVelvetSofa.glb", "objects-holdout__Avocado.glb")


def connected_candidate(source, config):
    parts, _ = generate_parts(source, config)
    if not parts or any(part is None for part in parts):
        return None, "qa_component_refusal"
    try:
        combined = engine._bool("union", *parts) if len(parts) > 1 else parts[0]
    except (ValueError, RuntimeError):
        return None, "qa_union_refusal"
    if not engine._one(combined):
        return None, "qa_union_not_connected"
    return combined, "qa_selective_union"


def raw_shape(source, candidate):
    totals = {}
    for label, src, dst, seed in (("raw_to_work", source, candidate, 8102),
                                  ("work_to_raw", candidate, source, 8103)):
        sample, _ = trimesh.sample.sample_surface(src, 2000, seed=seed)
        distances, _ = engine._closest(dst, sample)
        totals[label + "_p95_mm"] = float(np.quantile(distances, .95))
    return totals


def rgb_within24(rgb, palette):
    values = np.asarray(rgb, dtype=float)
    colors = np.asarray(palette, dtype=float)
    return np.min(np.sum((values[:, None] - colors[None, :]) ** 2, axis=2), axis=1) <= 24 ** 2


def palette_ceiling(model, source, palette):
    """Fixed-palette ceiling for supported UV hits, ignoring assembly and cut placement."""
    count = within = 0
    textured = np.zeros(len(source.faces), dtype=bool)
    for span in model.texture_spans:
        textured[span.start:span.end] = True
    cache = {}
    for direction in DIRECTIONS:
        frame = _frame(direction)
        grid = _phase_grid(source, frame, .4, (0., 0.))
        ids, _, _, bary = _raster(source, frame, .4, grid=grid, corner_weights=True)
        sampled = ids >= 0
        sampled[sampled] = textured[ids[sampled]]
        rgb = gather(model, ids[sampled], bary[sampled], cache)
        count += len(rgb)
        within += int(rgb_within24(rgb, palette).sum())
    return dict(raw_uv_hits=count, raw_uv_matches_any_palette=within,
                raw_uv_fixed_palette_ceiling=within/count if count else None)


def inspect(model, pitch):
    source = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    config = engine.Config(repair=True, repair_pitch_mm=pitch)
    baseline = engine._prepared(source, config)
    selective = connected_candidate(source, config)
    for label, (work, method) in (("whole", baseline), ("selective", selective)):
        def replace_preparation(raw, actual_config):
            # Reject if the real split ever calls preparation on a different frame.
            if (actual_config != config or not np.array_equal(raw.vertices, source.vertices)
                    or not np.array_equal(raw.faces, source.faces)):
                raise ValueError("split source and preflight frames disagree")
            return work, method
        with patch.object(engine, "_prepared", side_effect=replace_preparation) as hook:
            result = engine.split(model, config)
        if hook.call_count != 1:
            raise ValueError("split did not exercise the requested candidate")
        report = result.report
        row = dict(voxel_pitch_mm=pitch, strategy=label, preparation=method,
                   **{k: report.get(k) for k in (
                       "status", "reason", "shape_p95_mm", "shape_sample_max_mm", "threshold",
                       "palette", "one_color_baseline", "cut_candidates", "best_raw_score",
                       "attempted_cuts", "parts")})
        if work is not None:
            row.update(raw_shape(source, work))
        if row["palette"]:
            row.update(palette_ceiling(model, source, row["palette"]))
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, nargs="+", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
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
    with args.manifest.open(newline="", encoding="utf-8") as file:
        hashes = {r["filename"]: r["sha256"] for r in csv.DictReader(file)}
    rows = []
    for name in MODELS:
        path = next((root / name for root in args.root if (root / name).is_file()), None)
        if path is None or sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError(f"{name}: missing or not the pinned asset")
        model = load_model(path, capture_uv=True)
        for pitch in (.60, .85):
            for row in inspect(model, pitch):
                row["palette"] = json.dumps(row["palette"], separators=(",", ":"))
                rows.append(dict(input=name, sha256=hashes[name], source_tree=tree, **row))
                print(name, row, flush=True)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
