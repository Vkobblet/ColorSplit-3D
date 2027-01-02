import io

import numpy as np
import pytest
import trimesh

from colorsplit.engine import Part,_one
from colorsplit.export import _roundtrip, _verify_assembly, assembly_3mf, verified_part_payload
from colorsplit.io import load_model


def microscopic_channel():
    # A numerical fixture: one volume, with a separation that STL float32
    # rounds away at y=1 mm. This is not a printable feature-size example.
    vertices=np.array([(x,y) for y in (0.,1.,1.+1e-8,2.) for x in (0.,2.,6.)])
    faces=[]
    for row in range(3):
        for col in range(2):
            if (row,col)==(1,1):
                continue
            j=3*row+col
            faces.extend(((j,j+1,j+4),(j,j+4,j+3)))
    return trimesh.creation.extrude_triangulation(vertices,np.asarray(faces),1.)


def test_closed_box_uses_verified_stl():
    m=trimesh.creation.box(extents=[6,5,4]).apply_translation([0,0,2])
    fmt,payload,r=verified_part_payload(Part(m,(8,9,10),"demo"))
    assert fmt=="stl" and _one(trimesh.load_mesh(io.BytesIO(payload),file_type=fmt))
    assert r=={"format":"stl","roundtrip":"verified"}


def test_microscopic_channel_goes_to_indexed_3mf_after_stl_creates_overbooked_edges():
    m=microscopic_channel()
    assert _one(m)
    reopened=trimesh.load_mesh(io.BytesIO(m.export(file_type="stl")),file_type="stl")
    assert not _one(reopened)
    fmt,payload,r=verified_part_payload(Part(m,(8,9,10),"numerical-control"))
    assert fmt=="3mf" and len(payload)>100
    assert r["stl_refused_reason"]=="not_a_single_solid"


def test_reject_original_open_volume_instead_of_trying_a_fallback():
    m=trimesh.creation.box()
    m.update_faces(np.arange(len(m.faces))!=0)
    with pytest.raises(ValueError,match="not a single solid"):
        verified_part_payload(Part(m,(8,9,10),"open"))


def test_indexed_fallback_preserves_channel_away_from_origin(tmp_path):
    source = microscopic_channel().apply_translation([0, 100, 0])
    fmt, payload, _ = verified_part_payload(Part(source, (8, 9, 10), "offset-channel"))
    assert fmt == "3mf"
    path = tmp_path / "channel.3mf"
    path.write_bytes(payload)
    reopened = load_model(path).mesh
    assert np.array_equal(reopened.vertices, source.vertices)


def test_refuse_collinear_face_even_when_indexed_shell_is_closed():
    box = trimesh.creation.box()
    a, b, c = box.faces[0]
    vertices = np.vstack([box.vertices, (box.vertices[a]+box.vertices[b])/2])
    midpoint = len(vertices)-1
    faces = np.vstack([box.faces[1:], [[a,b,midpoint],[b,c,midpoint],[c,a,midpoint]]])
    collapsed = trimesh.Trimesh(vertices,faces,process=False)

    assert _one(collapsed)
    np.testing.assert_allclose(collapsed.volume, box.volume)
    assert _roundtrip(box,collapsed) == "degenerate_faces"
    with pytest.raises(ValueError,match="degenerate faces"):
        verified_part_payload(Part(collapsed,(8,9,10),"collapsed"))


@pytest.mark.parametrize("offset",[10.25, 10.0, 9.75])
def test_assembled_3mf_distinguishes_clearance_contact_and_overlap(offset):
    first = trimesh.creation.box(extents=[10,10,10])
    second = first.copy().apply_translation([offset,0,0])
    parts = [Part(first,(8,9,10),"base"), Part(second,(20,30,40),"top")]
    payload = assembly_3mf(parts)
    if offset < 10:
        with pytest.raises(ValueError,match="Assembly 3MF parts overlap"):
            _verify_assembly(parts,payload)
    else:
        assert _verify_assembly(parts,payload) == {"roundtrip":"verified","overlap_mm3":0.0}


def test_assembled_3mf_checks_each_pair_in_a_three_part_assembly():
    box = trimesh.creation.box()
    parts = [
        Part(box.copy().apply_translation([x, 0, 0]), color, name)
        for x, color, name in (
            (0, (8, 9, 10), "sole"),
            (2, (20, 30, 40), "middle"),
            (3, (70, 80, 90), "top"),
        )
    ]
    assert _verify_assembly(parts, assembly_3mf(parts)) == {
        "roundtrip": "verified",
        "overlap_mm3": 0.0,
    }
    parts[-1].mesh.apply_translation([-.25, 0, 0])
    with pytest.raises(ValueError, match="Assembly 3MF parts overlap"):
        _verify_assembly(parts, assembly_3mf(parts))


