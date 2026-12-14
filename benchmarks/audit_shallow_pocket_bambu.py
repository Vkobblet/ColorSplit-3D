"""Cross-check the shallow-pocket orientation finding in Bambu Studio."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
from zipfile import ZipFile

from audit_shallow_pocket_paths import inspect as inspect_paths
from colorsplit.a1_evidence import inspect_slice


def slice_host(app, presets, stl, output, nozzle, *, supports=True,
               exclude_bridges=None):
    output.mkdir(parents=True, exist_ok=False)
    home = output / "home"
    home.mkdir()
    suffix = "-02" if nozzle == .2 else ""
    process = json.loads((presets / f"process{suffix}.json").read_text())
    # Match the earlier Orca experiment's main toggles, not all profile rules.
    required = dict(enable_support=str(int(supports)), enable_arc_fitting="0",
                    wall_generator="arachne", support_type="normal(auto)",
                    support_threshold_angle="30")
    if exclude_bridges is not None:
        required["bridge_no_support"] = str(int(exclude_bridges))
    process.update(required)
    config = output / "process.json"
    config.write_text(json.dumps(process), encoding="utf-8")
    machine = presets / f"machine{suffix}.json"
    filament = presets / f"filament{suffix}.json"
    archive = output / "A1.gcode.3mf"
    with (output / "stdout.txt").open("w") as out, (output / "stderr.txt").open("w") as err:
        run = subprocess.run([str(app), "--datadir", str(home), "--load-settings",
                              f"{machine};{config}", "--load-filaments", str(filament),
                              "--orient", "0", "--arrange", "1", "--slice", "0", "--outputdir",
                              str(output), "--export-3mf", archive.name, str(stl)],
                             env=dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home)),
                             cwd=output, stdout=out, stderr=err, timeout=90, check=False)
    if run.returncode != 0:
        report = output / "result.json"
        error = json.loads(report.read_bytes()).get("error_string") if report.is_file() else ""
        return {"status": "refused", "error": error, "cli_return_code": run.returncode}
    result = inspect_slice(output, nozzle=nozzle, source=stl)
    with ZipFile(archive) as project:
        persisted = json.loads(project.read("Metadata/project_settings.config"))
        if any(str(persisted.get(k)) != v for k, v in required.items()):
            raise ValueError("sliced settings did not retain the requested comparison options")
        gcode = project.read("Metadata/plate_1.gcode")
    (output / "plate_1.gcode").write_bytes(gcode)
    return {k: result[k] for k in ("status", "version", "warning", "support_seconds",
                                    "estimated_seconds", "estimated_filament_g",
                                    "supplied_input_sha256")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("staged", "side-up", "bambu", "presets", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for case in ("both-shallow", "mixed"):
        for direction, staged, identifier in (
            ("original", args.staged.resolve(), case),
            ("side-up", args.side_up.resolve(), case + "-side-up"),
        ):
            for nozzle in (.2, .4):
                folders = args.output.resolve() / "sliced"
                target = folders / f"{identifier}-host-{nozzle}-True"
                settings = slice_host(args.bambu.resolve(), args.presets.resolve(),
                                      staged / identifier / "host.stl", target, nozzle)
                common = dict(orientation=direction, **settings)
                if settings["status"] == "refused":
                    rows.append(dict(case=identifier, nozzle_mm=nozzle, **common))
                else:
                    paths = list(inspect_paths(staged, folders, identifier, nozzle, True,
                                               may_have_no_support=True, archive_name="A1.gcode.3mf",
                                               allow_extrusion_arcs=True))
                    rows.extend(dict(**row, **common) for row in paths)
                print(identifier, nozzle, common, flush=True)
    names = list(dict.fromkeys(k for row in rows for k in row))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=names, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
