"""Cross-check three authored socket controls and one insert in Bambu Studio."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh

from audit_authored_color_parts import EPS, exact_box_paths, separate_flat_colors
from audit_authored_color_slices import count_box_crossings
from audit_shallow_pocket_bambu import slice_host
from audit_shallow_pocket_paths import ARC_PAD_MM, lines_by_role
from audit_thin_tab import placed_points
from colorsplit.a1_evidence import inspect_slice
from colorsplit.io import load_model


CASES = ("open_025", "interfering", "enclosed_vented")


def toolpath_witness(folder, stl, restore, lo, hi, top):
    archive = folder / "A1.gcode.3mf"
    mesh = trimesh.load_mesh(stl)
    origin, *axes = placed_points(archive, mesh, np.vstack((np.zeros(3), np.eye(3))))
    rotation = (np.asarray(axes) - origin).T
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-6):
        raise ValueError("nonrigid plate arrangement")
    host_to_plate = np.eye(4)
    host_to_plate[:3, :3], host_to_plate[:3, 3] = rotation, origin
    transform = restore @ np.linalg.inv(host_to_plate)
    arcs = {key: [] for key in ("model", "support")}
    lines = lines_by_role((folder / "plate_1.gcode").read_text(encoding="utf-8"), arc_sink=arcs)
    if not lines["model"] or lines["support"] or arcs["support"]:
        raise ValueError("expected model paths without support")
    result = {}
    for role, segments in lines.items():
        def registered(moves):
            return trimesh.transform_points(np.asarray(moves).reshape(-1, 3),
                                             transform).reshape(-1, 2, 3)

        paths = registered(segments)
        chords = [registered(group) for group in arcs[role]]
        result[f"{role}_arcs"] = len(chords)
        for name, upper in (("insert", hi), ("upward_sweep", top)):
            result[f"{role}_nominal_{name}_hits"] = count_box_crossings(paths, lo, upper)
            result[f"{role}_arc_possible_{name}"] = sum(
                bool(count_box_crossings(group, lo, upper, pad=.02 - ARC_PAD_MM))
                for group in chords
            )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cases", "staged", "bambu", "presets", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    previous = Path(__file__).with_name("authored_color_orca_results.csv")
    with previous.open(newline="", encoding="utf-8") as file:
        baseline = {(r["case"], r["part"], float(r["nozzle_mm"])): r
                    for r in csv.DictReader(file)}
    rows = []
    for case in CASES:
        path = args.cases / (case + ".glb")
        source_sha = sha256(path.read_bytes()).hexdigest()
        if source_sha != baseline[case, "host", .2]["source_sha256"]:
            raise ValueError("authored GLB does not match the baseline")
        host, insert = separate_flat_colors(load_model(path))
        lo, hi = insert.bounds
        top = hi.copy()
        top[2] = host.bounds[1, 2] + .5
        blocked = exact_box_paths(host, insert)["+Z"] > EPS
        for role, mesh in (("host", host), ("insert", insert)):
            if role == "insert" and case != "open_025":
                continue
            stl = (args.staged / f"{case}-{role}.stl").resolve()
            input_sha = sha256(stl.read_bytes()).hexdigest()
            restore = np.eye(4)
            restore[2, 3] = mesh.bounds[0, 2]
            for nozzle in (.2, .4):
                if input_sha != baseline[case, role, nozzle]["supplied_input_sha256"]:
                    raise ValueError("Bambu did not receive the exact Orca STL")
                target = output / f"{case}-{role}-{nozzle}"
                sliced = slice_host(args.bambu.resolve(), args.presets.resolve(), stl,
                                    target, nozzle, supports=False)
                row = dict(case=case, part=role, nozzle_mm=nozzle, source_sha256=source_sha,
                           supplied_input_sha256=input_sha, original_axial_interference=blocked)
                if sliced["status"] == "refused":
                    row.update(sliced)
                else:
                    # Verify both the generated archive and the newly written G-code sidecar.
                    evidence = inspect_slice(target, nozzle=nozzle, source=stl)
                    if evidence["supports_enabled"] or evidence["support_seconds"]:
                        raise ValueError("Bambu unexpectedly emitted support")
                    row.update(evidence)
                    if role == "host":
                        row.update(toolpath_witness(target, stl, restore, lo, hi, top))
                    else:
                        placed_points(target / "A1.gcode.3mf", trimesh.load_mesh(stl),
                                      np.zeros((1, 3)))
                print(row, flush=True)
                rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
