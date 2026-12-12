"""Generate and independently probe a color stripe missed by triangle centroids."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from format_parity_control import geometry, COLORS
from measure_ledge_collar import nearest_colors, read_parts


def color_at_height(z, stripe_width_mm):
    return COLORS[1] if abs(z - 12) < stripe_width_mm / 2 else COLORS[0]


def _refine(vertices, groups, subdivisions):
    """Split every triangle into four coplanar faces, preserving groups and shell."""
    points = list(np.asarray(vertices, dtype=float))
    for _ in range(subdivisions):
        edges = {}

        def midpoint(a, b):
            edge = tuple(sorted((a, b)))
            if edge not in edges:
                edges[edge] = len(points)
                points.append((points[a] + points[b]) / 2)
            return edges[edge]

        updated = []
        for faces in groups:
            children = []
            for a, b, c in faces:
                ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
                children.extend(([a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]))
            updated.append(children)
        groups = updated
    return np.asarray(points), groups


def generate(directory, stripe_width_mm, *, subdivisions=0):
    if stripe_width_mm not in (0, 1, 2, 4, 6):
        raise ValueError("use a stripe width of 0, 1, 2, 4 or 6 mm")
    if type(subdivisions) is not int or not 0 <= subdivisions <= 3:
        raise ValueError("use 0–3 midpoint subdivision passes")
    directory.mkdir(parents=True, exist_ok=True)
    vertices, low, high = geometry()
    vertices, (low, high) = _refine(vertices, (low, high), subdivisions)
    # Row centers correspond to z=(.5, 1.5, …) / 8. This places every
    # supported stripe boundary exactly at a texel boundary.
    height = 256
    image = Image.new("RGB", (1, height))
    image.putdata([
        COLORS[1] if y < 16 else color_at_height(((height - y - .5) / height - .125) * 32,
                                                 stripe_width_mm)
        for y in range(height)
    ])
    image.save(directory / "stripe.png")
    glb = trimesh.Scene()
    gltf_xyz = vertices[:, [0, 2, 1]] / 1000.
    gltf_xyz[:, 2] *= -1
    uv_lower = np.column_stack((np.full(len(vertices), .5), .125 + vertices[:, 2] / 32))
    uv_upper = np.tile([.5, .98], (len(vertices), 1))
    for group, uv, name in ((low, uv_lower, "lower"), (high, uv_upper, "upper")):
        material = trimesh.visual.material.PBRMaterial(baseColorTexture=image)
        mesh = trimesh.Trimesh(gltf_xyz, group, process=False)
        mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
        glb.add_geometry(mesh, node_name=name, geom_name=name)
    (directory / "same.glb").write_bytes(glb.export(file_type="glb"))

    obj = ["mtllib texture.mtl", *(f"v {x} {y} {z}" for x, y, z in vertices),
           *(f"vt {u} {v}" for u, v in uv_lower), "vt .5 .98", "usemtl both"]
    obj.extend("f " + " ".join(f"{i + 1}/{i + 1}" for i in face) for face in low)
    obj.extend("f " + " ".join(f"{i + 1}/{len(vertices) + 1}" for i in face) for face in high)
    (directory / "same.obj").write_text("\n".join(obj) + "\n", encoding="ascii")
    (directory / "texture.mtl").write_text("newmtl both\nmap_Kd stripe.png\n", encoding="ascii")


def evaluate(bundle, stripe_width_mm):
    pieces = read_parts(bundle)
    ring = geometry()[0][:8, :2]
    xy = (ring + np.roll(ring, -1, axis=0)) / 2
    # 96 heights, one point on each of the 8 lower side panels.
    heights = (np.arange(96) + .5) / 4
    points = [[*pos, h] for h in heights for pos in xy]
    expected = np.repeat([
        "#{:02X}{:02X}{:02X}".format(*color_at_height(h, stripe_width_mm)) for h in heights
    ], len(xy))
    actual = np.char.upper(nearest_colors(points, pieces))
    blue = expected == "#0000FF"
    correct = actual == expected
    return {"panel_samples": len(points), "panel_matches": int(correct.sum()),
            "stripe_samples": int(blue.sum()), "stripe_matches": int((correct & blue).sum()),
            "ambiguous": int((actual == "").sum())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--width", type=float, required=True, choices=(0, 1, 2, 4, 6))
    parser.add_argument("--subdivisions", type=int, default=0, choices=range(4))
    parser.add_argument("--measure", type=Path, help="Measure the emitted ZIP instead of generating inputs")
    args = parser.parse_args()
    if args.measure:
        print(json.dumps(evaluate(args.measure, args.width)))
    else:
        generate(args.directory, args.width, subdivisions=args.subdivisions)


if __name__ == "__main__":
    main()
