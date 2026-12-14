"""Compare flat and cone-roof coupon toolpaths with the same nominal gap."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np

from audit_curved_pocket_orientation import from_sliced
from audit_shallow_inlay_slices import slice_part
from audit_tapered_carrier_bores import bore_witnesses


def bridge_counts(payload):
    start = payload.index("; CHANGE_LAYER")
    stop = payload.index("; filament end gcode", start)
    body = payload[start:stop]
    role, layer = None, 0
    counts = {"Bridge": 0, "Internal Bridge": 0}
    layers = {key: set() for key in counts}
    for line in body.splitlines():
        if line == "; CHANGE_LAYER":
            layer += 1
        elif line.startswith("; FEATURE:"):
            role = line.partition(":")[2].strip()
        elif role in counts and line.startswith("G1 "):
            words = line.partition(";")[0].split()[1:]
            e = next((float(w[1:]) for w in words if w.startswith("E")), 0.)
            if e > 0 and any(w.startswith(("X", "Y")) for w in words):
                counts[role] += 1
                layers[role].add(layer)
    return {
        label: value for role, count in counts.items()
        for label, value in ((role.lower().replace(" ", "_") + "_moves", count),
                             (role.lower().replace(" ", "_") + "_layers", len(layers[role])))
    }


def run(orca, presets, staged, output):
    output.mkdir(parents=True, exist_ok=False)
    m = json.loads((staged / "manifest.json").read_text(encoding="utf-8"))
    fixtures = {"pin": m["pin"]["sha256"]}
    for name in ("socket-flat-0.25", "socket-cone45-0.25"):
        row, = (r for r in m["sockets"] if r["name"] == name)
        fixtures[name] = row["socket_sha256"]
    rows = []
    for name, digest in fixtures.items():
        path = staged / (name + ".stl")
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("fixture differs from the verified coupon STL")
        for nozzle in (.2, .4):
            for supports in ((False,) if name == "pin" else (False, True)):
                target = output / f"{name}-{nozzle}-{supports}"
                result = slice_part(orca, presets, path, target, nozzle=nozzle, supports=supports)
                if result["supplied_input_sha256"] != digest or result["status"] == "refused":
                    raise ValueError("slice does not match the reviewed coupon")
                gcode = (target / "plate_1.gcode").read_text(encoding="utf-8")
                if not re.search(r"^; use_relative_e_distances = 1$", gcode, re.M):
                    raise ValueError("expected relative extrusion mode")
                row = dict(part=name, nozzle_mm=nozzle, supports=supports,
                           **result, **bridge_counts(gcode))
                if name != "pin":
                    paths = from_sliced(target, path, np.eye(4))
                    row.update(bore_witnesses(paths, 0.))
                row["warnings"] = json.dumps(row["warnings"], ensure_ascii=False)
                print(row, flush=True)
                rows.append(row)
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        keys = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("orca", "presets", "staged", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    run(*(getattr(args, name).resolve() for name in ("orca", "presets", "staged", "output")))


if __name__ == "__main__":
    main()