def test_print_part_cannot_move_socket_while_preserving_volume_and_bounds():
    from colorsplit.engine import _bool, _sphere_cylinder
    block = trimesh.creation.box([10,10,6]).apply_translation([0,0,3])
    def socket(x):
        return _bool("difference", block, _sphere_cylinder(1.6, -.1, 3.35, (x,0)))
    intended, displaced = socket(-2), socket(2)
    assert _one(displaced)
    np.testing.assert_allclose(intended.bounds, displaced.bounds)
    assert abs(intended.volume - displaced.volume) < 1e-5
    assert _roundtrip(intended, displaced) == "surface_changed"


@pytest.mark.parametrize("mode", ["stl", "mixed", "indexed", "open", "overlap"])
def test_independent_benchmark_reopens_print_parts(tmp_path, mode):
    import runpy
    import zipfile
    from pathlib import Path

    audit = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/verify_exports.py"))["audit"]
    base = trimesh.creation.box(extents=[10, 10, 4]).apply_translation([0, 0, 2])
    top = microscopic_channel() if mode != "stl" else base.copy()
    top.apply_translation([0 if mode == "overlap" else 20, 0, 0])
    first = Part(base, (255, 0, 0), "01-base")
    second = Part(top, (0, 0, 255), "02-top")

    base_fmt, base_bytes, _ = verified_part_payload(first)
    top_fmt, top_bytes, _ = verified_part_payload(second)
    assert top_fmt == ("stl" if mode == "stl" else "3mf")
    if mode == "indexed":
        base_fmt, base_bytes = "3mf", assembly_3mf([first])
    if mode == "open":
        open_top = top.copy()
        open_top.update_faces(np.arange(len(open_top.faces)) != 0)
        top_bytes = assembly_3mf([Part(open_top, second.color, second.name)])

    path = tmp_path / "mixed.zip"
    first_name = f"print/{first.name}.{base_fmt}"
    second_name = f"print/{second.name}.{top_fmt}"
    with zipfile.ZipFile(path, "w") as bundle:
        bundle.writestr("assembly.3mf", assembly_3mf([first, second]))
        bundle.writestr(second_name, top_bytes)
        bundle.writestr(first_name, base_bytes)

    report = audit(path)
    assert report["verified"] == (mode not in {"open", "overlap"})
    assert set(report["print_parts"]) == {first_name, second_name}
    assert list(report["print_assembly_volume_difference_mm3"]) == [first_name, second_name]
    assert report["print_parts"][second_name]["watertight"] == (mode != "open")
    if mode == "overlap":
        assert report["assembled_overlap_volume_mm3"] > 0
    else:
        assert report["assembled_overlap_volume_mm3"] == 0


@pytest.mark.parametrize(("distance", "face"), [(float("nan"), 12), (0., -1), (0., 24)])
def test_assembly_rejects_unavailable_color_witness(monkeypatch, distance, face):
    from colorsplit import engine

    box = trimesh.creation.box()
    second = box.copy().apply_translation([3, 0, 0])
    color = (20, 30, 40)
    parts = [Part(box, (8, 9, 10), "base"), Part(second, color, "top")]
    witnesses = (second.triangles_center[:1], np.array([color]))
    monkeypatch.setattr(engine, "_closest",
                        lambda *args: (np.array([distance]), np.array([face])))

    with pytest.raises(ValueError, match="could not measure a source region color witness"):
        _verify_assembly(parts, assembly_3mf(parts), witnesses)


@pytest.mark.parametrize("changed", ["assembly", "indexed_part"])
def test_independent_audit_detects_wrong_color_assignments(tmp_path, changed):
    import xml.etree.ElementTree as ET
    import zipfile
    from benchmarks.verify_exports import NS, audit

    first = Part(trimesh.creation.box(), (255, 0, 0), "01-base")
    second = Part(first.mesh.copy().apply_translation([3, 0, 0]), (0, 0, 255), "02-top")
    assembly = assembly_3mf([first, second])
    if changed == "assembly":
        corrupted = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(assembly)) as original, zipfile.ZipFile(corrupted, "w") as archive:
            for name in original.namelist():
                data = original.read(name)
                if name == "3D/3dmodel.model":
                    model = ET.fromstring(data)
                    model.findall("c:resources/c:object", NS)[1].set("pindex", "0")
                    data = ET.tostring(model)
                archive.writestr(name, data)
        assembly = corrupted.getvalue()
    print_color = first.color if changed == "indexed_part" else second.color

    path = tmp_path / "miscolored.zip"
    with zipfile.ZipFile(path, "w") as bundle:
        bundle.writestr("assembly.3mf", assembly)
        bundle.writestr("print/01-base.stl", first.mesh.export(file_type="stl"))
        bundle.writestr("print/02-top.3mf", assembly_3mf([Part(second.mesh, print_color, second.name)]))

    report = audit(path)
    assert report["assembled_overlap_volume_mm3"] == 0
    assert not report["verified"]
