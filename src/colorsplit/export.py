"""Portable STL/standard 3MF/ZIP export. Generated 3MF is not a slicer profile."""
from __future__ import annotations

import io
from itertools import combinations
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from scipy.spatial import ConvexHull
import trimesh as tr

from .engine import OVERLAP_TOL_MM3, _bool, _sphere_cylinder, _one, _intersect

_NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_CT = "http://schemas.openxmlformats.org/package/2006/content-types"


def _hex(c):
    return "#{:02X}{:02X}{:02X}".format(*c)


def assembly_3mf(parts):
    E,S = ET.Element,ET.SubElement
    top=E("model",{"xmlns":_NS,"unit":"millimeter","xml:lang":"en-US"})
    S(top,"metadata",{"name":"Title"}).text="ColorSplit 3D assembly"
    resources=S(top,"resources")
    mats=S(resources,"basematerials",{"id":"1"})
    for p in parts:
        S(mats,"base",{"name":p.name,"displaycolor":_hex(p.color)})
    build=S(top,"build")
    # Keep part coordinates aligned to the assembly while placing the entire
    # conventional Z-up assembly above the reference plane.
    dz=-min(p.mesh.bounds[0,2] for p in parts)
    for i,p in enumerate(parts):
        idx=str(i+2)
        obj=S(resources,"object",{"id":idx,"type":"model","name":p.name,"pid":"1","pindex":str(i)})
        a=S(obj,"mesh"); v=S(a,"vertices"); f=S(a,"triangles")
        for x,y,z in p.mesh.vertices:
            # Preserve float64 coordinates so indexed fallback does not close
            # gaps that were too small for STL's float32 coordinates.
            S(v,"vertex",{"x":f"{x:.17g}","y":f"{y:.17g}","z":f"{z+dz:.17g}"})
        for x,y,z in p.mesh.faces:
            S(f,"triangle",{"v1":str(x),"v2":str(y),"v3":str(z)})
        S(build,"item",{"objectid":idx})
    rel=E("Relationships",{"xmlns":_REL})
    S(rel,"Relationship",{"Target":"/3D/3dmodel.model","Id":"rel0",
                          "Type":"http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"})
    ct=E("Types",{"xmlns":_CT})
    S(ct,"Default",{"Extension":"rels","ContentType":"application/vnd.openxmlformats-package.relationships+xml"})
    S(ct,"Default",{"Extension":"model","ContentType":"application/vnd.ms-package.3dmanufacturing-3dmodel+xml"})
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
        for name,value in (("3D/3dmodel.model",top),("_rels/.rels",rel),("[Content_Types].xml",ct)):
            z.writestr(name,ET.tostring(value,encoding="utf-8",xml_declaration=True))
    return buf.getvalue()


def _pose(p,axis):
    order=[(axis+1)%3,(axis+2)%3,axis]
    m=np.eye(4); m[:3,:3]=np.eye(3)[order]
    q=p.mesh.copy().apply_transform(m)
    center=q.bounds.mean(axis=0)
    return q.apply_translation([-center[0],-center[1],-q.bounds[0,2]])


