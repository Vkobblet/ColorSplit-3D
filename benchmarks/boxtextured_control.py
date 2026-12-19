"""Repaint Cesium's CC BY 4.0 BoxTextured mesh as a two-color GLB control."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from colorsplit.engine import _box_cut
from colorsplit.io import load_model

SOURCE_SHA256 = "b510eca2e2ef33f62f9ed57d6e7ce2d10ebb2bdebc4a8e59d347719ba81abdf4"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--wrap", choices=("repeat", "clamp", "mirror"), default="repeat")
    parser.add_argument("--wide-uv", action="store_true", help="Span thousands of texture repeats")
    parser.add_argument("--uniform-atlas", action="store_true", help="Use uniform 4×4 swatches")
    args = parser.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != SOURCE_SHA256:
        parser.error("BoxTextured source does not match the pinned SHA-256")
    # Keep the source shell. Split triangles at the material seam, without caps.
    mesh = load_model(args.source).mesh
    mesh.merge_vertices()
    mesh.apply_scale(.001)
    scene = trimesh.Scene()
    swatch_size = (4, 4) if args.uniform_atlas else (1, 1)
    for direction, color in ((-1, (255, 0, 0)), (1, (0, 0, 255))):
        half = _box_cut(mesh, .04, lower=direction < 0)
        cap = np.all(np.isclose(half.triangles[:, :, 2], .04), axis=1)
        half.update_faces(~cap)
        half.remove_unreferenced_vertices()
        uv = half.vertices[:, :2]*8192 if args.wide_uv else np.tile([-1.25, 2.25], (len(half.vertices), 1))
        half.visual = TextureVisuals(uv=uv,
                                     material=PBRMaterial(baseColorTexture=Image.new("RGB", swatch_size, color)))
        scene.add_geometry(half)
    raw = scene.export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    header["asset"]["copyright"] = "Geometry © 2017 Cesium, CC BY 4.0. Repainted by ColorSplit 3D."
    wrap = {"repeat": 10497, "clamp": 33071, "mirror": 33648}[args.wrap]
    header["samplers"] = [{"minFilter": 9729, "magFilter": 9729, "wrapS": wrap, "wrapT": wrap}]
    for texture in header["textures"]:
        texture["sampler"] = 0
    encoded = json.dumps(header, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    tail = raw[20+size:]
    payload = struct.pack("<4sIIII", b"glTF", 2, 20+len(encoded)+len(tail),
                          len(encoded), 0x4E4F534A) + encoded + tail
    with args.output.open("xb") as output:
        output.write(payload)


if __name__ == "__main__":
    main()
