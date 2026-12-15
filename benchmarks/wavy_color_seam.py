"""Generate an original smooth-sided cylinder with a two-color, nonplanar seam."""
import argparse
from pathlib import Path

import numpy as np
import trimesh


def fixture(amplitude_mm):
    if not 0 <= amplitude_mm <= 6:
        raise ValueError("amplitude must be between 0 and 6 mm")
    count = 48
    theta = np.arange(count) * (2 * np.pi / count)
    xy = np.column_stack((12 * np.cos(theta), 12 * np.sin(theta)))
    z_seam = 24 + amplitude_mm * np.cos(3 * theta)
    vertices = np.vstack((
        np.column_stack((xy, np.zeros(count))),
        np.column_stack((xy, z_seam)),
        np.column_stack((xy, np.full(count, 48))),
        [[0, 0, 0], [0, 0, 48]],
    ))
    low, high = [], []
    for i in range(count):
        j = (i + 1) % count
        low.append([3 * count, j, i])
        high.append([3 * count + 1, i + 2 * count, j + 2 * count])
        for offset, faces in enumerate((low, high)):
            a, b = offset * count + i, offset * count + j
            faces.extend([[a, b, b + count], [a, b + count, a + count]])
    if not trimesh.Trimesh(vertices, low + high, process=False).is_volume:
        raise ValueError("fixture must be a closed positive volume")
    gltf_xyz = vertices[:, [0, 2, 1]] / 1000
    gltf_xyz[:, 2] *= -1
    scene = trimesh.Scene()
    for name, faces, rgba in (("lower", low, [235, 47, 64, 255]),
                               ("upper", high, [35, 92, 235, 255])):
        part = trimesh.Trimesh(gltf_xyz, faces, process=False)
        material = trimesh.visual.material.PBRMaterial(baseColorFactor=rgba)
        part.visual = trimesh.visual.TextureVisuals(material=material)
        scene.add_geometry(part, node_name=name, geom_name=name)
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--amplitude", type=float, required=True, help="Peak excursion from midline (mm)")
    args = parser.parse_args()
    if not 0 <= args.amplitude <= 6:
        parser.error("--amplitude must be between 0 and 6 mm")
    args.output.write_bytes(fixture(args.amplitude).export(file_type="glb"))


if __name__ == "__main__":
    main()