def _verify_assembly(parts, payload, witnesses=None):
    from .io import _three

    loaded = _three(Path("assembly.3mf"), payload)
    dz = -min(part.mesh.bounds[0,2] for part in parts)
    vertex_offset = face_offset = 0
    solids = []
    for part in parts:
        vertices = part.mesh.vertices.copy()
        vertices[:,2] += dz
        vertex_end = vertex_offset + len(vertices)
        face_end = face_offset + len(part.mesh.faces)
        reopened = loaded.mesh.vertices[vertex_offset:vertex_end]
        if not np.array_equal(reopened, vertices):
            raise ValueError(f"Assembly 3MF changed placement or coordinates of {part.name}.")
        faces = loaded.mesh.faces[face_offset:face_end] - vertex_offset
        if not np.array_equal(faces, part.mesh.faces):
            raise ValueError(f"Assembly 3MF changed faces of {part.name}.")
        if loaded.face_rgb is None or not np.all(loaded.face_rgb[face_offset:face_end] == part.color):
            raise ValueError(f"Assembly 3MF changed color of {part.name}.")
        solid = tr.Trimesh(reopened, faces, process=False)
        if not _one(solid) or not _positive_face_areas(solid):
            raise ValueError(f"Assembly 3MF did not retain a valid solid for {part.name}.")
        solids.append(solid)
        vertex_offset, face_offset = vertex_end, face_end
    if vertex_offset != len(loaded.mesh.vertices) or face_offset != len(loaded.mesh.faces):
        raise ValueError("Assembly 3MF contains unexpected geometry.")
    overlap = 0.0
    for first, second in combinations(solids, 2):
        pair_overlap = _intersect(first, second)
        if not np.isfinite(pair_overlap) or pair_overlap > OVERLAP_TOL_MM3:
            raise ValueError("Assembly 3MF parts overlap beyond the allowed tolerance.")
        overlap = max(overlap, pair_overlap)
    check = {"roundtrip":"verified", "overlap_mm3":overlap}
    if witnesses is not None:
        from .engine import _closest
        points, expected = witnesses
        distances, faces = _closest(loaded.mesh, points + [0, 0, dz])
        if not np.isfinite(distances).all() or np.any((faces < 0) | (faces >= face_offset)):
            raise ValueError("Assembly 3MF could not measure a source region color witness.")
        error = np.linalg.norm(loaded.face_rgb[faces].astype(float) - expected, axis=1)
        if np.any(error > 24):
            raise ValueError("Assembly 3MF lost a source region color at its surface witness.")
        check.update(source_region_witnesses=len(points), max_witness_distance_mm=float(distances.max()))
    return check


def _roundtrip(source, reloaded, *, stl=False):
    if not _one(reloaded):
        return "not_a_single_solid"
    if not _positive_face_areas(reloaded):
        return "degenerate_faces"
    if np.max(np.abs(source.bounds-reloaded.bounds))>.02:
        return "bounds_changed"
    if abs(float(source.volume-reloaded.volume))>max(.0001,.001*source.volume):
        return "volume_changed"
    # Both in-house writers serialize oriented triangles in source order.
    # Vertex indices may change when STL is welded, but each face must reopen
    # at the coordinates that its format can represent.
    expected = source.triangles.astype(np.float32) if stl else source.triangles
    if not np.array_equal(expected, reloaded.triangles):
        return "surface_changed"
    return None


def _positive_face_areas(mesh):
    areas = mesh.area_faces
    return bool(np.all(np.isfinite(areas) & (areas > 0)))


def verified_part_payload(part, posed=None):
    """Select a re-imported single solid; keep indexed geometry if STL loses connectivity."""
    source=part.mesh if posed is None else posed
    if not _one(source):
        raise ValueError(f"{part.name}: source for export is not a single solid.")
    if not _positive_face_areas(source):
        raise ValueError(f"{part.name}: source for export contains degenerate faces.")
    stl=source.export(file_type="stl")
    read_stl=tr.load_mesh(io.BytesIO(stl),file_type="stl")
    failed=_roundtrip(source,read_stl,stl=True)
    if failed is None:
        return "stl",stl,{"format":"stl","roundtrip":"verified"}
    from .engine import Part
    from .io import _three
    packaged=assembly_3mf([Part(source,part.color,part.name)])
    indexed=_three(Path("validated-part.3mf"),packaged).mesh
    if (failure:=_roundtrip(source,indexed)) is not None:
        raise ValueError(f"{part.name}: neither STL ({failed}) nor indexed 3MF ({failure}) survives re-import.")
    return "3mf",packaged,{"format":"3mf","roundtrip":"verified","stl_refused_reason":failed}


def _coupon(gap):
    base=tr.creation.box([9,9,3]).apply_translation([0,0,1.5])
    peg=_sphere_cylinder(1.35,2.4,6.1,(0,0))
    lid=tr.creation.box([9,9,4]).apply_translation([0,0,2.0])
    socket=_sphere_cylinder(1.35+gap,-.05,3.10+gap,(0,0))
    p1=_bool("union",base,peg)
    p2=_bool("difference",lid,socket)
    assert _one(p1) and _one(p2)
    assert _intersect(p1,p2.copy().apply_translation([0,0,3]))<=1e-4
    return p1,p2


