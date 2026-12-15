"""Audit whether a three-color accent survives the two-part axial splitter."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo

import numpy as np
import trimesh

from colorsplit import engine
from colorsplit.export import write_bundle
from colorsplit.io import load_model


CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
COLORS = ((20, 72, 222), (222, 42, 18), (46, 236, 62))
WIDTHS = (0., .4, 1., 2., 5.)


def fixture(path, width):
    """Closed original revolved trophy control, with material on triangles."""
    levels = sorted({0., 12., 24., 36., 36.+width, 44., 48.})
    radius = np.interp(levels, [0., 12., 24., 36., 44., 48.], [10., 14., 16., 13., 11., 9.])
    n = 24
    angles = np.arange(n) * (2*np.pi/n)
    points = [[r*np.cos(x), r*np.sin(x), z] for z, r in zip(levels, radius) for x in angles]
    bottom, top = len(points), len(points)+1
    points += [[0., 0., 0.], [0., 0., 48.]]
    root = ET.Element("model", xmlns=CORE, unit="millimeter")
    resources = ET.SubElement(root, "resources")
    colors = ET.SubElement(resources, "basematerials", id="1")
    for idx, color in enumerate(COLORS):
        ET.SubElement(colors, "base", name=f"color-{idx}", displaycolor="#%02X%02X%02X" % color)
    obj = ET.SubElement(resources, "object", id="2", type="model", pid="1", pindex="0")
    mesh = ET.SubElement(obj, "mesh")
    vertices = ET.SubElement(mesh, "vertices")
    for point in points:
        ET.SubElement(vertices, "vertex", **dict(zip("xyz", (f"{v:.9f}" for v in point))))
    triangles = ET.SubElement(mesh, "triangles")

    def face(a, b, c, color):
        ET.SubElement(triangles, "triangle", v1=str(a), v2=str(b), v3=str(c), pid="1", p1=str(color))

    for i, z in enumerate(levels[:-1]):
        color = 0 if z < 24 else 2 if 36 <= z < 36+width else 1
        for j in range(n):
            k = (j+1) % n
            a, b = i*n+j, i*n+k
            face(a, b, b+n, color)
            face(a, b+n, a+n, color)
    for j in range(n):
        k = (j+1) % n
        face(bottom, k, j, 0)
        face(top, (len(levels)-1)*n+j, (len(levels)-1)*n+k, 1)
    ET.SubElement(ET.SubElement(root, "build"), "item", objectid="2")
    with ZipFile(path, "x") as archive:
        archive.writestr(ZipInfo("[Content_Types].xml"),
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
            '</Types>')
        archive.writestr(ZipInfo("_rels/.rels"),
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
        archive.writestr(ZipInfo("3D/3dmodel.model"), ET.tostring(root, encoding="utf-8"))


def area_below(tris, axis, cut):
    values = np.asarray(tris)[:, :, axis] - cut
    mins, maxs = values.min(axis=1), values.max(axis=1)
    total = trimesh.triangles.area(tris)
    areas = np.where(maxs <= 0, total, 0.)
    for i in np.flatnonzero((mins < 0) & (maxs > 0)):
        v = tris[i]
        polygon = []
        for a, b, s, t in zip(v, np.roll(v, -1, axis=0), values[i], np.roll(values[i], -1)):
            if (s <= 0) != (t <= 0):
                polygon.append(a + (b-a)*s/(s-t))
            if t <= 0:
                polygon.append(b)
        triangles = [np.asarray([polygon[0], polygon[j], polygon[j+1]])
                     for j in range(1, len(polygon)-1)]
        if triangles:
            areas[i] = sum(trimesh.triangles.area(triangles))
    return areas


def measure(path, work, width, budget):
    model = load_model(path)
    if not engine._one(model.mesh):
        raise ValueError("fixture did not load as one positive volume")
    labels = model.face_rgb
    area = model.mesh.area_faces
    areas = [float(area[(labels == rgb).all(axis=1)].sum()/area.sum()) for rgb in COLORS]
    if abs(sum(areas)-1) > 1e-10:
        raise ValueError("unexpected material data")
    result = engine.split(model, engine.Config(target_mm=48., max_colors=budget))
    r = result.report
    row = dict(accent_width_mm=width, palette_budget=budget, source_sha256=sha256(path.read_bytes()).hexdigest(),
               accent_area_fraction=round(areas[2], 7), two_exact_rgb_area_upper_bound=round(sum(sorted(areas)[1:]),7),
               threshold=r["threshold"], best_raw_score=r.get("best_raw_score"), status=r["status"], reason=r["reason"],
               parts=len(result.parts), score=r.get("score"), seam_mm=r.get("cut_mm"), axis=r.get("insert_axis"))
    if result.parts:
        cut_axis = "XYZ".index(r["insert_axis"])
        # Normalize the untouched mesh exactly as the splitter does; use exact
        # triangle-plane areas, not sampled votes or palette agreement.
        orig = engine._normalize(model.mesh, 48.)
        tris = orig.triangles
        face_area = orig.area_faces
        less = area_below(tris, cut_axis, r["cut_mm"])
        volumes = (less, face_area-less)
        rgb = np.asarray([p.color for p in result.parts])
        exact = [(labels == c).all(axis=1) for c in rgb]
        near = [np.linalg.norm(labels.astype(float)-c, axis=1) <= 24 for c in rgb]
        usable = dict(exact_rgb_planar_area_fraction=sum(a[m].sum() for a,m in zip(volumes, exact))/face_area.sum(),
                      rgb24_planar_area_fraction=sum(a[m].sum() for a,m in zip(volumes, near))/face_area.sum(),
                      accent_exact_area_fraction=(sum(a[m & (labels == COLORS[2]).all(axis=1)].sum()
                                                  for a,m in zip(volumes, exact))/face_area.sum()))
        output = work / f"accent-{width}-{budget}.zip"
        write_bundle(result, output)
        with ZipFile(output) as bundle:
            if bundle.testzip() is not None:
                raise ValueError("invalid emitted ZIP")
            colored = work / f"assembled-{width}-{budget}.3mf"
            colored.write_bytes(bundle.read("assembly.3mf"))
        reimport = load_model(colored)
        if set(map(tuple, reimport.face_rgb)) != set(map(tuple, rgb)):
            raise ValueError("assembly export changed the output palette")
        row.update({name: round(x, 7) for name,x in usable.items()},
                   exported_palette=" ".join("#%02X%02X%02X" % tuple(c) for c in rgb))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=False)
    rows = []
    for width in WIDTHS:
        path = args.work / f"accent-{width}.3mf"
        fixture(path, width)
        for budget in (2, 3):
            row = measure(path, args.work, width, budget)
            print(row, flush=True)
            rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (args.work / "summary.csv").open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
