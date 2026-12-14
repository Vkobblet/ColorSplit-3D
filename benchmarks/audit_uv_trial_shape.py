"""Measure the actual assembled UV diagnostic geometry without staging print parts."""

import argparse
import csv
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from audit_repair_projection import projected_delta
from audit_solid_union import shape_samples
from audit_uv_repair_pilot import ASSETS
from colorsplit import auto_inlays, engine
from colorsplit.io import load_model
from colorsplit.visible_color import analyze
from run import find_input, HERE


def measure_parts(source, parts):
    """Use the union boundary: contacting faces cancel, but clearance walls can remain."""
    if len(parts) != 3 or not all(engine._one(part) for part in parts):
        return {"status": "invalid_parts"}
    overlaps = [engine._intersect(parts[i], parts[j]) for i, j in ((0, 1), (0, 2), (1, 2))]
    record = {"overlaps_mm3": overlaps, "part_faces": [len(p.faces) for p in parts]}
    if max(overlaps) > 1e-5:
        return dict(record, status="positive_intersection")
    union = engine._bool("union", *parts)
    if not engine._positive(union):
        return dict(record, status="invalid_union")
    return dict(record, status="measured",
                projection=projected_delta(source, union, pitch=.4, depth_limit=.5, patches=True),
                surface=shape_samples(source, union, 2000))


def observe(source, *, size=65, bins=5, body_pitch=None):
    original = load_model(source, capture_uv=True)
    captured = []
    actual = auto_inlays.choose_two

    def audit(body, *args, **kwargs):
        result = actual(body, *args, **kwargs)
        captured.append((body, result[1]))
        return result

    with patch.object(auto_inlays, "choose_two", audit):
        report = analyze(original, size=size, pitch=.4, bins=bins, nozzle=.4,
                         body_pitch=body_pitch, sample_uv=True, auto_inlays=True)
    trial = report["inlay_trial"]
    if not trial["passed"] or len(captured) != 1:
        return {"status": "no_trial_parts", "reason": trial["reason"]}
    normalized = engine._normalize(original.mesh, size)
    body, parts = captured[0]
    return dict(measure_parts(normalized, parts), reason=trial["reason"],
                body_projection=projected_delta(normalized, body, pitch=.4, depth_limit=.5),
                extraction_orders=trial.get("extraction_orders", []))


def write_summary(results, destination):
    columns = ("asset", "voxel_mm", "source_sha256", "status", "orders", "max_overlap_mm3",
               "host_depth_match", "assembled_depth_match", "assembled_silhouette_iou",
               "raw_to_assembly_p95_mm", "assembly_to_raw_p95_mm",
               "largest_depth_advanced_mm2", "largest_depth_retreated_mm2")
    with Path(destination).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(columns)
        for result in results:
            prefix = [result[k] for k in ("asset", "pitch", "source_sha256", "status")]
            if result["status"] != "measured":
                writer.writerow(prefix + [""] * (len(columns) - len(prefix)))
                continue
            p, s = result["projection"], result["surface"]
            values = [max(result["overlaps_mm3"]), result["body_projection"]["source_depth_match"],
                      p["source_depth_match"], p["silhouette_iou"],
                      s["raw_source_to_union"]["p95_mm"], s["union_to_raw_source"]["p95_mm"]]
            values.extend(max(v["patches"][k]["largest_area_mm2"] for v in p["views"])
                          for k in ("depth_advanced", "depth_retreated"))
            writer.writerow(prefix + [len(result["extraction_orders"])] +
                            [f"{v:.6f}" if v is not None else "" for v in values])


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
    for asset, pitch in product(ASSETS, (.6, .85)):
        entry = entries[f"objects-holdout__{asset}.glb"]
        src = find_input(entry, args.output, [args.input_root], False)
        result = dict(asset=asset, pitch=pitch, source_sha256=entry["sha256"],
                      **observe(src, body_pitch=pitch))
        results.append(result)
        print(json.dumps({k: result[k] for k in ("asset", "pitch", "status", "reason", "surface")
                          if k in result}), flush=True)
        (args.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_summary(results, args.output / "summary.csv")


if __name__ == "__main__":
    main()
