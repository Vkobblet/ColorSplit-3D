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
    assert report["voxel_refinement"]["used"] is False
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


def _block_with_open_patch(depth=0.0, half_width=0.30):
    model = color_block()
    mesh = model.mesh
    vertices = mesh.vertices.tolist()
    keep = mesh.face_normals[:, 2] < 0.99
    faces = mesh.faces[keep].tolist()
    outer = [
        int(np.flatnonzero(np.all(mesh.vertices == [x, y, 18], axis=1))[0])
        for x, y in [(-12, -12), (12, -12), (12, 12), (-12, 12)]
    ]
    inner = list(range(len(vertices), len(vertices) + 4))
    vertices.extend([
        [x, y, 18] for x, y in [
            (-half_width, -half_width), (half_width, -half_width),
            (half_width, half_width), (-half_width, half_width),
        ]
    ])

    def ring(first, second):
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
            faces.extend([(first[i], first[j], second[j]), (first[i], second[j], second[i])])

    ring(outer, inner)
    if depth:
        bottom = list(range(len(vertices), len(vertices) + 4))
        vertices.extend([[x, y, z - depth] for x, y, z in (vertices[i] for i in inner)])
        ring(inner, bottom)
    mesh = tr.Trimesh(vertices, faces, process=False)
    mesh.fix_normals()
    model.mesh = mesh
    model.face_rgb = np.where(mesh.triangles_center[:, 2, None] > 0, [248, 61, 72], [62, 102, 220]).astype("uint8")
    return model


def test_opt_in_closes_small_planar_patch_before_voxel_repair(tmp_path):
    model = _block_with_open_patch()
    assert not model.mesh.is_watertight
    strict = split(model, Config(samples=1024))
    assert strict.report["reason"] == "single_volume_required"

    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "local_planar_cap"
    assert result.report["shape_p95_mm"] < 1e-4
    assert all(_one(part.mesh) for part in result.parts)
    destination = tmp_path / "planar-patch.zip"
    write_bundle(result, destination)
    with zipfile.ZipFile(destination) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("depth,half_width", [(6, 0.30), (0, 1.5)])
def test_local_cap_skips_recess_and_large_loop(depth, half_width):
    from colorsplit.engine import _local_planar_cap, _normalize

    model = _block_with_open_patch(depth, half_width)
    work = _normalize(model.mesh, 65)
    assert _local_planar_cap(work, 1.7) is None


@pytest.mark.parametrize("radius,depth,midpoint,expected", [
    (.36, 0., None, True),
    (1., 0., None, False),
    (.36, .2, None, False),
    (.30, 0., -1., True),   # An extra vertex subdivides a straight side.
    (.30, 0., -.8, False),  # The same vertex forms a concave turn.
])
def test_local_cap_for_small_pentagonal_gap(radius, depth, midpoint, expected, tmp_path):
    from manifold3d import triangulate
    from colorsplit.engine import _local_planar_cap, _normalize

    model = color_block()
    mesh = model.mesh
    outer = np.array([[-12., -12.], [12., -12.], [12., 12.], [-12., 12.]])
    if midpoint is None:
        angles = np.arange(5) * (-2 * np.pi / 5)
        inner = radius * np.column_stack([np.cos(angles), np.sin(angles)])
    else:
        inner = radius * np.array([[-1., -1.], [-1., 1.], [1., 1.], [1., -1.], [0., midpoint]])
    ring_faces = triangulate([outer, inner])
    ring_vertices = np.column_stack([np.vstack([outer, inner]), [18.] * 4 + [18. - depth] * 5])
    ring = tr.Trimesh(ring_vertices, ring_faces, process=False)
    mesh.update_faces(mesh.face_normals[:, 2] < .99)
    model.mesh = tr.util.concatenate([mesh, ring])
    model.face_rgb = np.where(model.mesh.triangles_center[:, 2, None] > 0,
                              [248, 61, 72], [62, 102, 220]).astype("uint8")

    work = _normalize(model.mesh, 65)
    work.merge_vertices()
    assert np.count_nonzero(np.bincount(work.edges_unique_inverse) == 1) == 5
    assert _one(_local_planar_cap(work, 1.7)) == expected
    if not expected:
        return

    result = split(model, Config(repair=True, samples=1024))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "local_planar_cap"
    assert result.report["score"] == 1
    output = tmp_path / "pentagonal-gap.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


def _block_with_open_attachment(bottom_z):
    model = color_block()
    attachment = tr.creation.box([6, 6, 24 - bottom_z])
    attachment.apply_translation([0, 0, (24 + bottom_z) / 2])
    attachment.update_faces(attachment.face_normals[:, 2] > -0.99)
    model.mesh = tr.util.concatenate([model.mesh, attachment])
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (len(attachment.faces), 1))))
    return model


def test_repair_joins_component_with_buried_interface(tmp_path):
    model = _block_with_open_attachment(17.5)
    assert split(model, Config(samples=1024)).report["reason"] == "single_volume_required"
    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "buried_interface_union"
    assert result.report["shape_p95_mm"] < 1e-4
    assert result.report["score"] == 1.0
    assert all(_one(part.mesh) for part in result.parts)
    path = tmp_path / "attachment.zip"
    write_bundle(result, path)
    with zipfile.ZipFile(path) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("bottom_z,offset", [(18.1, 0.0), (18.0, 0.0), (17.5, 11.0)])
def test_buried_interface_repair_requires_complete_interior_attachment(bottom_z, offset):
    from colorsplit.engine import _buried_interface_union, _normalize

    model = _block_with_open_attachment(bottom_z)
    if offset:
        model.mesh.vertices[len(color_block().mesh.vertices):, 0] += offset
    work = _normalize(model.mesh, 65)
    assert _buried_interface_union(work) is None


