"""Measure geometry sensitivity to bounded voxel origin shifts, without export."""

import argparse
import csv
from itertools import product
import json
from pathlib import Path

import numpy as np

from audit_repair_projection import projected_delta
from colorsplit import engine
from colorsplit.io import load_model
from measure_isolevel_rib import DISTAL_X, control
from run import find_input, HERE

ASSETS = ("Avocado", "Corset")
PHASES = (0., .25, .5, .75)
PITCHES = (.6, .85)


def repair_registered(source, pitch, phase):
    """Shift the input before repair, and undo the shift before measuring it."""
    if phase not in PHASES or pitch not in PITCHES:
        raise ValueError("Unsupported diagnostic voxel phase or pitch")
    offset = np.full(3, phase * pitch)
    candidate, method = engine._prepared(source.copy().apply_translation(offset),
                                         engine.Config(repair=True, repair_pitch_mm=pitch))
    return (None if candidate is None else candidate.apply_translation(-offset)), method


def distal_span(mesh):
    section = mesh.section(plane_origin=[DISTAL_X, 0., 10.], plane_normal=[1., 0., 0.])
    if section is None or not len(section.vertices):
        return None
    return float(np.ptp(section.vertices[:, 1]))


def rib_source(width):
    raw = control(width, .50)
    # A fully buried extra shell forces the voxel path; it does not change opaque views.
    buried = engine.tr.creation.box(extents=[1, 1, 1]).apply_translation([3.5, 0, 10.])
    return engine.tr.util.concatenate([raw, buried])


def trial(source, pitch, phase, *, rib=False):
    candidate, method = repair_registered(source, pitch, phase)
    record = dict(method=method, rib_source_span_mm=distal_span(source) if rib else None)
    if candidate is None:
        return record
    projection = projected_delta(source, candidate, pitch=.4, depth_limit=.5, patches=True)
    return dict(record, source_depth_match=projection["source_depth_match"],
                silhouette_iou=projection["silhouette_iou"],
                common_depth_p95_mm=projection["common_depth_p95_mm"],
                missing_pixels=projection["missing"],
                largest_missing_mm2=max(v["patches"]["silhouette_missing"]["largest_area_mm2"]
                                        for v in projection["views"]),
                rib_repair_span_mm=distal_span(candidate) if rib else None)


def write_summary(results, path):
    columns = ("asset", "source_sha256", "voxel_mm", "phase_pitch_xyz_each", "method",
               "source_depth_match", "silhouette_iou", "common_depth_p95_mm", "missing_pixels",
               "largest_missing_mm2", "rib_source_span_mm", "rib_repair_span_mm")
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        for result in results:
            writer.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in result.items()})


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

    def inputs():
        for asset in ASSETS:
            entry = entries[f"objects-holdout__{asset}.glb"]
            src = find_input(entry, args.output, [args.input_root], False)
            yield asset, entry["sha256"], engine._normalize(load_model(src).mesh, 65), False
        for width in (1, 2, 3):
            yield f"rib-{width}", None, rib_source(width), True

    results = []
    for asset, digest, source, rib in inputs():
        for pitch, phase in product(PITCHES, PHASES):
            record = dict(asset=asset, source_sha256=digest, voxel_mm=pitch, phase_pitch_xyz_each=phase,
                          **trial(source, pitch, phase, rib=rib))
            results.append(record)
            print(json.dumps(record), flush=True)
            (args.output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_summary(results, args.output / "summary.csv")


if __name__ == "__main__":
    main()
