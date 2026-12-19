from types import SimpleNamespace
import xml.etree.ElementTree as ET
import io
import json
import zipfile

import numpy as np
import pytest
import trimesh as tr
import colorsplit.export as exporter

from colorsplit.engine import Config, Part, split, _one, _intersect
from colorsplit.export import write_bundle, _coupon


def color_block(axis=2):
    # Closed, one mesh; an internal edge loop aligns the face colors.
    x,y,z=np.meshgrid([-12.,12.],[-12.,12.],[-18.,0.,18.],indexing="ij")
    verts=np.column_stack([x.ravel(),y.ravel(),z.ravel()])
    faces=[]
    def quad(a,b,c,d):
        faces.extend([(a,b,c),(a,c,d)])
    for k in (0,1):
        quad(k,k+1,k+4,k+3);quad(k+6,k+9,k+10,k+7)
        quad(k,k+6,k+7,k+1);quad(k+3,k+4,k+10,k+9)
    quad(0,3,9,6);quad(2,8,11,5)
    m=tr.Trimesh(verts,faces,process=False);m.fix_normals()
    colors=np.where(m.triangles_center[:,2,None]>0,[248,61,72],[62,102,220]).astype("uint8")
    mat=np.eye(4);mat[:3,:3]=np.eye(3)[np.roll([0,1,2],(axis-2)%3)]
    m.apply_transform(mat)
    return SimpleNamespace(mesh=m,face_rgb=colors,warnings=[])


def test_dark_and_bright_closed_block_exports_verified(tmp_path):
    r=split(color_block(),Config(samples=1024))
    assert r.report["status"]=="accepted",r.report
    assert r.report["score"]==1.0 and r.report["cut_source"]=="color_boundary"
    assert r.report["shape_p95_mm"]<.001
    assert r.report["trajectory"]["sampled_poses"]>=25
    assert r.report["trajectory"]["max_overlap_mm3"]<=.0001
    assert r.report["physical_printed"] is False
    assert all(_one(p.mesh) for p in r.parts)
    dest=tmp_path/"test.zip"
    write_bundle(r,dest)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assembly_check = json.loads(z.read("report.json"))["assembly_roundtrip"]
        assert assembly_check["source_region_witnesses"] == 2
        assert assembly_check["roundtrip"]=="verified"
        assert assembly_check["overlap_mm3"]<=.0001
        for n in ("print/01-base.stl","print/02-upper.stl","fit-coupon/01.stl","fit-coupon/02.stl"):
            m=tr.load(io.BytesIO(z.read(n)),file_type="stl")
            assert _one(m) and abs(m.bounds[0,2])<1e-5
        with zipfile.ZipFile(io.BytesIO(z.read("assembly.3mf"))) as package:
            assert package.testzip() is None
            xml=ET.fromstring(package.read("3D/3dmodel.model"))
            assert len(xml.findall(".//{*}item"))==2
            assert len(xml.findall(".//{*}base"))==2
    with pytest.raises(FileExistsError):write_bundle(r,dest)


@pytest.mark.parametrize("gap",[.1,.2,.3,.4])
def test_shared_fit_coupon_zero_overlap(gap):
    base,lid=_coupon(gap)
    for dz in [0,.10,.25,.5,1.,2.,3.,5.]:
        assert _intersect(base,lid.copy().apply_translation([0,0,3+dz]))<=.0001


def test_reject_colorless_malformed_and_color_ambiguity(tmp_path):
    m=color_block()
    x=SimpleNamespace(mesh=m.mesh,face_rgb=None)
    r=split(x,Config(samples=1024))
    assert r.report["reason"]=="no_source_colors"
    with pytest.raises(ValueError):write_bundle(r,tmp_path/"bad.zip")
    with pytest.raises(ValueError):split(m,Config(gap_mm=.01))
    m.face_rgb[:]=np.array([125,50,47],dtype=np.uint8)
    assert split(m,Config(samples=1024)).report["reason"]=="monochrome_source"