def _block_with_split_seam(gap=0.004, missing_face=False):
    model = color_block()
    upper = model.mesh.triangles_center[:, 2] > 0
    halves = []
    for mask, shift in ((~upper, -gap / 2), (upper, gap / 2)):
        half = model.mesh.submesh([mask], append=True, repair=False)
        half.apply_translation([0, 0, shift])
        halves.append(half)
    if missing_face:
        halves[1].update_faces(halves[1].face_normals[:, 2] < 0.99)
    model.mesh = tr.util.concatenate(halves)
    model.face_rgb = np.vstack((model.face_rgb[~upper],
                               np.tile([248, 61, 72], (len(halves[1].faces), 1))))
    return model


def test_opt_in_welds_matching_numerical_seam(tmp_path):
    model = _block_with_split_seam()
    assert not model.mesh.is_watertight
    assert split(model, Config(samples=1024)).report["reason"] == "single_volume_required"

    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "paired_seam_weld"
    assert result.report["shape_p95_mm"] < 0.004
    assert result.report["score"] >= 0.999
    path = tmp_path / "joined.zip"
    write_bundle(result, path)
    with zipfile.ZipFile(path) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("gap,missing_face", [(0.02, False), (0.004, True)])
def test_seam_weld_requires_small_complete_boundary_pairs(gap, missing_face):
    from colorsplit.engine import _normalize, _repair_weld_seams

    model = _block_with_split_seam(gap, missing_face)
    assert _repair_weld_seams(_normalize(model.mesh, 65)) is None


def test_repair_unites_overlapping_closed_shells_exactly(tmp_path):
    model = color_block()
    attachment = tr.creation.box([6, 6, 6.5]).apply_translation([0, 0, 20.75])
    model.mesh = tr.util.concatenate([model.mesh, attachment])
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (len(attachment.faces), 1))))
    assert split(model, Config(samples=1024)).report["reason"] == "single_volume_required"

    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "overlapping_shell_union"
    assert result.report["shape_p95_mm"] < 1e-4
    assert result.report["score"] == 1.0
    path = tmp_path / "overlapping-shells.zip"
    write_bundle(result, path)
    with zipfile.ZipFile(path) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("size,center", [
    ([4, 4, 4], [0, 0, 0]),    # contained
    ([4, 4, 4], [14, 0, 0]),   # touching
    ([4, 4, 4], [14.5, 0, 0]), # disjoint
])
def test_closed_shell_union_requires_each_shell_to_overlap_and_contribute(size, center):
    from colorsplit.engine import _overlapping_shell_union

    block = color_block().mesh
    other = tr.creation.box(size).apply_translation(center)
    assert _overlapping_shell_union(tr.util.concatenate([block, other])) is None


@pytest.mark.parametrize("center,expected", [
    (25.5, True),
    (26., False),  # The third shell only touches.
    (26.5, False),
    (20., False),  # The third shell is contained.
])
def test_repair_three_overlapping_closed_shells(center, expected, tmp_path):
    from colorsplit.engine import _normalize, _overlapping_shell_union

    model = color_block()
    middle = tr.creation.box([6, 6, 6.5]).apply_translation([0, 0, 20.75])
    tip = tr.creation.box([4, 4, 4]).apply_translation([0, 0, center])
    model.mesh = tr.util.concatenate([model.mesh, middle, tip])
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (len(middle.faces) + len(tip.faces), 1))))
    result = _overlapping_shell_union(_normalize(model.mesh, 65))
    assert _one(result) == expected
    if not expected:
        return

    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "overlapping_shell_union"
    assert result.report["score"] == 1
    output = tmp_path / "three-shells.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


def test_three_shell_union_requires_exterior_volume_against_all_other_shells():
    from colorsplit.engine import _overlapping_shell_union

    shells = [tr.creation.box([6, 6, 6]).apply_translation([x, 0, 0]) for x in (-2, 0, 2)]
    assert _overlapping_shell_union(tr.util.concatenate(shells)) is None


def test_repair_four_closed_shells_with_connected_volume_overlap(tmp_path):
    model = color_block()
    extensions = [
        tr.creation.box([width, width, 4]).apply_translation([0, 0, z])
        for width, z in ((6, 19.5), (5, 23), (4, 26.5))
    ]
    model.mesh = tr.util.concatenate([model.mesh, *extensions])
    extra_faces = sum(len(mesh.faces) for mesh in extensions)
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (extra_faces, 1))))
    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "overlapping_shell_union"
    assert result.report["score"] == 1
    output = tmp_path / "four-shells.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


def test_four_shell_union_rejects_isolated_touching_shell():
    from colorsplit.engine import _bool, _intersect, _overlapping_shell_union

    overlapping = [tr.creation.box([6, 6, 6]).apply_translation(center)
                   for center in ((0, 0, 0), (2, 0, 0), (1, 2, 0))]
    touching = tr.creation.box([2, 2, 2]).apply_translation([0, 0, -4])
    assert all(_intersect(overlapping[i], overlapping[j]) > 0 for i, j in ((0, 1), (0, 2), (1, 2)))
    assert all(_intersect(shell, touching) == 0 for shell in overlapping)
    assert _one(_bool("union", *overlapping, touching))
    assert _overlapping_shell_union(tr.util.concatenate([*overlapping, touching])) is None


