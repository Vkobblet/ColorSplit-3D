"""Audit host-pocket centerline clearance on staged synthetic UV trials."""

import argparse
import json
from pathlib import Path
import re

import numpy as np
import trimesh

from audit_thin_tab import perimeter_roles, placed_points
from orca_slice_evidence import summarize
from support_socket_probe import audit


def probe_interval(mesh, insert):
    """Use the highest center ray hit and an occupied lower control band."""
    center = insert.bounds.mean(axis=0)
    origin = np.array([center[0], center[1], mesh.bounds[1, 2]+1])
    hits = mesh.ray.intersects_location([origin], [[0, 0, -1]], multiple_hits=True)[0]
    if not len(hits):
        raise ValueError("pocket ray never intersects host")
    floor = float(hits[:, 2].max())
    entry = float(mesh.bounds[1, 2])
    if not floor < insert.bounds[0, 2] < entry or entry-floor > 2:
        raise ValueError("center ray does not show a shallow pocket below the insert")
    radius = float(min(insert.extents[:2])*.25)
    return center[:2], floor, entry, radius


def measure_bands(lines, floor, entry, control, radius, height):
    """Count in the upper pocket core and the lower positive control."""
    def hits(low, high):
        r = audit(lines, x=floor[0], y=floor[1], radius=radius, low=low, high=high)
        if r["status"] != "centerline_probe" or r["support_arc_moves"]:
            raise ValueError("unsupported G-code for the centerline probe")
        return r["socket_linear_hits"]

    return hits(floor[2]+height+.001, entry[2]+.001), hits(control[2]-.001, floor[2]+.001)


def inspect(directory, host, inserts, *, nozzle):
    directory = Path(directory)
    source = summarize(directory, printer="Bambu Lab A1", nozzle=nozzle,
                       support_enabled=False, input_stl=Path(host))
    if (source["status"] != "sliced_clean" or not source["strict_mode"] or
            not source["monochrome_toolpath"] or source["version"] != "2.5.3"):
        raise ValueError("expected a clean strict mono Orca 2.5.3 slice")
    mesh = trimesh.load_mesh(host)
    text = (directory / "plate_1.gcode").read_text(encoding="utf-8")
    if not re.search(r"^; wall_generator = arachne$", text, re.M):
        raise ValueError("expected Arachne")
    start = text.index("; CHANGE_LAYER")
    end = text.index("; filament end gcode", start)
    # Preserve the startup coordinate/extrusion modes without counting purge roles.
    prefix = ["; FEATURE: Excluded\n" if re.match(r"^; (?:TYPE|FEATURE):", line, re.I) else line
              for line in text[:start].splitlines(keepends=True)]
    layers = perimeter_roles(text[start:end].splitlines(keepends=True), include_model_fill=True)
    lines = [*prefix, "; FEATURE: Excluded\n", *layers]
    result = []
    thickness = source["nominal_layer_mm"]
    for path in inserts:
        xy, floor, entry, radius = probe_interval(mesh, trimesh.load_mesh(path))
        lo, hi, ctrl = placed_points(directory / "a1.gcode.3mf", mesh, [
            [*xy, floor], [*xy, entry], [*xy, floor-3*thickness]])
        if np.max(np.abs(lo[:2]-hi[:2])) > 1e-5 or abs((hi-lo)[2]-(entry-floor)) > 1e-5:
            raise ValueError("pocket vertical axis shifted or rotated in the sliced project")

        open_hits, floor_hits = measure_bands(lines, lo, hi, ctrl, radius, thickness)
        result.append(dict(insert=Path(path).name, floor_mm=floor, entry_mm=entry,
                           radius_mm=radius, nominal_layer_mm=thickness,
                           open_core_hits=open_hits, below_floor_control_hits=floor_hits,
                           floor_control_pass=floor_hits > 0))
    return dict(host_sha256=source["supplied_input_sha256"], gcode_sha256=source["gcode_sha256"],
                nozzle_mm=nozzle, pockets=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slice")
    parser.add_argument("host")
    parser.add_argument("inserts", nargs=2)
    parser.add_argument("--nozzle", type=float, required=True, choices=(.2, .4))
    args = parser.parse_args()
    print(json.dumps(inspect(args.slice, args.host, args.inserts, nozzle=args.nozzle)))
