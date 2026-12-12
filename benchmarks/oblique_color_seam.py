"""Generate and inspect a closed box with one known sloped color boundary."""

import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from measure_ledge_collar import nearest_colors, read_parts


def fixture(angle_degrees):
    slope = np.tan(np.deg2rad(angle_degrees))
    square = [(-12, -9), (12, -9), (12, 9), (-12, 9)]
    vertices = np.array(
        [(x, y, z) for ring in (
            [(x, y, 0) for x, y in square],
            [(x, y, 24 + y * slope) for x, y in square],
            [(x, y, 48) for x, y in square],
        ) for x, y, z in ring], dtype=float,
    )
    low, high = [[0, 2, 1], [0, 3, 2]], [[8, 9, 10], [8, 10, 11]]
    for layer, faces in enumerate((low, high)):
        for edge in range(4):
            a = 4 * layer + edge
            b = 4 * layer + (edge + 1) % 4
            faces += [[a, b, b + 4], [a, b + 4, a + 4]]
    solid = trimesh.Trimesh(vertices, low + high, process=False)
    if not solid.is_volume:
        raise ValueError("fixture must be one closed positive volume")
    gltf_xyz = vertices[:, [0, 2, 1]] / 1000
    gltf_xyz[:, 2] *= -1
    scene = trimesh.Scene()
    for faces, rgba in zip((low, high), ([235, 47, 64, 255], [35, 92, 235, 255])):
        part = trimesh.Trimesh(gltf_xyz, faces, process=False)
        material = trimesh.visual.material.PBRMaterial(baseColorFactor=rgba)
        part.visual = trimesh.visual.TextureVisuals(material=material)
        scene.add_geometry(part)
    return scene


def measure(bundle, angle_degrees):
    slope = np.tan(np.deg2rad(angle_degrees))
    parts = read_parts(bundle)
    colors = nearest_colors([(12, 0, 8), (12, 0, 40)], parts)
    if not all(colors) or colors[0] == colors[1]:
        raise ValueError("expected distinct low and high colors")
    perimeter = [(x, y) for x in (-12, 12) for y in (-7.5, -4.5, 0, 4.5, 7.5)]
    perimeter.extend((x, y) for y in (-9, 9) for x in (-8, 0, 8))
    points, targets = [], []
    for side, dz in enumerate((-0.5, 0.5)):
        points.extend((x, y, 24 + y * slope + dz) for x, y in perimeter)
        targets.extend([colors[side]] * len(perimeter))
    measured = nearest_colors(points, parts)
    return {"matches": int(np.count_nonzero(measured == targets)),
            "samples": len(targets), "ambiguous": int(np.count_nonzero(measured == ""))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="GLB to generate, or ZIP bundle to measure")
    parser.add_argument("--angle", type=float, required=True)
    parser.add_argument("--measure", action="store_true")
    args = parser.parse_args()
    if not -45 <= args.angle <= 45:
        parser.error("--angle must be between −45 and +45 degrees")
    if args.measure:
        print(json.dumps(measure(args.file, args.angle)))
    else:
        args.file.write_bytes(fixture(args.angle).export(file_type="glb"))


if __name__ == "__main__":
    main()