@pytest.mark.parametrize("support_x,expected", [(13., True), (13.5, False), (14., False)])
def test_buried_cap_can_span_overlapping_closed_hosts(support_x, expected, tmp_path):
    from colorsplit.engine import _buried_interface_union, _normalize

    model = color_block()
    support = tr.creation.box([3, 6, 3]).apply_translation([support_x, 0, 17.5])
    attachment = tr.creation.box([2, 4, 6.5]).apply_translation([12, 0, 20.75])
    attachment.update_faces(attachment.face_normals[:, 2] > -0.99)
    model.mesh = tr.util.concatenate([model.mesh, support, attachment])
    extra_faces = len(support.faces) + len(attachment.faces)
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (extra_faces, 1))))
    result = _buried_interface_union(_normalize(model.mesh, 65))
    assert _one(result) == expected
    if not expected:
        return

    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "buried_interface_union"
    assert result.report["score"] == 1
    output = tmp_path / "joined-hosts.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("offset, repaired", [(0, True), (11, False)])
def test_concave_buried_cap_requires_complete_coverage(offset, repaired):
    from colorsplit.engine import _buried_interface_union, _normalize

    host = color_block().mesh
    vertices = np.array([[-3, -3], [3, -3], [3, -1], [-1, -1], [-1, 3], [-3, 3]], float)
    faces = np.array([[0, 1, 3], [1, 2, 3], [0, 3, 5], [3, 4, 5]])
    arm = tr.creation.extrude_triangulation(vertices, faces, height=6.5)
    arm.update_faces(arm.face_normals[:, 2] > -0.99)
    arm.apply_translation([offset, 0, 17.5])
    work = _normalize(tr.util.concatenate([host, arm]), 65)

    result = _buried_interface_union(work)
    if repaired:
        assert _one(result)
        expected = (host.volume + 20 * 6) * (65 / 42)**3
        assert result.volume == pytest.approx(expected, rel=1e-6)
    else:
        assert result is None


def test_planar_cap_rejects_self_crossing_loop():
    from colorsplit.engine import _planar_cap_triangles

    loop = np.array([[0, 0, 0], [3, 2, 0], [0, 3, 0], [2, 0, 0]], float)
    assert _planar_cap_triangles(loop) is None


def test_repair_extends_complete_interface_within_shape_budget(tmp_path):
    model = _block_with_open_attachment(18.2)
    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "bounded_interface_extension"
    assert result.report["shape_directions"]["prepared_to_source"]["max_mm"] < 1.0
    assert result.report["shape_p95_mm"] < result.report["shape_limit_mm"]
    assert result.report["score"] == 1.0
    path = tmp_path / "extended.zip"
    write_bundle(result, path)
    with zipfile.ZipFile(path) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("base_z,offset,limit", [(18.2, 11, 1), (19, 0, 1), (18.2, 0, 0.2)])
def test_interface_extension_requires_full_contact_within_bound(base_z, offset, limit):
    from colorsplit.engine import _buried_interface_union, _normalize

    model = _block_with_open_attachment(base_z)
    model.mesh.vertices[len(color_block().mesh.vertices):, 0] += offset
    assert _buried_interface_union(_normalize(model.mesh, 65), max_extension=limit) is None


def test_interface_extension_skips_rim_below_surrounding_surface():
    from colorsplit.engine import _buried_interface_union, _normalize

    recessed = _block_with_open_patch(depth=6).mesh
    body = tr.creation.box([6, 6, 6]).apply_translation([0, 0, 15.2])
    work = _normalize(tr.util.concatenate([recessed, body]), 65)
    assert _buried_interface_union(work, max_extension=1.0) is None


@pytest.mark.parametrize("distance, lateral, succeeds", [(0.2, 0, True), (1.1, 0, False), (0.2, 4, False)])
def test_thin_interface_receiver_has_feasible_bounded_sweep(distance, lateral, succeeds):
    from colorsplit.engine import _buried_interface_union

    arm = tr.creation.box([6, 6, 8]).apply_translation([0, 0, 4])
    arm.update_faces(arm.face_normals[:, 2] > -0.99)
    target = tr.creation.box([10, 10, 0.2]).apply_translation([lateral, 0, -distance - 0.1])
    result = _buried_interface_union(tr.util.concatenate([arm, target]), max_extension=1.0)
    assert _one(result) == succeeds
    if succeeds:
        assert result.bounds[0, 2] == pytest.approx(-0.4, abs=1e-6)


def _grooved_block_with_open_corner():
    from colorsplit.engine import _bool, _box_cut

    body = tr.creation.box([24, 24, 32]).apply_translation([0, 0, 16])
    groove = tr.creation.box([1.9, 26, 9]).apply_translation([0, 0, 31.5])
    nick = tr.creation.box([.6, .6, .6]).apply_translation([11.9, 11.9, 31.9])
    solid = _bool("difference", body, groove, nick)
    bands = [_box_cut(solid, 16, lower=lower) for lower in (True, False)]
    for band in bands:
        band.update_faces(~np.all(np.isclose(band.triangles[:, :, 2], 16), axis=1))
    mesh = tr.util.concatenate(bands)
    centers = mesh.triangles_center
    # Open a small nonplanar corner defect without removing the groove.
    mesh.update_faces(~np.all(centers > [11.5, 11.5, 31.5], axis=1))
    mesh.remove_unreferenced_vertices()
    assert not mesh.is_watertight
    colors = np.where(mesh.triangles_center[:, 2, None] > 16, [248, 61, 72], [62, 102, 220])
    return SimpleNamespace(mesh=mesh, face_rgb=colors, warnings=[])


