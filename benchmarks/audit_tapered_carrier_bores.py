"""Measure registered Orca extrusion centerlines inside two blind bores."""

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re

import numpy as np

from audit_curved_pocket_orientation import from_sliced
from audit_shallow_inlay_slices import slice_part
from audit_tapered_carrier import EXT, GAP, PEG
from orca_slice_evidence import summarize
from support_socket_probe import enters_cylinder


def bore_witnesses(paths, bottom, *, pad=0.):
    """Use inscribed circles and a 0.05 mm inset, including along Z."""
    inset = .05
    spans = {
        "peg_core": (PEG * math.cos(math.pi / 48) - inset,
                     bottom + inset, bottom + EXT - inset),
        "socket_core": ((PEG + GAP) * math.cos(math.pi / 48) - inset,
                        bottom + inset, bottom + EXT + GAP - inset),
    }
    return {
        f"{role}_{label}_lines": sum(
            enters_cylinder(a, b, 0., 0., radius + pad, lo - pad, hi + pad) for a, b in lines
        )
        for role, lines in paths.items() for label, (radius, lo, hi) in spans.items()
    }


def print_body_sha(gcode):
    start = gcode.index(b"; CHANGE_LAYER")
    stop = gcode.index(b"; filament end gcode", start)
    return sha256(gcode[start:stop]).hexdigest()


def run(orca, presets, staged, baseline, output):
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for width in (2., 5.):
        case = staged / f"carrier-{width}"
        manifest = json.loads((case / "manifest.json").read_text(encoding="utf-8"))
        if manifest["status"] != "qa_staged_not_sliced" or manifest["width_mm"] != width:
            raise ValueError(f"{case}: invalid staged manifest")
        for part in ("red-carrier", "red-cap"):
            info, = (p for p in manifest["parts"] if p["name"] == part)
            stl = case / f"{part}.stl"
            if sha256(stl.read_bytes()).hexdigest() != info["sha256"]:
                raise ValueError(f"{stl}: staged input SHA differs")
            transform = np.asarray(info["bed_to_assembly"])
            bottom = 24. if part == "red-carrier" else 36. + width
            expected = np.eye(4)
            expected[2, 3] = bottom
            if not np.allclose(transform, expected):
                raise ValueError("unexpected staged bore orientation")
            for nozzle in (.2, .4):
                name = f"{width}-{part}-{nozzle}"
                for mode in ("off", "default", "exclude_bridge"):
                    target = baseline / name if mode == "off" else output / f"{name}-{mode}"
                    if mode != "off":
                        slice_part(orca, presets, stl, target, nozzle=nozzle, supports=True,
                                   exclude_bridges=(mode == "exclude_bridge"))
                    report = summarize(target, printer="Bambu Lab A1", nozzle=nozzle,
                                       support_enabled=(mode != "off"), input_stl=stl)
                    if report["supplied_input_sha256"] != info["sha256"]:
                        raise ValueError("input changed during slicing")
                    if report["status"] == "refused" or not report["monochrome_toolpath"]:
                        raise ValueError("could not verify standalone single-spool slice")
                    payload = (target / "plate_1.gcode").read_bytes()
                    gcode = payload.decode("utf-8")
                    if not re.search(rf"^; bridge_no_support = {int(mode == 'exclude_bridge')}$",
                                     gcode, re.M):
                        raise ValueError("unexpected bridge policy")
                    paths = from_sliced(target, stl, transform)
                    row = dict(belt_mm=width, part=part, nozzle_mm=nozzle, support_mode=mode,
                               slicer_version=report["version"], status=report["status"],
                               input_sha256=info["sha256"], gcode_sha256=report["gcode_sha256"],
                               print_body_sha256=print_body_sha(payload),
                               estimated_seconds=report["estimated_seconds"],
                               estimated_filament_g=report["estimated_filament_g"],
                               support_g=report["support_g"], support_lines=len(paths["support"]),
                               **bore_witnesses(paths, bottom))
                    print(row, flush=True)
                    rows.append(row)
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("orca", "presets", "staged", "baseline", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(*(getattr(args, name).resolve() for name in ("orca", "presets", "staged", "baseline", "output")))


if __name__ == "__main__":
    main()