def test_bundle_refuses_shifted_assembly_even_when_stls_are_valid(tmp_path, monkeypatch):
    result = split(color_block(),Config(samples=1024))
    serialize = exporter.assembly_3mf
    def shifted(parts):
        first, second = parts
        moved = second.mesh.copy().apply_translation([0,0,-.5])
        return serialize([first, Part(moved,second.color,second.name)])
    monkeypatch.setattr(exporter,"assembly_3mf",shifted)
    path = tmp_path/"shifted.zip"
    with pytest.raises(ValueError,match="Assembly 3MF.*placement"):
        write_bundle(result,path)
    assert not path.exists()


def test_open_box_not_mistaken_for_printable():
    m=color_block()
    m.mesh.update_faces(np.arange(len(m.mesh.faces)-1))
    m.face_rgb=m.face_rgb[:-1]
    r=split(m,Config(samples=1024))
    assert r.report["reason"]=="single_volume_required"
    assert not r.parts


@pytest.mark.parametrize("axis",[0,1,2])
def test_color_seam_is_preserved_with_disconnected_vertex_indices(axis):
    source=color_block(axis=axis)
    triangles=source.mesh.triangles
    source.mesh=tr.Trimesh(triangles.reshape(-1,3),np.arange(triangles.size//3).reshape(-1,3),
                           process=False)
    r=split(source,Config(samples=4000))
    assert r.report["status"]=="accepted",r.report
    assert r.axis==axis
    assert r.report["score"]==1.0 and r.report["cut_source"]=="color_boundary"
    assert r.report["trajectory"]["max_overlap_mm3"]<=.0001


def test_seated_head_cannot_pass_through_retaining_plate():
    from colorsplit.engine import _sphere_cylinder, _verify_insertion, _bool
    # Head fits above the annular plate in its assembled pose, but cannot
    # traverse the bore. Seated disjointness alone would accept this pair.
    head = _sphere_cylinder(1.35, 1.6, 2.2, (0,0))
    plate = _bool("difference", tr.creation.box([8,8,.5]).apply_translation([0,0,1]),
                  _sphere_cylinder(.8, .6, 1.4, (0,0)))
    assert _intersect(head, plate) == 0
    assert _intersect(head, plate.copy().apply_translation([0,0,.9])) > 0
    assert _verify_insertion(head, plate, 0, 1.35, 2.2, (0,0), .25) is None


def test_shape_refusal_reports_which_direction_exceeded_limit(monkeypatch):
    from colorsplit import engine

    model = color_block()
    mesh = model.mesh
    # Simulate a repaired shell that fills a large hole in the source.
    keep = mesh.face_normals[:, 2] < 0.99
    model.mesh = tr.Trimesh(mesh.vertices.copy(), mesh.faces[keep], process=False)
    model.face_rgb = model.face_rgb[keep]
    config = Config(samples=2048, repair=True)
    prepared = engine._normalize(mesh, config.target_mm)
    monkeypatch.setattr(engine, "_prepared", lambda source, config: (prepared, "voxel_close_fill"))

    result = split(model, config)
    report = result.report
    assert report["reason"] == "shape_error_threshold"
    assert not result.parts
    assert report["shape_limit_mm"] == config.max_shape_error_mm
    directions = report["shape_directions"]
    assert directions["source_to_prepared"] == {
        "sample_count": 1024, "p95_mm": 0.0, "max_mm": 0.0, "samples_above_limit": 0,
    }
    added = directions["prepared_to_source"]
    assert added["sample_count"] == 2048
    assert added["samples_above_limit"] > 0
    assert added["p95_mm"] > config.max_shape_error_mm
    assert report["shape_p95_mm"] == added["p95_mm"]
    assert report["shape_sample_max_mm"] == added["max_mm"]
    assert report["shape_sample_count"] == 3072