def test_voxel_fill_preserves_groove_when_raster_already_encloses_body(tmp_path):
    model = _grooved_block_with_open_corner()
    strict = split(model, Config(target_mm=32, samples=1024))
    assert strict.report["reason"] == "single_volume_required"

    result = split(model, Config(target_mm=32, samples=1024, repair=True))
    assert result.report["normalization_method"] == "voxel_fill", result.report
    assert result.report["status"] == "accepted", result.report
    assert "voxel_refinement" not in result.report
    assert result.report["shape_directions"]["source_to_prepared"]["p95_mm"] < .8
    hits, _, _ = result.source.ray.intersects_location([[0, 0, 34]], [[0, 0, -1]], multiple_hits=False)
    assert len(hits) == 1 and hits[0, 2] < 29.0
    destination = tmp_path / "retained-groove.zip"
    write_bundle(result, destination)
    with zipfile.ZipFile(destination) as bundle:
        report = json.loads(bundle.read("report.json"))
    assert report["assembly_roundtrip"]["overlap_mm3"] == 0


def test_voxel_repair_keeps_closing_when_raw_shell_leaks():
    from colorsplit.engine import _normalize, _prepared

    model = _block_with_open_patch(depth=4, half_width=.6)
    cfg = Config(samples=1024, repair=True)
    volume, method = _prepared(_normalize(model.mesh, cfg.target_mm), cfg)
    assert method == "voxel_close_fill"
    assert _one(volume)


def test_voxel_shape_retry_keeps_the_full_limit_and_exports_a_finer_body(tmp_path):
    model = _grooved_block_with_open_corner()
    config = Config(target_mm=32, samples=1024, repair=True, max_shape_error_mm=.65)
    result = split(model, config)
    assert result.report["status"] == "accepted", result.report
    refinement = result.report["voxel_refinement"]
    assert refinement["used"]
    assert refinement["initial_shape_p95_mm"] > config.max_shape_error_mm
    assert refinement["pitch_mm"] < config.repair_pitch_mm
    assert result.report["shape_limit_mm"] == config.max_shape_error_mm
    assert result.report["shape_p95_mm"] <= config.max_shape_error_mm
    destination = tmp_path / "refined-groove.zip"
    write_bundle(result, destination)
    with zipfile.ZipFile(destination) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("limit,accepts", [(.45, True), (.35, False)])
def test_voxel_refinement_can_trade_error_between_directions(limit, accepts, tmp_path):
    model = _grooved_block_with_open_corner()
    config = Config(target_mm=28, samples=1024, repair=True,
                    repair_pitch_mm=.65, max_shape_error_mm=limit)
    result = split(model, config)
    refinement = result.report["voxel_refinement"]
    assert refinement["initial_shape_p95_mm"] > limit
    assert refinement["shape_p95_mm"] == pytest.approx(.3833, abs=.001)
    assert refinement["used"] is accepts
    if not accepts:
        assert result.report["reason"] == "shape_error_threshold"
        assert not result.parts
        return

    assert result.report["status"] == "accepted", result.report
    assert result.report["shape_p95_mm"] <= config.max_shape_error_mm
    destination = tmp_path / "refinement-tradeoff.zip"
    write_bundle(result, destination)
    with zipfile.ZipFile(destination) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("attachment_x,slot_xy,expect_union,unmeasured", [
    (-5., (1.6, .25), True, False),
    (0., (1.6, .25), False, False),  # The pocket crosses the cap.
    (0., (3.75, 3.75), True, False),  # One small corner needs deeper certification.
    (0., (3.72, 3.72), False, False),  # A closer pocket exhausts the added depth.
    (0., (1.6, .25), False, True),
])
def test_buried_cap_requires_clearance_from_concave_host_boundary(
    monkeypatch, attachment_x, slot_xy, expect_union, unmeasured,
):
    from colorsplit import engine
    from colorsplit.engine import _bool, _buried_interface_union, _one

    if unmeasured:
        monkeypatch.setattr(engine, "_closest", lambda mesh, points: (np.full(len(points), np.inf), None))

    body = tr.creation.box([24, 24, 30]).apply_translation([0, 0, 15])
    slot = tr.creation.box([1.4, 1.4, 32]).apply_translation([*slot_xy, 15])
    host = _bool("difference", body, slot)
    assert host.is_volume and not host.is_convex
    attachment = tr.creation.box([6, 6, 8]).apply_translation([attachment_x, 0, 32])
    attachment.update_faces(attachment.face_normals[:, 2] > -0.99)
    attachment.remove_unreferenced_vertices()
    # Even the cap that spans the internal slot has all rim vertices inside.
    rim = attachment.vertices[attachment.vertices[:, 2] == 28]
    assert host.contains(rim).all()
    result = _buried_interface_union(tr.util.concatenate((host, attachment)))
    if expect_union:
        assert result is not None and _one(result)
        assert result.bounds[1, 2] == pytest.approx(36)
        assert not result.contains([[*slot_xy, 29.5]])[0]
    else:
        assert result is None



@pytest.mark.parametrize("bottom_z,slot_x,expected", [
    (18.2, 6, True),
    (19.0, 6, False),
    (18.2, 1.2, False),
])
def test_bounded_rim_extension_requires_full_concave_host_coverage(bottom_z, slot_x, expected, tmp_path):
    from colorsplit.engine import _bool, _buried_interface_union, _normalize

    model = _block_with_open_attachment(bottom_z)
    original = color_block().mesh
    pocket = tr.creation.box([1.4, 1.4, 10]).apply_translation([slot_x, 0, 18])
    host = _bool("difference", original, pocket)
    assert _one(host) and not host.is_convex
    attachment = model.mesh.submesh([np.arange(len(original.faces), len(model.mesh.faces))], append=True)
    model.mesh = tr.util.concatenate([host, attachment])
    model.face_rgb = np.where(model.mesh.triangles_center[:, 2, None] > 0,
                              [248, 61, 72], [62, 102, 220]).astype("uint8")
    work = _normalize(model.mesh, 65)
    assert _buried_interface_union(work) is None

    repaired = _buried_interface_union(work, max_extension=1.0)
    if not expected:
        assert repaired is None
        return

    assert repaired is not None and _one(repaired)
    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "bounded_interface_extension"
    assert result.report["shape_directions"]["prepared_to_source"]["max_mm"] < 1.0
    assert result.report["score"] == 1
    output = tmp_path / "concave-extension.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