def _assembly_svg(result):
    axis=result.axis; order=[(axis+1)%3, axis]
    proj=[p.mesh.vertices[:,order] for p in result.parts]
    all_xy=np.concatenate(proj)
    xy0=all_xy.min(axis=0); ext=np.ptp(all_xy,axis=0)
    scale=min(315/max(ext[0],.1),210/max(ext[1],.1))
    polygons=[]
    for i,(p,pts) in enumerate(zip(result.parts,proj)):
        hull=ConvexHull(pts)
        a=(pts[hull.vertices]-xy0)*scale
        px=np.c_[a[:,0]+58,325-a[:,1]-i*60]
        poly=" ".join(f"{x:.2f},{y:.2f}" for x,y in px)
        polygons.append(f'<polygon points="{poly}" fill="{_hex(p.color)}" stroke="#132d46" stroke-width="2"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="420" viewBox="0 0 600 420">
<rect width="600" height="420" fill="#fafbfc"/><text x="30" y="34" fill="#132d46" font-family="sans-serif" font-size="21">ColorSplit 3D · assembly / сборка</text>
<text x="30" y="56" fill="#132d46" font-family="sans-serif" font-size="12">Exploded outline, not to scale / разнесённые контуры, не в масштабе</text>
{''.join(polygons)}
<path d="M470 105 v105 m-8 -10 8 10 8 -10" fill="none" stroke="#132d46" stroke-width="2"/>
<text x="462" y="94" fill="#132d46" font-family="sans-serif" font-size="14">02</text>
<text x="462" y="243" fill="#132d46" font-family="sans-serif" font-size="14">01</text>
<text x="30" y="365" fill="#132d46" font-family="sans-serif" font-size="14">Keep 01 in place; slide 02 from +{"XYZ"[axis]} to the cutting plane.</text>
<text x="30" y="391" fill="#132d46" font-family="sans-serif" font-size="13">Сначала пробник. Напечатай STL по одному цвету, убери опоры, не дави силой.</text>
</svg>'''


def write_bundle(result,path):
    """Save a verified print bundle without overwriting an existing file."""
    if result.report.get("status")!="accepted" or len(result.parts)!=2 or result.axis not in (0,1,2):
        raise ValueError("A refused result has no print bundle.")
    path=Path(path)
    if path.suffix.lower()!=".zip":
        raise ValueError("Output filename must end in .zip.")
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite {path.name}.")
    path.parent.mkdir(parents=True,exist_ok=True)
    gap=result.report["joints"]["gap_mm_each_side"]
    payloads=[]
    checks={}
    for p in result.parts:
        ext,data,check=verified_part_payload(p,_pose(p,result.axis))
        payloads.append((f"print/{p.name}.{ext}",data))
        checks[p.name]=check
    assembly = assembly_3mf(result.parts)
    assembly_check = _verify_assembly(result.parts, assembly, result.region_witnesses)
    report=json.dumps(dict(result.report,export_roundtrip=checks,assembly_roundtrip=assembly_check),
                      ensure_ascii=False,indent=2,allow_nan=False)
    tmp=None
    try:
        # Keep the transaction on the same filesystem as its final path.
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            tmp=Path(f.name)
        with zipfile.ZipFile(tmp,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("report.json",report)
            z.writestr("assembly.3mf",assembly)
            z.writestr("assembly.svg",_assembly_svg(result))
            for name,data in payloads:
                z.writestr(name,data)
            for k,p in enumerate(_coupon(gap),1):
                z.writestr(f"fit-coupon/{k:02d}.stl",p.export(file_type="stl"))
            z.writestr("PRINT-ME.txt", "Use each file in print/ as a separate single-color job. The 3MF is an assembled reference. "
                       "Confirm supports and walls in your slicer. Test fit with fit-coupon before printing. "
                       "No physical validation. Inspect assembly.svg and report.json.\n\n"
                       "Печатайте каждый файл из print/ отдельным цветом, проверив опоры и стенки в слайсере. "
                       "Перед сборкой проверьте посадку на пробнике. 3MF — вид собранной модели, а не готовая пластина.\n")
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():
                raise RuntimeError("Zip integrity verification failed.")
        # Exclusive destination protects an initial existing or concurrently created user file,
        # without requiring hardlinks (e.g. on FAT/removable Windows media).
        dest = path.open("xb")
        try:
            with dest as output, tmp.open("rb") as src:
                import shutil
                shutil.copyfileobj(src, output)
        except Exception:
            path.unlink(missing_ok=True)
            raise
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return path
