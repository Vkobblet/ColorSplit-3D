"""Slice each staged four-part tapered carrier separately on a standalone A1."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from audit_shallow_inlay_slices import slice_part


PARTS = ("blue-base", "red-carrier", "green-ring", "red-cap")


def run(orca, presets, staged, output):
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for width in (2.0, 5.0):
        case = staged / f"carrier-{width}"
        manifest = json.loads((case / "manifest.json").read_text(encoding="utf-8"))
        if (manifest["status"] != "qa_staged_not_sliced" or manifest["width_mm"] != width
                or tuple(part["name"] for part in manifest["parts"]) != PARTS):
            raise ValueError(f"{case}: invalid staged manifest")
        for part in manifest["parts"]:
            name = part["name"]
            source = case / f"{name}.stl"
            expected = part["sha256"]
            if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
                raise ValueError(f"{source}: staged input SHA differs before slicing")
            for nozzle in (0.2, 0.4):
                result = slice_part(orca, presets, source, output / f"{width}-{name}-{nozzle}",
                                    nozzle=nozzle, supports=False)
                if result["supplied_input_sha256"] != expected:
                    raise ValueError(f"{source}: staged input SHA changed during slicing")
                row = dict(belt_mm=width, part=name, rgb="/".join(map(str, part["color"])),
                           nozzle_mm=nozzle, supports=False, **result)
                row["warnings"] = json.dumps(row["warnings"], ensure_ascii=False)
                print(row, flush=True)
                rows.append(row)
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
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