def _subdivided_seam_block(gap, missing_face, offset=0.):
    model = _block_with_split_seam(gap, missing_face)
    mesh = model.mesh
    seam = np.isclose(mesh.vertices[:, 2], gap / 2)
    face_id = np.flatnonzero(seam[mesh.faces].sum(axis=1) == 2)[0]
    face = mesh.faces[face_id]
    start = next(i for i in range(3) if seam[face[i]] and seam[face[(i+1) % 3]])
    a, b, tip = np.roll(face, -start)
    new_vertices = np.array([(2*mesh.vertices[a]+mesh.vertices[b])/3,
                             (mesh.vertices[a]+2*mesh.vertices[b])/3])
    if offset:
        across = np.cross(mesh.vertices[b] - mesh.vertices[a], [0, 0, 1])
        new_vertices += offset * across / np.linalg.norm(across)
    i = len(mesh.vertices)
    model.mesh = tr.Trimesh(np.vstack((mesh.vertices, new_vertices)),
                            np.vstack((np.delete(mesh.faces, face_id, axis=0),
                                       [[a, i, tip], [i, i+1, tip], [i+1, b, tip]])),
                            process=False)
    model.face_rgb = np.vstack((np.delete(model.face_rgb, face_id, axis=0),
                                np.repeat(model.face_rgb[face_id:face_id+1], 3, axis=0)))
    return model


@pytest.mark.parametrize("gap,missing_face,expected", [
    (.004, False, True), (.02, False, False), (.004, True, False),
])
def test_seam_weld_conforms_one_to_many_boundary(gap, missing_face, expected, tmp_path):
    from colorsplit.engine import _normalize, _repair_weld_seams

    model = _subdivided_seam_block(gap, missing_face)
    repaired = _repair_weld_seams(_normalize(model.mesh, 65))
    if expected:
        assert repaired is not None and _one(repaired)
        result = split(model, Config(repair=True, samples=1024))
        assert result.report["status"] == "accepted", result.report
        assert result.report["normalization_method"] == "paired_seam_weld"
        assert result.report["shape_p95_mm"] < .004
        destination = tmp_path / "conformed-seam.zip"
        write_bundle(result, destination)
        with zipfile.ZipFile(destination) as bundle:
            assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0
    else:
        assert repaired is None


@pytest.mark.parametrize("offset,missing_face", [(0., False), (.002, False), (0., True)])
def test_coincident_seam_conforms_without_closing_real_holes(offset, missing_face, tmp_path):
    model = _subdivided_seam_block(0., missing_face, offset)
    if offset or missing_face:
        from colorsplit.engine import _normalize, _repair_coincident_seams

        work = _normalize(model.mesh, 65)
        work.merge_vertices(merge_tex=True, merge_norm=True)
        assert _repair_coincident_seams(work) is None
        return
    result = split(model, Config(repair=True, samples=1024))
    assert result.report["normalization_method"] == "coincident_seam_weld", result.report
    assert result.report["status"] == "accepted", result.report
    assert result.report["shape_p95_mm"] < 1e-5
    output = tmp_path / "coincident-seam.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        report = json.loads(bundle.read("report.json"))
    assert report["assembly_roundtrip"]["overlap_mm3"] == 0


def _block_with_shared_triangle_seams(side_count, offset=0.):
    model = color_block()
    vertices = model.mesh.vertices.tolist()
    faces = model.mesh.faces.tolist()
    colors = model.face_rgb.tolist()
    coarse = faces[0]
    for side in range(side_count):
        start, end = coarse[side], coarse[(side + 1) % 3]
        face_id, face_side = next(
            (index, i) for index, face in enumerate(faces)
            for i in range(3) if face[i] == end and face[(i + 1) % 3] == start
        )
        tip = faces[face_id][(face_side + 2) % 3]
        midpoint = (model.mesh.vertices[start] + model.mesh.vertices[end]) / 2
        if side == 0:
            midpoint += offset * model.mesh.face_normals[face_id]
        split_vertex = len(vertices)
        vertices.append(midpoint.tolist())
        faces[face_id] = [end, split_vertex, tip]
        faces.append([split_vertex, start, tip])
        colors.append(colors[face_id])
    model.mesh = tr.Trimesh(vertices, faces, process=False)
    model.face_rgb = np.array(colors, dtype=np.uint8)
    return model


