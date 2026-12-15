"""QA-only backtracking: do not trade a larger local loss for a global gain."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from audit_repair_projection import DIRECTIONS, _frame, _raster, largest_patch
from audit_voxel_inward_fit import fit, inward_targets
from audit_voxel_origin_phase import distal_span, rib_source
from colorsplit import engine
from colorsplit.io import load_model
from run import find_input, HERE

CASES = (("Avocado", .85), ("Corset", .60), ("SheenWoodLeatherSofa", .60),
         ("SheenWoodLeatherSofa", .85), ("rib-1", .85), ("rib-2", .60), ("rib-2", .85))
CAPS = (.50, .25, .125, .0625)
PHASES = ((0., 0.), (.5, .5))
RASTER_MM = .4
MAX_NEW_LOSS_MM2 = .64
MIN_DEPTH_GAIN = .02


def compare(source, host, fit_mesh, *, pitch=RASTER_MM, phases=PHASES):
    """Compare changes on one registered raster per phase/view, never pool phases."""
    meshes = (source, host, fit_mesh)
    vertices = np.concatenate([m.vertices for m in meshes])
    results = []
    for phase in phases:
        n, matched, p95 = 0, [0, 0], [[], []]
        newly_lost = recovered = 0
        peak = 0.
        for direction in DIRECTIONS:
            axes = _frame(direction)
            xy = (vertices @ axes)[:, :2]
            anchor = xy[:len(source.vertices)].min(axis=0)
            lo = np.floor((xy.min(axis=0) - anchor) / pitch - phase).astype(int)
            hi = np.ceil((xy.max(axis=0) - anchor) / pitch - phase).astype(int)
            grid = (anchor + (lo + .5 + phase) * pitch, tuple(np.maximum(1, hi - lo)))
            rasters = [_raster(mesh, axes, pitch, grid=grid) for mesh in meshes]
            src, before, after = (ids >= 0 for ids, _, _ in rasters)
            new = src & before & ~after
            regained = src & ~before & after
            n += int(src.sum())
            newly_lost += int(new.sum())
            recovered += int(regained.sum())
            peak = max(peak, largest_patch(new, grid[0], pitch)["largest_area_mm2"])
            for i, mask in enumerate((src & before, src & after), start=1):
                change = np.abs(rasters[0][1][mask] - rasters[i][1][mask])
                matched[i-1] += int(np.count_nonzero(change <= .5 + 1e-9))
                p95[i-1].append(change)
        values = [np.concatenate(d) for d in p95]
        results.append(dict(phase=list(phase), source_hits=n, before_hits=matched[0],
                            after_hits=matched[1], depth_gain=(matched[1]-matched[0])/n if n else None,
                            before_p95_mm=float(np.quantile(values[0], .95)) if len(values[0]) else None,
                            after_p95_mm=float(np.quantile(values[1], .95)) if len(values[1]) else None,
                            new_missing=newly_lost, recovered=recovered, largest_new_mm2=peak))
    return results


def gate(phases):
    if not phases or any(p["depth_gain"] is None or p["after_p95_mm"] is None or
                         p["before_p95_mm"] is None for p in phases):
        return "unmeasured"
    if max(p["largest_new_mm2"] for p in phases) > MAX_NEW_LOSS_MM2 + 1e-9:
        return "localized_silhouette_loss"
    if min(p["depth_gain"] for p in phases) < MIN_DEPTH_GAIN or any(
            p["after_p95_mm"] > p["before_p95_mm"] + 1e-6 for p in phases):
        return "insufficient_depth_improvement"
    return "diagnostic_pass"


def assess(source, pitch, rib):
    host, method = engine._prepared(source, engine.Config(repair=True, repair_pitch_mm=pitch))
    if method != "voxel_close_fill":
        return [dict(method=method, status="no_repaired_host")], None
    bad = int(np.count_nonzero(~np.isfinite(host.area_faces) | (host.area_faces <= 1e-9)))
    if bad:
        return [dict(method=method, status="degenerate_host", host_bad_faces=bad, cap_voxel=CAPS[0])], None
    normals, targets = inward_targets(source, host, pitch)
    trials, first_pass = [], None
    for cap in CAPS:
        candidate, row = fit(host, normals, targets, pitch * cap)
        row.update(method=method, cap_voxel=cap)
        if candidate is not None:
            phase_results = compare(source, host, candidate)
            row.update(status=gate(phase_results), phases=phase_results)
            if rib:
                row.update(rib_before_mm=distal_span(host), rib_after_mm=distal_span(candidate))
            if row["status"] == "diagnostic_pass" and first_pass is None:
                first_pass = cap
        trials.append(row)
        if row["status"] == "degenerate_host":
            break
    return trials, first_pass


def write_summary(results, path):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("asset", "sha256", "voxel_mm", "cap_voxel", "status", "chosen",
                         "depth_gain_phase0", "depth_gain_half", "largest_new_missing_mm2",
                         "new_missing_max", "rib_before_mm", "rib_after_mm"))
        for r in results:
            for t in r["trials"]:
                p = t.get("phases", [])
                cap = t.get("cap_voxel")
                vals = [p[0]["depth_gain"], p[1]["depth_gain"],
                        max(x["largest_new_mm2"] for x in p), max(x["new_missing"] for x in p)] if p else [""] * 4
                v = [r["asset"], r["sha256"], r["voxel_mm"], cap, t["status"],
                     cap is not None and r["first_pass"] == cap, *vals,
                     t.get("rib_before_mm"), t.get("rib_after_mm")]
                writer.writerow([f"{x:.6f}" if isinstance(x, float) else x for x in v])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    with (HERE / "inputs.csv").open(newline="", encoding="utf-8") as file:
        entries = {x["filename"]: x for x in csv.DictReader(file)}
    results = []
    for asset, pitch in CASES:
        rib = asset.startswith("rib-")
        if rib:
            source, digest = rib_source(int(asset[-1])), None
        else:
            entry = entries[f"objects-holdout__{asset}.glb"]
            src, digest = find_input(entry, args.output, [args.input_root], False), entry["sha256"]
            source = engine._normalize(load_model(src).mesh, 65)
        trials, selected = assess(source, pitch, rib)
        results.append(dict(asset=asset, voxel_mm=pitch, sha256=digest, trials=trials, first_pass=selected))
        print(asset, pitch, selected, [t["status"] for t in trials], flush=True)
        (args.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_summary(results, args.output / "summary.csv")


if __name__ == "__main__":
    main()
