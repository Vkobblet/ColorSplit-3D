"""Audit distal thin-tab perimeter paths in an arranged Orca or Bambu A1 control slice."""
import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from colorsplit.a1_evidence import inspect_slice as inspect_bambu_slice
from orca_slice_evidence import summarize
from support_socket_probe import audit
from verify_exports import NS


def apply_3mf_transform(points, raw):
    if raw is None:
        return np.asarray(points, dtype=float)
    values = np.asarray(raw.split(), float)
    if len(values) != 12 or not np.isfinite(values).all():
        raise ValueError("invalid 3MF transform")
    rows = values.reshape((4, 3))
    return np.asarray(points) @ rows[:3] + rows[3]


def placed_points(archive, stl, points):
    """Match the single centered mesh in the slicer project and apply both transforms."""
    with ZipFile(archive) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        items = root.findall("c:build/c:item", NS)
        if len(items) != 1 or root.get("unit") != "millimeter":
            raise ValueError("expected one millimeter build item")
        item = items[0]
        obj = root.find(f'c:resources/c:object[@id="{item.get("objectid")}"]', NS)
        components = obj.findall("c:components/c:component", NS)
        if len(components) != 1:
            raise ValueError("expected one component")
        component = components[0]
        path = [v for k, v in component.attrib.items() if k.endswith("}path")]
        if len(path) != 1:
            raise ValueError("missing external slicer mesh")
        resource = ET.fromstring(z.read(path[0].lstrip("/")))
        child = resource.find(f'c:resources/c:object[@id="{component.get("objectid")}"]', NS)
        vox = np.asarray([[float(v.get(k)) for k in "xyz"]
                          for v in child.findall("c:mesh/c:vertices/c:vertex", NS)])
    center = stl.bounds.mean(axis=0)
    # Check all vertex coordinates (not only the bounding box) before assuming
    # the slicer stores the centered copy of this exact one-object STL.
    if len(vox) != len(stl.vertices):
        raise ValueError("STL and project mesh vertex counts differ")
    expected = stl.vertices - center
    if max(cKDTree(expected).query(vox)[0].max(),
           cKDTree(vox).query(expected)[0].max()) > .00002:
        raise ValueError("project mesh is not the centered supplied STL")
    local = apply_3mf_transform(np.asarray(points) - center, component.get("transform"))
    return apply_3mf_transform(local, item.get("transform"))


def perimeter_roles(lines, include_model_fill=False):
    walls = r"Inner wall|Outer wall|External perimeter|Perimeter"
    fill = (r"Gap infill|Internal solid infill|Sparse infill|Top surface|Bottom surface|"
            r"Bridge|Internal Bridge|Overhang wall|Floating vertical shell")
    roles = walls + '|' + fill if include_model_fill else walls
    for line in lines:
        if re.match(rf"^; (?:TYPE|FEATURE): (?:{roles})\s*$",
                    line, re.I):
            yield "; FEATURE: Support probe target\n"
        elif re.match(r"^; (?:TYPE|FEATURE):", line, re.I):
            yield "; FEATURE: Excluded from probe\n"
        else:
            yield line


def inspect(directory, stl_path, width, nozzle, generator, slicer="orca"):
    if slicer == "orca":
        result = summarize(directory, printer="Bambu Lab A1", nozzle=nozzle,
                           support_enabled=False, input_stl=stl_path)
        archive = directory / "a1.gcode.3mf"
    elif slicer == "bambu":
        result = inspect_bambu_slice(directory, nozzle=nozzle, source=stl_path)
        if result["supports_enabled"]:
            raise ValueError("unexpected Bambu supports")
        result["monochrome_toolpath"] = True  # inspect_bambu_slice rejects other plates.
        result["gcode_sha256"] = result["toolpath_sha256"]
        archive = directory / "A1.gcode.3mf"
    else:
        raise ValueError("unsupported slicer")
    if result["status"] == "refused":
        return result
    text = (directory / "plate_1.gcode").read_text(encoding="utf-8")
    if not re.search(rf"^; wall_generator = {re.escape(generator)}$", text, re.M):
        raise ValueError("unexpected wall generator")
    mesh = trimesh.load_mesh(stl_path)
    if not mesh.is_volume:
        raise ValueError("expected a closed base STL")
    xmax = mesh.bounds[1, 0]
    tab_x = xmax - 2
    probes = np.array([[tab_x, 0, 10], [tab_x, width * .45, 10],
                       [tab_x, -width * .45, 10], [tab_x, width * .60, 10],
                       [tab_x, -width * .60, 10], [xmax - 9.5, 0, 10]])
    if mesh.contains(probes).tolist() != [True, True, True, False, False, True]:
        raise ValueError("distal tab is not present at the expected width in the STL")
    tab, control = placed_points(archive, mesh,
                                 [probes[0], [xmax - 9.5, -7.9, 10]])
    start = text.index("; CHANGE_LAYER")
    end = text.index("; filament end gcode", start)
    # Parse the full prefix for modal state but mark wall roles only within the slice.
    prefix = text[:start].splitlines(keepends=True)
    layers = text[start:end].splitlines(keepends=True)
    def hits(gcode, point):
        details = audit(gcode, x=point[0], y=point[1], radius=1.,
                        low=point[2]-8., high=point[2]+10.)
        if details["status"] != "centerline_probe":
            raise ValueError("could not account for every relevant wall or fill move")
        return details["socket_linear_hits"] + details["socket_arc_hits"]

    gcode = [*prefix, *perimeter_roles(layers)]
    metrics = {"tab": hits(gcode, tab), "body_control": hits(gcode, control)}
    model_count = hits([*prefix, *perimeter_roles(layers, include_model_fill=True)], tab)
    if model_count < metrics["tab"]:
        raise ValueError("model path count is inconsistent")
    if not metrics["body_control"]:
        raise ValueError("body-wall probe did not see print extrusion")
    return dict(result, slicer=slicer, wall_generator=generator, nominal_width_mm=width,
                tab_present_in_stl=True, tab_wall_centerline_hits=metrics["tab"],
                body_wall_centerline_hits=metrics["body_control"],
                tab_wall_or_fill_centerline_hits=model_count,
                tab_probe_xy_mm=tab[:2].tolist(), probe_radius_mm=1.0,
                probe_z_mm=[float(tab[2]-8), float(tab[2]+10)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slice_directory", type=Path)
    parser.add_argument("stl", type=Path)
    parser.add_argument("--width", type=float, required=True)
    parser.add_argument("--nozzle", type=float, choices=(.2, .4), required=True)
    parser.add_argument("--generator", choices=("classic", "arachne"), required=True)
    parser.add_argument("--slicer", choices=("orca", "bambu"), default="orca")
    args = parser.parse_args()
    print(json.dumps(inspect(args.slice_directory, args.stl, args.width,
                             args.nozzle, args.generator, args.slicer), indent=2))


if __name__ == "__main__":
    main()