@pytest.mark.parametrize("side_count,offset", [(2, 0.), (3, 0.), (2, .002)])
def test_coincident_seams_share_coarse_triangle(side_count, offset, tmp_path, monkeypatch):
    from colorsplit import engine

    model = _block_with_shared_triangle_seams(side_count, offset)
    work = engine._normalize(model.mesh, 65)
    incidence = np.bincount(work.edges_unique_inverse)
    boundary = work.edges_unique[incidence == 1]
    assert len(boundary) == 3 * side_count
    assert np.bincount(boundary.ravel()).max() == 4
    validate = engine._validate_weld

    def validate_without_vertex_displacement(candidate):
        np.testing.assert_array_equal(candidate.vertices, work.vertices)
        assert candidate.is_watertight
        return validate(candidate)

    with monkeypatch.context() as patch:
        patch.setattr(engine, "_validate_weld", validate_without_vertex_displacement)
        stitched = engine._repair_coincident_seams(work)
    if offset:
        assert stitched is None
        return
    assert stitched is not None and _one(stitched)
    reference = engine._normalize(color_block().mesh, 65)
    assert stitched.volume == pytest.approx(reference.volume)
    assert stitched.area == pytest.approx(reference.area)
    result = split(model, Config(repair=True, samples=1024))
    assert result.report["normalization_method"] == "coincident_seam_weld", result.report
    assert result.report["status"] == "accepted", result.report
    assert result.report["shape_p95_mm"] == 0
    assert result.report["score"] == 1
    output = tmp_path / "shared-triangle-seams.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        report = json.loads(bundle.read("report.json"))
    assert report["assembly_roundtrip"]["source_region_witnesses"] == side_count
    assert report["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("side_count,gap,expected", [(2, .004, True), (3, .004, True), (2, .02, False)])
def test_numerical_seams_subdivide_multiple_sides_of_a_triangle(side_count, gap, expected):
    from colorsplit.engine import _normalize, _repair_weld_seams

    model = _block_with_shared_triangle_seams(side_count)
    mesh = model.mesh
    faces = mesh.faces.copy()
    triangle = mesh.triangles[0] + gap * mesh.face_normals[0]
    faces[0] = np.arange(len(mesh.vertices), len(mesh.vertices) + 3)
    model.mesh = tr.Trimesh(np.vstack((mesh.vertices, triangle)), faces, process=False)
    repaired = _repair_weld_seams(_normalize(model.mesh, 65))
    assert _one(repaired) == expected
    if expected:
        result = split(model, Config(samples=1024, repair=True))
        assert result.report["status"] == "accepted", result.report
        assert result.report["normalization_method"] == "paired_seam_weld"
        assert result.report["shape_p95_mm"] < .01


@pytest.mark.parametrize("offset,expected", [(4e-9, True), (1e-8, False)])
def test_coincident_seam_measures_short_edge_against_long_edge(offset, expected):
    from colorsplit.engine import _normalize, _repair_coincident_seams

    model = _block_with_shared_triangle_seams(1, offset)
    work = _normalize(model.mesh, 65)
    repaired = _repair_coincident_seams(work)
    assert _one(repaired) == expected
    if expected:
        result = split(model, Config(repair=True, samples=1024))
        assert result.report["status"] == "accepted", result.report
        assert result.report["normalization_method"] == "coincident_seam_weld"
        assert result.report["shape_p95_mm"] < 1e-5


@pytest.mark.parametrize("offset", [0., .002])
def test_coincident_seam_subdivided_on_both_sides(offset, tmp_path):
    from colorsplit.engine import _normalize, _repair_coincident_seams

    model = _block_with_shared_triangle_seams(1)
    mesh = model.mesh
    a, b, tip = mesh.faces[0]
    vertex = (3 * mesh.vertices[a] + mesh.vertices[b]) / 4
    vertex += offset * mesh.face_normals[0]
    i = len(mesh.vertices)
    faces = np.vstack((mesh.faces, [i, b, tip]))
    faces[0] = [a, i, tip]
    model.mesh = tr.Trimesh(np.vstack((mesh.vertices, vertex)), faces, process=False)
    model.face_rgb = np.vstack((model.face_rgb, model.face_rgb[0]))

    work = _normalize(model.mesh, 65)
    assert np.count_nonzero(np.bincount(work.edges_unique_inverse) == 1) == 4
    stitched = _repair_coincident_seams(work)
    if offset:
        assert stitched is None
        return
    assert stitched is not None and _one(stitched)
    result = split(model, Config(repair=True, samples=1024))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "coincident_seam_weld"
    assert result.report["shape_p95_mm"] == 0
    assert result.report["score"] == 1
    path = tmp_path / "seam-with-two-partitions.zip"
    write_bundle(result, path)
    with zipfile.ZipFile(path) as bundle:
        roundtrip = json.loads(bundle.read("report.json"))["assembly_roundtrip"]
    assert roundtrip["roundtrip"] == "verified"
    assert roundtrip["overlap_mm3"] == 0


@pytest.mark.parametrize("bottom_z", [17.999996, 18.000004])
def test_interface_extension_seats_grazing_rim_with_low_clearance(bottom_z, tmp_path):
    from colorsplit.engine import _buried_interface_union, _normalize

    model = _block_with_open_attachment(bottom_z)
    vertices = model.mesh.vertices[len(color_block().mesh.vertices):]
    # One side of the sloped rim grazes the receiver, from either side of its roof.
    vertices[:, 2] -= (vertices[:, 0] + 3) / 24
    work = _normalize(model.mesh, 65)
    assert _buried_interface_union(work) is None
    assert _buried_interface_union(work, max_extension=1e-6) is None
    assert _one(_buried_interface_union(work, max_extension=1.0))
    crossing = work.copy()
    crossing.vertices[len(color_block().mesh.vertices):, 2] += 2e-5
    assert _buried_interface_union(crossing, max_extension=1.0) is None

    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "bounded_interface_extension"
    assert result.report["shape_directions"]["prepared_to_source"]["p95_mm"] < 1e-4
    assert result.report["score"] == 1
    output = tmp_path / "grazing-interface.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        report = json.loads(bundle.read("report.json"))
    assert report["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("bottom_z, expected", [(23.5, True), (24.2, False)])
def test_buried_interface_can_use_a_validated_repaired_host(bottom_z, expected, tmp_path):
    from colorsplit.engine import _buried_interface_union, _normalize

    model = _block_with_open_attachment(17.5)
    upper = tr.creation.box([3, 3, 6]).apply_translation([0, 0, bottom_z + 3])
    upper.update_faces(upper.face_normals[:, 2] > -0.99)
    model.mesh = tr.util.concatenate([model.mesh, upper])
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (len(upper.faces), 1))))
    work = _normalize(model.mesh, 65)

    repaired = _buried_interface_union(work)
    if not expected:
        assert repaired is None
        return
    assert repaired is not None and _one(repaired)
    assert repaired.bounds[1, 2] == pytest.approx(65)
    assert repaired.volume == pytest.approx((color_block().mesh.volume + 216 + 49.5) * (65 / 47.5)**3, rel=1e-6)
    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "buried_interface_union"
    assert result.report["shape_p95_mm"] < 1e-4
    assert result.report["score"] == 1
    output = tmp_path / "staged-attachments.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        roundtrip = json.loads(bundle.read("report.json"))["assembly_roundtrip"]
    assert roundtrip["roundtrip"] == "verified"
    assert roundtrip["overlap_mm3"] == 0


