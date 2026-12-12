"""Generate one original colored solid encoded in several input formats."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image
import trimesh

COLORS = ((255, 0, 0), (0, 0, 255))


def geometry():
    perimeter = [(-12, -6), (-6, -12), (6, -12), (12, -6),
                 (12, 6), (6, 12), (-6, 12), (-12, 6)]
    vertices = np.array([(scale * x + dx, scale * y, z)
                         for scale, dx, z in ((1, 0, 0), (1, 0, 24), (.5, 2, 48))
                         for x, y in perimeter] + [(0, 0, 0), (2, 0, 48)])
    k = len(perimeter)
    low, high = [], []
    for i in range(k):
        j = (i + 1) % k
        low.append([3 * k, j, i])
        high.append([3 * k + 1, i + 2 * k, j + 2 * k])
        for ring, faces in enumerate((low, high)):
            a, b = ring * k + i, ring * k + j
            faces += [[a, b, b + k], [a, b + k, a + k]]
    return vertices, low, high


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    vertices, low, high = geometry()
    faces = low + high
    solid = trimesh.Trimesh(vertices, faces, process=False)
    if not solid.is_volume:
        raise ValueError("fixture must be a closed positive volume")
    solid.export(directory / "plain.stl")
    scene = trimesh.Scene()
    gltf_xyz = vertices[:, [0, 2, 1]] / 1000.
    gltf_xyz[:, 2] *= -1
    for name, group, rgb in zip(("red", "blue"), (low, high), COLORS):
        part = trimesh.Trimesh(gltf_xyz, group, process=False)
        factor = trimesh.visual.material.PBRMaterial(baseColorFactor=[*rgb, 255])
        part.visual = trimesh.visual.TextureVisuals(material=factor)
        scene.add_geometry(part, node_name=name, geom_name=name)
    (directory / "same.glb").write_bytes(scene.export(file_type="glb"))
    for name, contents in trimesh.exchange.gltf.export_gltf(scene).items():
        target = "same.gltf" if name.endswith(".gltf") else name
        (directory / target).write_bytes(contents)

    obj_vertices = "\n".join(f"v {x} {y} {z}" for x, y, z in vertices)
    obj_faces = ["\n".join(f"f {a+1} {b+1} {c+1}" for a, b, c in group)
                 for group in (low, high)]
    (directory / "same.obj").write_text(
        f"mtllib same.mtl\n{obj_vertices}\nusemtl red\n{obj_faces[0]}\n"
        f"usemtl blue\n{obj_faces[1]}\n", encoding="ascii",
    )
    (directory / "same.mtl").write_text("newmtl red\nKd 1 0 0\nnewmtl blue\nKd 0 0 1\n", encoding="ascii")
    tex = Image.new("RGB", (2, 1))
    tex.putdata(COLORS)
    tex.save(directory / "stripe.png")
    (directory / "texture.mtl").write_text("newmtl both\nmap_Kd stripe.png\n", encoding="ascii")
    obj_tex = ["\n".join(f"f {a+1}/{i} {b+1}/{i} {c+1}/{i}" for a, b, c in group)
               for i, group in enumerate((low, high), 1)]
    (directory / "texture.obj").write_text(
        f"mtllib texture.mtl\n{obj_vertices}\nvt .25 .5\nvt .75 .5\nusemtl both\n"
        + "\n".join(obj_tex) + "\n", encoding="ascii",
    )

    plyhead = (f"ply\nformat ascii 1.0\nelement vertex {len(vertices)}\nproperty float x\nproperty float y\n"
               f"property float z\nelement face {len(faces)}\nproperty list uchar int vertex_indices\n"
               "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header")
    vert_rows = [" ".join(map(str, v)) for v in vertices]
    face_rows = [" ".join(map(str, (3, *f, *COLORS[i]))) for i, group in enumerate((low, high)) for f in group]
    (directory / "same.ply").write_text("\n".join([plyhead, *vert_rows, *face_rows]) + "\n", encoding="ascii")

    verts = "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in vertices)
    tris = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}" pid="1" p1="{i}"/>'
                   for i, group in enumerate((low, high)) for a, b, c in group)
    xml = f"""<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<resources><basematerials id="1"><base name="red" displaycolor="#FF0000"/>
<base name="blue" displaycolor="#0000FF"/></basematerials>
<object id="2" type="model"><mesh><vertices>{verts}</vertices><triangles>{tris}</triangles></mesh></object></resources>
<build><item objectid="2"/></build></model>"""
    with ZipFile(directory / "same.3mf", "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>""")
        archive.writestr("_rels/.rels", """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>""")
        archive.writestr("3D/3dmodel.model", xml)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    generate(parser.parse_args().directory)
