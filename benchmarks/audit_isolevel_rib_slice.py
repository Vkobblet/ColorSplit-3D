"""Audit Orca A1 extrusion near the registered distal synthetic rib."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

import trimesh as tr

from audit_thin_tab import perimeter_roles, placed_points
from measure_isolevel_rib import DISTAL_X
from orca_slice_evidence import summarize
from support_socket_probe import audit


def inspect(directory, stl, nozzle):
    report = summarize(directory, printer="Bambu Lab A1", nozzle=nozzle,
                       support_enabled=False, input_stl=stl)
    if report["status"] not in {"sliced_clean", "sliced_with_warning"}:
        return report
    mesh = tr.load_mesh(stl)
    candidates = [[DISTAL_X, 0, 10.], [mesh.bounds[0, 0]+.22, 0, 10.]]
    if not mesh.is_volume or not mesh.contains(candidates).all():
        raise ValueError("expected solid with separate rib and body probes")
    distal, body = placed_points(directory / "a1.gcode.3mf", mesh, candidates)
    text = (directory / "plate_1.gcode").read_text(encoding="utf-8")
    if not re.search(r"^; wall_generator = arachne$", text, re.M):
        raise ValueError("expected Arachne")
    start = text.index("; CHANGE_LAYER")
    end = text.index("; filament end gcode", start)
    prefix = text[:start].splitlines(keepends=True)
    layers = text[start:end].splitlines(keepends=True)
    recognized = [*prefix, *perimeter_roles(layers, include_model_fill=True)]
    def hits(point):
        result = audit(recognized, x=point[0], y=point[1], radius=.8,
                       low=point[2]-6., high=point[2]+6.)
        if result["status"] != "centerline_probe":
            raise ValueError("incomplete path accounting")
        return result["socket_linear_hits"] + result["socket_arc_hits"]
    body_hits = hits(body)
    if not body_hits:
        raise ValueError("body probe did not see extrusion")
    return dict(report, generator="arachne", distal_path_hits=hits(distal),
                body_path_hits=body_hits, probe_radius_mm=.8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("stl", type=Path)
    parser.add_argument("--nozzle", type=float, required=True, choices=(.2, .4))
    args = parser.parse_args()
    print(json.dumps(inspect(args.directory, args.stl, args.nozzle), indent=2))


if __name__ == "__main__":
    main()