@pytest.mark.parametrize("bottom,bridge_top,sweep,expected", [
    (23.5, 29.5, 0., True),
    (23.5, 28.5, 0., False),
    (23.5, 28., 0., False),
    (23.5, 28.25, 1., True),
    (23.5, 27.5, 1., False),  # Outside the sweep limit.
    (24.25, 28.25, 1., True),   # Both rims can seat within the limit.
    (24.25, 27.5, 1., False),  # Only one of the gaps is within the limit.
])
def test_pending_bridge_can_join_two_validated_supports(bottom, bridge_top, sweep, expected, tmp_path):
    from colorsplit.engine import _buried_interface_union, _normalize

    model = _block_with_open_attachment(17.5)
    upper = tr.creation.box([9, 9, 5]).apply_translation([0, 0, 31])
    bridge = tr.creation.box([3, 3, bridge_top - bottom]).apply_translation(
        [0, 0, (bridge_top + bottom) / 2]
    )
    bridge.update_faces(np.abs(bridge.face_normals[:, 2]) < .99)
    model.mesh = tr.util.concatenate([model.mesh, upper, bridge])
    extra_faces = len(upper.faces) + len(bridge.faces)
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (extra_faces, 1))))

    repaired = _buried_interface_union(_normalize(model.mesh, 65), max_extension=sweep)
    assert _one(repaired) == expected
    if not expected:
        return

    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    method = "bounded_interface_extension" if sweep else "buried_interface_union"
    assert result.report["normalization_method"] == method
    assert result.report["score"] == 1
    output = tmp_path / "pending-bridge.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("bottom_z,offset,expected", [
    (24.2, 0, True),
    (25.0, 0, False),
    (24.2, 2, False),
])
def test_staged_bounded_extension_requires_verified_support(bottom_z, offset, expected, tmp_path):
    from colorsplit.engine import _buried_interface_union, _normalize

    model = _block_with_open_attachment(17.5)
    upper = tr.creation.box([3, 3, 6]).apply_translation([offset, 0, bottom_z + 3])
    upper.update_faces(upper.face_normals[:, 2] > -0.99)
    model.mesh = tr.util.concatenate([model.mesh, upper])
    model.face_rgb = np.vstack((model.face_rgb, np.tile([248, 61, 72], (len(upper.faces), 1))))
    work = _normalize(model.mesh, 65)

    assert _buried_interface_union(work) is None
    repaired = _buried_interface_union(work, max_extension=1.0)
    if not expected:
        assert repaired is None
        return

    assert _one(repaired)
    result = split(model, Config(samples=1024, repair=True))
    assert result.report["status"] == "accepted", result.report
    assert result.report["normalization_method"] == "bounded_interface_extension"
    assert result.report["shape_directions"]["prepared_to_source"]["max_mm"] < 1.0
    assert result.report["score"] == 1
    output = tmp_path / "staged-bounded-extension.zip"
    write_bundle(result, output)
    with zipfile.ZipFile(output) as bundle:
        roundtrip = json.loads(bundle.read("report.json"))["assembly_roundtrip"]
    assert roundtrip["roundtrip"] == "verified"
    assert roundtrip["overlap_mm3"] == 0


@pytest.mark.parametrize("bottom_z,offset,expected", [
    (18.2, 0, True),
    (19.0, 0, False),
    (18.2, 3, False),
])
def test_extension_can_land_on_thin_concave_support(bottom_z, offset, expected, tmp_path):
    from colorsplit.engine import _bool, _buried_interface_union, _normalize

    original = color_block().mesh
    tunnel = tr.creation.box([26, 8, 3]).apply_translation([0, 0, 16.2])
    host = _bool("difference", original, tunnel)
    # A gap in the thin roof only affects the offset negative control.
    opening = tr.creation.box([2, 2, 3]).apply_translation([0, 4.0, 18])
    host = _bool("difference", host, opening)
    assert _one(host) and not host.is_convex
    attachment = tr.creation.box([2, 2, 24 - bottom_z]).apply_translation(
        [0, offset, (24 + bottom_z) / 2]
    )
    attachment.update_faces(attachment.face_normals[:, 2] > -0.99)
    mesh = tr.util.concatenate([host, attachment])
    rgb = np.where(mesh.triangles_center[:, 2, None] > 0, [248, 61, 72], [62, 102, 220])
    model = SimpleNamespace(mesh=mesh, face_rgb=rgb.astype("uint8"), warnings=[])

    work = _normalize(mesh, 65)
    assert _buried_interface_union(work) is None
    result = _buried_interface_union(work, max_extension=1)
    if not expected:
        assert result is None
        return

    assert _one(result)
    split_result = split(model, Config(samples=1024, repair=True))
    assert split_result.report["status"] == "accepted", split_result.report
    assert split_result.report["normalization_method"] == "bounded_interface_extension"
    assert split_result.report["score"] == 1
    output = tmp_path / "thin-concave-extension.zip"
    write_bundle(split_result, output)
    with zipfile.ZipFile(output) as bundle:
        assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("reject_direct", [False, True])
