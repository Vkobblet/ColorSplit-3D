"""Cross-check matched flat and conical fit coupons in Bambu Studio."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path
import re

import numpy as np

from audit_curved_pocket_orientation import from_sliced
from audit_shallow_pocket_bambu import slice_host
from audit_shallow_pocket_paths import ARC_PAD_MM
from audit_tapered_carrier_bores import bore_witnesses
from audit_tapered_coupon_slices import bridge_counts


def run(bambu, presets, staged, output):
    output.mkdir(parents=True, exist_ok=False)
    with Path(__file__).with_name("tapered_fit_coupon_slice_results.csv").open(
        newline="", encoding="utf-8"
    ) as file:
        baseline = list(csv.DictReader(file))
    rows = []
    for ref in baseline:
        name, nozzle, support = ref["part"], float(ref["nozzle_mm"]), ref["supports"]
        support_on = support == "True"
        path = staged / (name + ".stl")
        digest = ref["supplied_input_sha256"]
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("fixture differs from the verified Orca coupon STL")
        target = output / f"{name}-{nozzle}-{support}"
        result = slice_host(bambu, presets, path, target, nozzle, supports=support_on,
                            exclude_bridges=False)
        row = dict(part=name, nozzle_mm=nozzle, supports=support_on, input_sha256=digest, **result)
        if result["status"] != "refused":
            if result["supplied_input_sha256"] != digest:
                raise ValueError("fixture changed during slicing")
            payload = (target / "plate_1.gcode").read_bytes()
            gcode = payload.decode("utf-8")
            if not re.search(r"^; use_relative_e_distances = 1$", gcode, re.M):
                raise ValueError("expected relative extrusion mode")
            row.update(bridge_counts(gcode), gcode_sha256=sha256(payload).hexdigest(),
                       orca_bridge_moves=int(ref["bridge_moves"]))
            arcs = {"model": [], "support": []}
            paths = from_sliced(target, path, np.eye(4), archive_name="A1.gcode.3mf", arc_sink=arcs)
            if not paths["model"].size:
                raise ValueError("expected registered model extrusion")
            row.update(support_arcs=len(arcs["support"]), support_lines=len(paths["support"]),
                       model_arcs=len(arcs["model"]))
            if name != "pin":
                row.update(bore_witnesses(paths, 0.), orca_support_peg_core_lines=ref["support_peg_core_lines"])
                for role, groups in arcs.items():
                    candidates = [bore_witnesses({role: group}, 0., pad=ARC_PAD_MM) for group in groups]
                    for zone in ("peg_core", "socket_core"):
                        key = f"{role}_{zone}"
                        row[key + "_possible_arcs"] = sum(x[key + "_lines"] > 0 for x in candidates)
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
