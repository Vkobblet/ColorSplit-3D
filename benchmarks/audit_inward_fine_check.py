"""Recheck previously selected inward fits, without choosing a new cap."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from audit_inward_backtrack import compare, gate
from audit_repair_projection import RASTER_PHASES
from audit_voxel_inward_fit import fit, inward_targets
from audit_voxel_origin_phase import rib_source
from colorsplit import engine
from colorsplit.io import load_model
from measure_isolevel_rib import DISTAL_X
from run import find_input, HERE

SPAN_LIMIT_MM = .12


def spans(mesh):
    values = []
    for dx in (-1., -.5, 0., .5, 1.):
        section = mesh.section(plane_origin=[DISTAL_X+dx, 0., 10.], plane_normal=[1., 0., 0.])
        values.append(float(np.ptp(section.vertices[:, 1]))
                      if section is not None and len(section.vertices) else None)
    return values


def span_check(reference, fitted):
    complete = len(reference) == len(fitted) == 5 and all(v is not None and np.isfinite(v)
                                                         and v > 0 for v in reference + fitted)
    peak = max(abs(a-b) for a,b in zip(reference, fitted)) if complete else None
    return dict(raw_span_mm=reference, fit_span_mm=fitted, max_span_error_mm=peak,
                span_status="unmeasured" if peak is None else
                "within_limit" if peak <= SPAN_LIMIT_MM + 1e-9 else "outside_limit")


def audit(raw, pitch, cap, rib):
    host, method = engine._prepared(raw, engine.Config(repair=True, repair_pitch_mm=pitch))
    if method != "voxel_close_fill":
        return dict(fit_status=method)
    normals, targets = inward_targets(raw, host, pitch)
    candidate, details = fit(host, normals, targets, pitch * cap)
    if candidate is None:
        return dict(fit_status=details["status"])
    phases = compare(raw, host, candidate, pitch=.2, phases=RASTER_PHASES)
    result = dict(fit_status="measured", fine_status=gate(phases), phases=phases)
    if rib:
        result.update(host_span_mm=spans(host), **span_check(spans(raw), spans(candidate)))
    return result


def write_summary(rows, path):
    with path.open("w", newline="", encoding="utf-8") as file:
        w = csv.writer(file, lineterminator="\n")
        w.writerow(("asset", "sha256", "voxel_mm", "prior_cap", "fit_status", "fine_status",
                    "phase_xy", "depth_gain", "before_p95_mm", "after_p95_mm", "new_missing",
                    "largest_new_missing_mm2", "max_span_error_mm", "span_status", "raw_spans_mm",
                    "host_spans_mm", "fit_spans_mm"))
        for r in rows:
            prefix = [r.get(k) for k in ("asset", "sha256", "voxel_mm", "cap", "fit_status", "fine_status")]
            for p in r.get("phases", [{}]):
                suffix = [r.get(k) for k in ("max_span_error_mm", "span_status")]
                suffix += [json.dumps(r[k]) if k in r else "" for k in ("raw_span_mm", "host_span_mm", "fit_span_mm")]
                vals = [str(p.get("phase", "")), *(p.get(k) for k in (
                        "depth_gain", "before_p95_mm", "after_p95_mm", "new_missing", "largest_new_mm2"))]
                w.writerow([f"{x:.6f}" if isinstance(x, float) else x for x in prefix + vals + suffix])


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
    with (HERE / "voxel_inward_backtrack_results.csv").open(newline="", encoding="utf-8") as file:
        selected = [x for x in csv.DictReader(file) if x["chosen"] == "True"]
    rows = []
    for row in selected:
        asset, pitch, cap = row["asset"], float(row["voxel_mm"]), float(row["cap_voxel"])
        rib = asset.startswith("rib-")
        if rib:
            source = rib_source(int(asset[-1]))
        else:
            entry = entries[f"objects-holdout__{asset}.glb"]
            if row["sha256"] != entry["sha256"]:
                raise ValueError(f"{asset}: prior source pin mismatch")
            src = find_input(entry, args.output, [args.input_root], False)
            source = engine._normalize(load_model(src).mesh, 65)
        result = dict(asset=asset, sha256=row["sha256"], voxel_mm=pitch, cap=cap,
                      **audit(source, pitch, cap, rib))
        rows.append(result)
        print(asset, result.get("fine_status"), result.get("span_status"), flush=True)
        (args.output / "results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    write_summary(rows, args.output / "summary.csv")


if __name__ == "__main__":
    main()