def test_voxel_repair_checks_direct_fill_after_closed_candidate_rejection(monkeypatch, reject_direct):
    from colorsplit import engine

    original = engine._voxel_volume
    attempts = []

    def reconstruct(filled, pitch, origin):
        attempts.append((pitch, filled))
        if len(attempts) == 1 or reject_direct:
            return None
        return original(filled, pitch, origin)

    monkeypatch.setattr(engine, "_voxel_volume", reconstruct)
    result = split(_grooved_block_with_open_corner(), Config(target_mm=32, samples=1024, repair=True))
    assert not np.array_equal(attempts[0][1], attempts[1][1])
    if reject_direct:
        assert {pitch for pitch, _ in attempts} == {.85, .85 * 2 / 3}
        assert result.report["reason"] == "repair_not_single_solid"
        assert not result.report["voxel_refinement"]["used"]
    else:
        assert len(attempts) == 2
        assert result.report["normalization_method"] == "voxel_fill"
        assert result.report["status"] == "accepted"
        assert all(_one(part.mesh) for part in result.parts)


def test_voxel_refinement_retries_topology_rejection(monkeypatch):
    from colorsplit import engine

    original = engine._prepared
    pitches = []

    def prepare(source, cfg):
        pitches.append(cfg.repair_pitch_mm)
        if len(pitches) == 1:
            return None, "repair_not_single_solid"
        return original(source, cfg)

    monkeypatch.setattr(engine, "_prepared", prepare)
    config = Config(target_mm=32, samples=1024, repair=True)
    result = split(_grooved_block_with_open_corner(), config)
    assert pitches == pytest.approx([.85, .85 * 2 / 3])
    assert result.report["status"] == "accepted", result.report
    refinement = result.report["voxel_refinement"]
    assert refinement["initial_method"] == "repair_not_single_solid"
    assert refinement["used"]
    assert refinement["shape_p95_mm"] <= config.max_shape_error_mm
    assert all(_one(part.mesh) for part in result.parts)


@pytest.mark.parametrize("measurement", ["forward", "reverse", "negative_face", "high_face", "forward_error", "reverse_error"])
def test_split_refuses_unavailable_shape_measurement(monkeypatch, measurement):
    from colorsplit import engine

    closest = engine._closest
    calls = 0

    def unavailable(mesh, points):
        nonlocal calls
        calls += 1
        if (calls, measurement) == (1, "forward_error"):
            raise ValueError("Injected forward proximity failure")
        if (calls, measurement) == (2, "reverse_error"):
            raise RuntimeError("Injected reverse proximity failure")
        distances, faces = closest(mesh, points)
        if (calls, measurement) in {(1, "forward"), (2, "reverse")}:
            distances[0] = np.nan
        if calls == 1 and measurement in {"negative_face", "high_face"}:
            faces[0] = -1 if measurement == "negative_face" else len(mesh.faces)
        return distances, faces

    monkeypatch.setattr(engine, "_closest", unavailable)
    result = split(color_block(), Config(samples=1024))
    assert result.report["status"] == "refused"
    assert result.report["reason"] == "shape_measurement_unavailable"
    assert not result.parts
    json.dumps(result.report, allow_nan=False)


@pytest.mark.parametrize("error", [ValueError, RuntimeError])
def test_voxel_screen_keeps_closing_fallback_on_proximity_error(monkeypatch, error):
    from colorsplit import engine

    screen = engine._voxel_fill_is_closer
    attempts = []

    def fail(*args):
        raise error("Injected voxel screen proximity error")

    def screen_with_failure(source, direct, closed):
        attempts.append(closed)
        with monkeypatch.context() as scoped:
            scoped.setattr(engine, "_closest", fail)
            return screen(source, direct, closed)

    monkeypatch.setattr(engine, "_voxel_fill_is_closer", screen_with_failure)
    work, method = engine._prepared(_grooved_block_with_open_corner().mesh, Config(repair=True))
    assert attempts and work is attempts[0]
    assert method == "voxel_close_fill"
    assert _one(work)


@pytest.mark.parametrize("query", range(4), ids=["direct-forward", "direct-reverse", "closed-forward", "closed-reverse"])
def test_voxel_screen_keeps_closing_fallback_on_nonfinite_distance(monkeypatch, query):
    from colorsplit import engine

    distances = [np.full(1024, value) for value in (1.0, 1.0, 2.0, 2.0)]
    distances[query][0] = np.inf
    results = iter(distances)
    monkeypatch.setattr(engine, "_closest", lambda mesh, points: (next(results), None))

    source = color_block().mesh
    assert not engine._voxel_fill_is_closer(source, source.copy(), source.copy())


def test_bundle_removes_destination_after_close_failure(monkeypatch, tmp_path):
    from contextlib import contextmanager
    from pathlib import Path

    result = split(color_block(), Config(samples=1024))
    assert result.report["status"] == "accepted"
    destination = tmp_path / "retry.zip"
    open_path = Path.open

    @contextmanager
    def fail_on_close(path, mode):
        with open_path(path, mode) as handle:
            yield handle
        raise OSError("Injected destination flush error")

    def open_with_failure(path, mode="r", *args, **kwargs):
        if path == destination and mode == "xb":
            return fail_on_close(path, mode)
        return open_path(path, mode, *args, **kwargs)

    with monkeypatch.context() as scoped:
        scoped.setattr(Path, "open", open_with_failure)
        with pytest.raises(OSError, match="Injected destination flush error"):
            write_bundle(result, destination)
    assert not list(tmp_path.iterdir())

    write_bundle(result, destination)
    with zipfile.ZipFile(destination) as bundle:
        assert bundle.testzip() is None
