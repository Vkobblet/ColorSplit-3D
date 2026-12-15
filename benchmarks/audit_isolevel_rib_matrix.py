"""Re-audit the width-controlled Orca A1 rib matrix; never print or reslice."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

from audit_isolevel_rib_slice import inspect
from audit_rib_projection_resolution import load_control


def require_verified(report, digest):
    if (report.get("supplied_input_sha256") != digest
            or report.get("status") != "sliced_clean"
            or report.get("strict_mode") is not True
            or report.get("monochrome_toolpath") is not True
            or report.get("version") != "2.5.3"
            or report.get("support_g") != 0
            or not report.get("body_path_hits")):
        raise ValueError("unverified clean strict Orca 2.5.3 plate or failed body control")


def rows(stl_dir, previous_dir, new_dir, previous_json):
    refs = {(r["rib_occupied_voxels"], r["occupancy"]): r
            for r in previous_json["results"]}
    old_slices = {(r["supplied_input_sha256"], r["nozzle_mm"]): r
                  for r in previous_json["slices"]}
    for w in (1, 2, 3):
        for v in (50, 65, 80, 90):
            stl = stl_dir / f"r{w}-{v}.stl"
            _, data = load_control(stl)
            ref = refs[w, v/100]
            digest = data["stl_sha256"]
            if (digest != ref["stl_sha256"] or data["distal_width_mm"] != ref["cross_section_width_mm"]):
                raise ValueError(f"{stl.name}: calibration pin mismatch")
            for n in (.2, .4):
                old = old_slices.get((digest, n))
                if old:
                    folder = previous_dir / f"{n}-{v}"
                else:
                    folder = new_dir / f"n{n}-r{w}-{v}"
                process_code = int((folder / "exit.txt").read_text())
                if process_code != 0:
                    raise ValueError(f"{folder.name}: slicer did not exit successfully")
                report = inspect(folder, stl, n)
                require_verified(report, digest)
                if old and any(report[k] != old[k] for k in (
                        "gcode_sha256", "distal_path_hits", "body_path_hits")):
                    raise ValueError(f"{folder.name}: earlier evidence changed")
                yield dict(rib_voxels=w, occupancy=v/100, distal_width_mm=data["distal_width_mm"],
                           nozzle_mm=n, source="prior_reaudited" if old else "new_slice",
                           distal_path_hits=report["distal_path_hits"], body_path_hits=report["body_path_hits"],
                           estimated_seconds=report["estimated_seconds"],
                           estimated_filament_g=report["estimated_filament_g"],
                           stl_sha256=digest, gcode_sha256=report["gcode_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stl_dir", type=Path)
    parser.add_argument("prior_slice_dir", type=Path)
    parser.add_argument("new_slice_dir", type=Path)
    args = parser.parse_args()
    evidence = json.loads(Path(__file__).with_name("voxel_rib_slicer_results.json").read_text())
    out = list(rows(args.stl_dir, args.prior_slice_dir, args.new_slice_dir, evidence))
    writer = csv.DictWriter(sys.stdout, out[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(out)


if __name__ == "__main__":
    main()
