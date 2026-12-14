"""Cross-check matched tapered joint bores with Bambu Studio on the A1."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from audit_curved_pocket_orientation import from_sliced
from audit_shallow_pocket_bambu import slice_host
from audit_shallow_pocket_paths import ARC_PAD_MM
from audit_tapered_carrier_bores import bore_witnesses, print_body_sha


def run(bambu, presets, staged, output):
    output.mkdir(parents=True, exist_ok=False)
    with Path(__file__).with_name("tapered_carrier_bore_results.csv").open(
        newline="", encoding="utf-8"
    ) as file:
        baseline = {(float(r["belt_mm"]), r["part"], float(r["nozzle_mm"]), r["support_mode"]): r
                    for r in csv.DictReader(file)}
    rows = []
    for (width, part, nozzle, mode), ref in baseline.items():
        case = staged / f"carrier-{width}"
        manifest = json.loads((case / "manifest.json").read_text(encoding="utf-8"))
        if manifest["status"] != "qa_staged_not_sliced" or manifest["width_mm"] != width:
            raise ValueError(f"{case}: invalid staged manifest")
        info, = (p for p in manifest["parts"] if p["name"] == part)
        stl = case / f"{part}.stl"
        wanted = ref["input_sha256"]
        if wanted != info["sha256"] or sha256(stl.read_bytes()).hexdigest() != wanted:
            raise ValueError("Bambu did not receive the exact Orca STL")
        bottom = 24. if part == "red-carrier" else 36. + width
        transform = np.asarray(info["bed_to_assembly"])
        expected = np.eye(4)
        expected[2, 3] = bottom
        if not np.allclose(transform, expected):
            raise ValueError("unexpected staged bore orientation")
        target = output / f"{width}-{part}-{nozzle}-{mode}"
        result = slice_host(bambu, presets, stl, target, nozzle, supports=(mode != "off"),
                            exclude_bridges=(mode == "exclude_bridge"))
        row = dict(belt_mm=width, part=part, nozzle_mm=nozzle, support_mode=mode,
                   input_sha256=wanted, **result)
        if result["status"] != "refused":
            if result["supplied_input_sha256"] != wanted:
                raise ValueError("Bambu input changed during slicing")
            arcs = {"model": [], "support": []}
            paths = from_sliced(target, stl, transform, archive_name="A1.gcode.3mf", arc_sink=arcs)
            if not paths["model"].size:
                raise ValueError("expected registered model extrusion")
            row.update(bore_witnesses(paths, bottom))
            for role, groups in arcs.items():
                row[f"{role}_arcs"] = len(groups)
                for zone in ("peg_core", "socket_core"):
                    key = f"{role}_{zone}_lines"
                    row[f"{role}_{zone}_possible_arcs"] = sum(
                        bore_witnesses({role: group}, bottom, pad=ARC_PAD_MM)[key] > 0
                        for group in groups
                    )
            payload = (target / "plate_1.gcode").read_bytes()
            row.update(gcode_sha256=sha256(payload).hexdigest(),
                       print_body_sha256=print_body_sha(payload),
                       support_lines=len(paths["support"]),
                       orca_support_peg_core_lines=int(ref["support_peg_core_lines"]))
        print(row, flush=True)
        rows.append(row)
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bambu", "presets", "staged", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(*(getattr(args, name).resolve() for name in ("bambu", "presets", "staged", "output")))


if __name__ == "__main__":
    main()
