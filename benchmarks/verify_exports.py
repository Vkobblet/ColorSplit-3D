#!/usr/bin/env python3
"""Round-trip audit of exported STL and 3MF, independent of engine report."""
import argparse, io, json, re, zipfile
from pathlib import Path, PurePosixPath
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
import numpy as np
import trimesh as tr

NS={'c':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}

def mesh_stats(m):
    areas = m.area_faces
    return {'triangles':len(m.faces),'watertight':bool(m.is_watertight),
            'positive_volume':bool(m.is_volume), 'volume_mm3':round(float(m.volume),6),
            'shells':len(m.split(only_watertight=False)),
            'min_z_mm':round(float(m.bounds[0,2]),6),
            'positive_face_areas':bool(len(areas) and np.all(np.isfinite(areas) & (areas > 0)))}

def read_indexed_model(payload, object_count):
    """Read the direct indexed meshes written by the ColorSplit exporter."""
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as package:
            if package.testzip():
                raise ValueError("bad 3MF CRC")
            model = ET.fromstring(package.read("3D/3dmodel.model"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError, DefusedXmlException) as exc:
        raise ValueError(f"invalid 3MF package: {exc}") from exc

    items = model.findall("c:build/c:item", NS)
    objects = model.findall("c:resources/c:object", NS)
    build_ids = [item.get("objectid") for item in items]
    by_id = {obj.get("id"): obj for obj in objects}
    if (len(items) != object_count or len(objects) != object_count
            or None in by_id or len(set(build_ids)) != object_count or set(build_ids) != by_id.keys()):
        raise ValueError(f"expected {object_count} distinct indexed 3MF build objects")
    if model.get("unit") != "millimeter" or any("transform" in item.attrib for item in items):
        raise ValueError("expected millimeter 3MF meshes without build transforms")

    materials = {group.get("id"): [entry.get("displaycolor") for entry in group.findall("c:base", NS)]
                 for group in model.findall("c:resources/c:basematerials", NS)}
    meshes = {}
    colors = {}
    for object_id in build_ids:
        obj = by_id[object_id]
        name = obj.get("name")
        mesh = obj.find("c:mesh", NS)
        if not name or name in meshes or mesh is None:
            raise ValueError("expected unique named 3MF meshes")
        triangles = mesh.findall("c:triangles/c:triangle", NS)
        if any({"pid", "p1", "p2", "p3"} & face.attrib.keys() for face in triangles):
            raise ValueError(f"expected a single object-level color for {name}")
        try:
            index = int(obj.attrib["pindex"])
            palette = materials[obj.attrib["pid"]]
            if not 0 <= index < len(palette):
                raise ValueError("material index out of bounds")
            color = palette[index]
            if color is None or re.fullmatch(r"#[0-9A-Fa-f]{6}", color) is None:
                raise ValueError("invalid RGB color")
        except (KeyError, ValueError) as exc:
            raise ValueError(f"invalid 3MF color assignment in {name}") from exc
        colors[name] = color.upper()
        try:
            vertices = np.array([[float(v.attrib[axis]) for axis in ("x", "y", "z")]
                                 for v in mesh.findall("c:vertices/c:vertex", NS)])
            faces = np.array([[int(f.attrib[index]) for index in ("v1", "v2", "v3")]
                              for f in triangles])
        except (KeyError, ValueError) as exc:
            raise ValueError(f"invalid 3MF coordinates or indices in {name}") from exc
        if (not len(vertices) or not len(faces) or not np.all(np.isfinite(vertices))
                or faces.min() < 0 or faces.max() >= len(vertices)):
            raise ValueError(f"invalid 3MF geometry in {name}")
        meshes[name] = tr.Trimesh(vertices=vertices, faces=faces, process=False)
    return meshes, colors


def audit(bundle):
    with zipfile.ZipFile(bundle) as archive:
        if archive.testzip():
            raise ValueError("bad bundle CRC")
        members = [PurePosixPath(name) for name in archive.namelist()]
        part_files = [path for path in members if path.parent == PurePosixPath("print")
                      and path.suffix.lower() in {".stl", ".3mf"}]
        assembly, colors = read_indexed_model(archive.read("assembly.3mf"), 2)
        if len(part_files) != 2 or {path.stem for path in part_files} != assembly.keys():
            raise ValueError("expected one print file for each of the two named assembly parts")

        paths_by_name = {path.stem: path for path in part_files}
        print_parts = {}
        indexed_colors = {}
        coupons = {}
        for name in assembly:
            path = paths_by_name[name]
            payload = archive.read(str(path))
            if path.suffix.lower() == ".3mf":
                indexed, part_colors = read_indexed_model(payload, 1)
                if name not in indexed:
                    raise ValueError(f"indexed print object must be named {name}")
                mesh = indexed[name]
                indexed_colors[name] = part_colors[name]
            else:
                mesh = tr.load_mesh(io.BytesIO(payload), file_type="stl", process=True)
            print_parts[str(path)] = mesh_stats(mesh)

        for path in members:
            if path.parent == PurePosixPath("fit-coupon") and path.suffix.lower() == ".stl":
                mesh = tr.load_mesh(io.BytesIO(archive.read(str(path))), file_type="stl", process=True)
                coupons[str(path)] = mesh_stats(mesh)

    assembly_stats = [mesh_stats(mesh) for mesh in assembly.values()]
    overlap = None
    if all(is_closed_solid(stats) for stats in assembly_stats):
        overlap = abs(float(tr.boolean.intersection(list(assembly.values()), engine="manifold").volume))
    deltas = {}
    for name, mesh in assembly.items():
        filename = str(paths_by_name[name])
        deltas[filename] = round(abs(print_parts[filename]["volume_mm3"] - float(mesh.volume)), 6)
    stl_info = {filename: stats for filename, stats in print_parts.items() if filename.lower().endswith(".stl")}
    return {
        "print_parts": print_parts,
        "print_stl": stl_info | coupons,
        "assembly_colors": list(colors.values()),
        "assembly_colors_by_part": colors,
        "indexed_print_colors_by_part": indexed_colors,
        "assembly_units": "millimeter",
        "assembly_parts": assembly_stats,
        "assembled_overlap_volume_mm3": overlap,
        "print_assembly_volume_difference_mm3": deltas,
        "stl_3mf_volume_difference_mm3": [delta for name, delta in deltas.items() if name in stl_info],
        "verified": len(set(colors.values())) == 2
                    and all(colors[name] == color for name, color in indexed_colors.items())
                    and overlap is not None and overlap <= 1e-4
                    and all(delta <= .1 for delta in deltas.values())
                    and all(is_closed_solid(stats) for stats in [*print_parts.values(), *coupons.values()]),
        "limit": "Digital volume check after export; not proof of insertion path or physical fit.",
    }


def is_closed_solid(stats):
    return (stats["watertight"] and stats["positive_volume"]
            and stats["shells"] == 1 and stats["positive_face_areas"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Benchmark results directory or bundle ZIP with --bundle")
    parser.add_argument("--bundle", action="store_true", help="Audit one export and print its JSON report")
    args = parser.parse_args()
    if args.bundle:
        result = audit(args.path)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0 if result["verified"] else 1

    base = args.path
    j=json.loads((base/'results.json').read_text())
    rows=[]
    for item in j['results']:
        if item['status']!='exported':continue
        try:r=audit(base/item['bundle'])
        except (ValueError, RuntimeError, OSError, KeyError, zipfile.BadZipFile) as exc:r={'verified':False,'error':str(exc)}
        rows.append({'filename':item['filename'],'mode':item['mode'],**r})
    (base/'roundtrip-audit.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(f"Verified {sum(x['verified'] for x in rows)}/{len(rows)} exported bundles")
    return 0 if all(x['verified'] for x in rows) else 1

if __name__=='__main__':raise SystemExit(main())
