"""Measure the small painted collar on the two_tone_ledge fixture's exported 3MF."""

import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring
import numpy as np
import trimesh

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


def nearest_colors(points, pieces, epsilon=1e-6):
    distances = [
        trimesh.proximity.closest_point(mesh, np.asarray(points, dtype=float))[1]
        for mesh, _ in pieces
    ]
    first, second = distances
    return np.where(np.abs(first - second) <= epsilon, "",
                    np.where(first < second, pieces[0][1], pieces[1][1]))


def read_parts(bundle):
    with ZipFile(bundle) as outer, ZipFile(BytesIO(outer.read("assembly.3mf"))) as assembly:
        root = fromstring(assembly.read("3D/3dmodel.model"))
    resources = root.find(CORE + "resources")
    colors = [item.attrib["displaycolor"] for item in resources.findall(
        CORE + "basematerials/" + CORE + "base"
    )]
    parts = []
    for obj in resources.findall(CORE + "object"):
        geometry = obj.find(CORE + "mesh")
        vertices = [[float(v.attrib[k]) for k in ("x", "y", "z")]
                    for v in geometry.findall(CORE + "vertices/" + CORE + "vertex")]
        faces = [[int(f.attrib[k]) for k in ("v1", "v2", "v3")]
                 for f in geometry.findall(CORE + "triangles/" + CORE + "triangle")]
        parts.append((trimesh.Trimesh(vertices, faces, process=False),
                      colors[int(obj.attrib["pindex"])]))
    if len(parts) != 2 or not all(mesh.is_volume for mesh, _ in parts):
        raise ValueError("expected two positive assembled solids")
    return parts


def measure(bundle, collar_mm, inverted):
    if not 0 < collar_mm <= 5:
        raise ValueError("collar must be in (0, 5] mm")
    parts = read_parts(bundle)
    # Use the known wide side to identify the collar color, independent of palette order.
    expected = nearest_colors([(16, 0, 33 if inverted else 15)], parts)[0]
    opposite = [color for _, color in parts if color != expected]
    if not expected or len(opposite) != 1:
        raise ValueError("cannot identify the two distinct part colors")
    sides = [(12, 0), (-12, 0), (0, 9), (0, -9)]
    result = {}
    for region, factor, target in (("collar", -1, expected),
                                   ("adjacent", 1, opposite[0])):
        heights = [30 + (1 + factor * t) * collar_mm for t in (0.25, 0.5, 0.75)]
        if inverted:
            heights = [48 - z for z in heights]
        observed = nearest_colors([(*xy, z) for z in heights for xy in sides], parts)
        result[region] = {"matches": int(np.count_nonzero(observed == target)),
                          "samples": len(observed),
                          "ambiguous": int(np.count_nonzero(observed == ""))}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--collar-mm", type=float, required=True)
    parser.add_argument("--inverted", action="store_true")
    args = parser.parse_args()
    print(json.dumps(measure(args.bundle, args.collar_mm, args.inverted)))


if __name__ == "__main__":
    main()
