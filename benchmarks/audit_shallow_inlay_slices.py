"""Measure standalone Orca A1 toolpaths for staged shallow inlay controls."""

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess

from orca_slice_evidence import summarize


def outer_wall_layers(gcode):
    """Count layers with outer-wall XY extrusion in the relative-E print body."""
    if not re.search(r"^; use_relative_e_distances = 1$", gcode, re.M):
        raise ValueError("expected relative extrusion distances")
    start = gcode.index("; CHANGE_LAYER")
    stop = gcode.index("; filament end gcode", start)
    layers = gcode[start:stop].split("; CHANGE_LAYER")[1:]
    total = 0
    for layer in layers:
        outer = False
        for line in layer.splitlines():
            if line.startswith("; FEATURE:"):
                outer = line.strip() == "; FEATURE: Outer wall"
            elif outer and re.match(r"^G1 ", line):
                move = line.split(";", 1)[0].split()[1:]
                e = next((v[1:] for v in move if v.startswith("E")), None)
                if e is not None and float(e) > 0 and any(v.startswith(("X","Y")) for v in move):
                    total += 1
                    break
    return total


def slice_part(binary, presets, staged, target, *, nozzle, supports, exclude_bridges=False):
    target.mkdir(parents=True, exist_ok=False)
    home = target / "home"
    home.mkdir()
    process = json.loads((presets / f"{nozzle}-process{'-off' if not supports else ''}.json").read_text())
    process.update(enable_arc_fitting="0", wall_generator="arachne")
    if exclude_bridges:
        process["bridge_no_support"] = "1"
    settings = target / "process.json"
    settings.write_text(json.dumps(process), encoding="utf-8")
    machine = presets / f"{nozzle}-machine.json"
    cmd = [str(binary), "--load-settings", f"{machine};{settings}", "--load-filaments",
           str(presets / f"{nozzle}-filament.json"), "--orient", "0", "--arrange", "1",
           "--slice", "0", "--export-statistics", "--outputdir", str(target),
           "--export-3mf", "a1.gcode.3mf", "--strict", str(staged)]
    with (target / "stdout.txt").open("w") as out, (target / "stderr.txt").open("w") as err:
        proc = subprocess.run(cmd, env=dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home)),
                              cwd=target, stdout=out, stderr=err, timeout=90, check=False)
    report = summarize(target, printer="Bambu Lab A1", nozzle=nozzle,
                       support_enabled=supports, input_stl=staged)
    if proc.returncode != 0 and report["status"] != "refused":
        raise ValueError("slicer command and saved report disagree")
    row = {k: v for k,v in report.items() if k in (
        "status","version","plate_warning","warnings","error","layers","monochrome_toolpath",
        "nominal_layer_mm","estimated_seconds","estimated_filament_g","support_g",
        "supplied_input_sha256","gcode_sha256")}
    if report["status"] != "refused":
        text = (target / "plate_1.gcode").read_text(encoding="utf-8")
        if not re.search(r"^; wall_generator = arachne$", text, re.M):
            raise ValueError("unexpected perimeter generator")
        row["outer_wall_layers"] = outer_wall_layers(text)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("orca", "presets", "staged", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    rows = []
    for case in ("both-shallow", "mixed"):
        meta = json.loads((args.staged / (case+".json")).read_text())
        if meta["status"] != "qa_staged":
            raise ValueError("fixture did not pass staging")
        for info in meta["parts"]:
            part = info["name"]
            for nozzle in (.2, .4):
                for supports in ((False, True) if part == "host" else (False,)):
                    source = (args.staged / case / (part+".stl")).resolve()
                    target = args.output / f"{case}-{part}-{nozzle}-{supports}"
                    row = dict(case=case, part=part, nozzle_mm=nozzle, supports=supports,
                               part_height_mm=round(info["dimensions_mm"][2], 6),
                               **slice_part(args.orca.resolve(), args.presets.resolve(), source,
                                            target, nozzle=nozzle, supports=supports))
                    if row["supplied_input_sha256"] != info["sha256"]:
                        raise ValueError("staged input SHA differs")
                    print(row, flush=True)
                    rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
