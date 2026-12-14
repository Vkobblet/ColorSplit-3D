"""Audit G-code centerlines in registered shallow-inlay pocket cores.

This is a local diagnostic, not a bead-width model or a physical fit test.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np
import trimesh

from audit_thin_tab import placed_points
from audit_shallow_inlay_slices import slice_part
from support_socket_probe import _ROLE, _WORD, enters_cylinder

MODEL = {"inner wall", "outer wall", "bottom surface", "top surface",
         "bridge", "internal bridge", "internal solid infill", "sparse infill",
         "gap infill", "overhang wall", "floating vertical shell"}
OTHER = {"custom", "skirt", "brim", "skirt/brim", "wipe tower", "none"}
ARC_PAD_MM = .007


def arc_chords(start, end, words, *, clockwise):
    """Represent a relative-center G17 arc to within 0.007 mm of its chords."""
    if not {"I", "J"}.intersection(words) or {"R", "P", "K"}.intersection(words):
        raise ValueError("unsupported extrusion arc parameters")
    i, j = words.get("I", 0.), words.get("J", 0.)
    r = math.hypot(i, j)
    center = (start[0] + i, start[1] + j)
    u, v = end[0] - center[0], end[1] - center[1]
    if r < 1e-8 or abs(math.hypot(u, v) - r) > .005:
        raise ValueError("unsupported extrusion arc radial deviation")
    theta1, theta2 = math.atan2(-j, -i), math.atan2(v, u)
    sign = -1 if clockwise else 1
    sweep = (sign * (theta2 - theta1)) % math.tau
    if start[:2] == end[:2]:
        sweep = math.tau
    if sweep <= 1e-12:
        raise ValueError("ambiguous extrusion arc sweep")
    # r(1-cos(a/2)) <= r*a*a/8; select a for <= 0.002 mm sagitta.
    segments = math.ceil(sweep / min(math.pi / 4, math.sqrt(.016 / r)))
    if segments > 4096:
        raise ValueError("extrusion arc exceeds probe segment budget")
    points = [start]
    for k in range(1, segments):
        t = k / segments
        theta = theta1 + sign * sweep * t
        points.append((center[0] + r * math.cos(theta), center[1] + r * math.sin(theta),
                       start[2] + t * (end[2] - start[2])))
    points.append(end)
    return list(zip(points, points[1:]))


def lines_by_role(gcode, *, arc_sink=None):
    if not re.search(r"^; use_relative_e_distances = 1$", gcode, re.M):
        raise ValueError("relative extrusion setting is required")
    start = gcode.index("; CHANGE_LAYER")
    stop = gcode.index("; filament end gcode", start)
    # The print body is expected to start in absolute XYZ and relative E mode.
    for pattern, mode in ((r"^G9[01](?=[\s;]|$)", "G90"),
                          (r"^M8[23](?=[\s;]|$)", "M83")):
        modes = re.findall(pattern, gcode[:start], re.M)
        if not modes or modes[-1] != mode:
            raise ValueError(f"expected modal {mode} entering print body")
    plane, center_mode = "G17", "G91.1"
    for mode in re.findall(r"^G(?:17|18|19|90\.1|91\.1)(?=[\s;]|$)", gcode[:start], re.M):
        if mode in {"G17", "G18", "G19"}:
            plane = mode
        else:
            center_mode = mode
    by_role = {"support": [], "model": []}
    p = (np.nan, np.nan, np.nan)
    role = None
    for line in gcode[start:stop].splitlines():
        # Orca emits a new role only when it changes, even across layers.
        if tag := _ROLE.match(line):
            role = tag[1].strip().lower()
        command = line.partition(";")[0].strip().upper()
        if not command:
            continue
        op = command.split()[0]
        if op in {"G20", "G91", "M82", "G28"}:
            raise ValueError(f"unsupported motion or mode {op}")
        if op in {"G17", "G18", "G19"}:
            plane = op
        if op in {"G90.1", "G91.1"}:
            center_mode = op
        if op not in {"G0", "G1", "G2", "G3", "G92"}:
            continue
        values = {k: float(v) for k, v in _WORD.findall(command)}
        if op == "G92":
            if set(values).intersection("XYZ"):
                raise ValueError("unsupported XYZ reset")
            continue
        q = tuple(values.get(k, v) for k, v in zip("XYZ", p, strict=True))
        is_arc = op in {"G2", "G3"}
        # Bambu may arc-hop even when extrusion arc fitting is disabled.
        if values.get("E", 0) > 0 and (is_arc or p[:2] != q[:2]):
            if is_arc and (arc_sink is None or plane != "G17" or center_mode != "G91.1"):
                raise ValueError(f"unsupported extrusion arc {op}")
            if role in MODEL:
                kind = "model"
            elif role in {"support", "support interface", "support transition"}:
                kind = "support"
            elif role in OTHER:
                p = q
                continue
            else:
                raise ValueError(f"unexpected XY extrusion role {role!r}")
            if not np.isfinite([p, q]).all():
                raise ValueError("unknown print position")
            if is_arc:
                arc_sink[kind].append(arc_chords(p, q, values, clockwise=op == "G2"))
            else:
                by_role[kind].append((p, q))
        p = q
    return by_role


def probe(moves, plate_to_insert, height, radius=1.5, *, pad=0.):
    """Reuse the vertical finite-cylinder check in the insert's rigid frame."""
    coords = np.array(moves, dtype=float).reshape(-1, 2, 3)
    coords = trimesh.transform_points(coords.reshape(-1, 3),
                                     plate_to_insert).reshape(-1, 2, 3)
    return {
        label: sum(enters_cylinder(a, b, 0, 0, radius + pad, lo - pad, hi + pad)
                   for a, b in coords)
        for label, lo, hi in (("core", .06, height - .04),
                              ("below_floor", -.46, -.06))
    }


