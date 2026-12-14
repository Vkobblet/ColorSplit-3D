"""Generate an original two-island GLB for the inlay screening diagnostic."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh


def generate(path, width_texels=15, *, crown_mm=None, tilt_deg=0.):
    if type(width_texels) is not int or not 1 <= width_texels <= 15:
        raise ValueError("use an island width of 1–15 texels")
    # Reposition the 48 x 36 x 8 mm solid into glTF meters/Y-up.
    solid = trimesh.creation.box(extents=[48, 36, 8])
    if crown_mm is not None:
        if not np.isfinite(crown_mm) or not 0 <= crown_mm <= 16:
            raise ValueError("use a crown in 0–16 mm")
        for _ in range(4):
            solid = solid.subdivide()
    top = solid.face_normals[:, 2] > .99
    xyz = solid.vertices.copy()
    uv = (xyz[:, :2] + [24, 18]) / [48, 36]
    if crown_mm is not None:
        # Fixed topology and XY. Top rises quadratically toward the X ends;
        # lower edge stays flat and intermediate side heights stretch.
        xyz[:, 2] += crown_mm * (xyz[:, 0]/24)**2 * ((xyz[:, 2]+4)/8)
    if not np.isfinite(tilt_deg) or not -90 <= tilt_deg <= 90:
        raise ValueError("use a finite tilt from -90 to 90 degrees")
    if tilt_deg:
        # Rigidly tilt around model X, with the original UVs unchanged.
        a = np.deg2rad(tilt_deg)
        c, s = np.cos(a), np.sin(a)
        xyz[:, 1:] = xyz[:, 1:] @ np.array([[c, s], [-s, c]])
    vertices = xyz[:, [0, 2, 1]] / 1000.
    vertices[:, 2] *= -1
    pixels = np.full((90, 120, 3), [220, 32, 24], dtype=np.uint8)
    # Both islands are away from the top-face centroids and outer contour.
    pixels[21:21 + width_texels, 18:18 + width_texels] = [24, 48, 220]
    pixels[55:55 + width_texels, 87:87 + width_texels] = [24, 48, 220]
    image = Image.fromarray(pixels)
    artwork = trimesh.Trimesh(vertices, solid.faces[top], process=False)
    artwork.visual = trimesh.visual.TextureVisuals(
        uv=uv, material=trimesh.visual.material.PBRMaterial(baseColorTexture=image))
    rest = trimesh.Trimesh(vertices, solid.faces[~top], process=False)
    rest.visual = trimesh.visual.TextureVisuals(
        uv=np.tile([.5, .5], (len(vertices), 1)),
        material=trimesh.visual.material.PBRMaterial(baseColorTexture=image))
    scene = trimesh.Scene()
    scene.add_geometry(artwork, node_name="artwork", geom_name="artwork")
    scene.add_geometry(rest, node_name="host", geom_name="host")
    Path(path).write_bytes(scene.export(file_type="glb"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width-texels", type=int, default=15)
    parser.add_argument("--crown-mm", type=float, help="subdivide and curve the top, holding XY fixed")
    args = parser.parse_args()
    generate(args.output, args.width_texels, crown_mm=args.crown_mm)