def inspect(staged, sliced, case, nozzle, support, *, may_have_no_support=False,
            archive_name="a1.gcode.3mf", allow_extrusion_arcs=False):
    meta = json.loads((staged / f"{case}.json").read_text())
    if meta["status"] != "qa_staged":
        raise ValueError("invalid test fixture")
    host, *inserts = meta["parts"]
    source = staged / case / "host.stl"
    folder = sliced / f"{case}-host-{nozzle}-{support}"
    gcode = (folder / "plate_1.gcode").read_bytes()
    with ZipFile(folder / archive_name) as archive:
        if archive.read("Metadata/plate_1.gcode") != gcode:
            raise ValueError("sidecar G-code differs from sliced project")
    if hashlib.sha256(source.read_bytes()).hexdigest() != host["sha256"]:
        raise ValueError("host SHA differs from fixture")
    arcs = {key: [] for key in ("model", "support")} if allow_extrusion_arcs else None
    moves = lines_by_role(gcode.decode("utf-8"), arc_sink=arcs)
    if not moves["model"] or (not may_have_no_support and bool(moves["support"]) != support):
        raise ValueError("missing model paths or inconsistent support control")
    stl = trimesh.load_mesh(source)
    origin, *axes = placed_points(folder / archive_name, stl,
                                  np.vstack((np.zeros(3), np.eye(3))))
    rotation = (np.asarray(axes) - origin).T
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-6):
        raise ValueError("nonrigid plate arrangement")
    host_to_plate = np.eye(4)
    host_to_plate[:3, :3], host_to_plate[:3, 3] = rotation, origin
    plate_to_world = np.asarray(host["bed_to_world"]) @ np.linalg.inv(host_to_plate)
    for insert in inserts:
        height = insert["dimensions_mm"][2]
        frame = np.linalg.inv(insert["bed_to_world"]) @ plate_to_world
        counts = {f"{role}_{region}": count for role, segments in moves.items()
                  for region, count in probe(segments, frame, height).items()}
        if arcs is not None:
            for role, grouped in arcs.items():
                observations = [probe(chords, frame, height, pad=ARC_PAD_MM) for chords in grouped]
                counts[f"{role}_arcs"] = len(observations)
                for region in ("core", "below_floor"):
                    counts[f"{role}_arc_possible_{region}"] = sum(bool(obs[region]) for obs in observations)
        yield dict(case=case, nozzle_mm=nozzle, supports=support,
                   part=insert["name"], depth_mm=round(height, 6),
                   model_moves=len(moves["model"]), support_moves=len(moves["support"]),
                   model_path_sha256=hashlib.sha256(np.asarray(moves["model"], dtype="<f8").tobytes()).hexdigest(),
                   gcode_sha256=hashlib.sha256(gcode).hexdigest(),
                   **counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("staged", "sliced", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--bridge-excluded-dir", type=Path)
    parser.add_argument("--orca", type=Path)
    parser.add_argument("--presets", type=Path)
    args = parser.parse_args()
    if args.bridge_excluded_dir and (not args.orca or not args.presets):
        parser.error("--orca and --presets are needed to reproduce bridge exclusion")
    cases = ("both-shallow", "mixed")
    nozzles = (.2, .4)
    rows = [dict(**row, bridge_excluded=False)
            for case in cases for nozzle in nozzles for support in (False, True)
            for row in inspect(args.staged, args.sliced, case, nozzle, support)]
    if args.bridge_excluded_dir:
        target = args.bridge_excluded_dir.resolve()
        for case in cases:
            for nozzle in nozzles:
                result = slice_part(
                    args.orca.resolve(), args.presets.resolve(),
                    (args.staged / case / "host.stl").resolve(),
                    target / f"{case}-host-{nozzle}-True",
                    nozzle=nozzle, supports=True, exclude_bridges=True)
                rows.extend(dict(**row, bridge_excluded=True,
                                 plate_warning=result["plate_warning"],
                                 support_g=result["support_g"])
                            for row in inspect(args.staged, target, case, nozzle, True,
                                               may_have_no_support=True))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(dict.fromkeys(k for row in rows for k in row)), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
