import io
import json
import struct
import zipfile

import numpy as np
from PIL import Image
import pytest
import trimesh

from colorsplit.io import load_model


def test_stl_does_not_invent_gray(tmp_path):
    p = tmp_path / "cube.stl"
    trimesh.creation.box(extents=[2, 4, 6]).export(p)
    m = load_model(p)
    assert m.face_rgb is None
    assert len(m.mesh.faces) == 12
    np.testing.assert_allclose(m.mesh.extents, [2, 4, 6])


def test_ply_declared_vertex_color_and_no_default(tmp_path):
    for colored in (False, True):
        m = trimesh.creation.box()
        if colored:
            m.visual.vertex_colors = np.tile([5, 120, 240, 255], (len(m.vertices), 1))
        p = tmp_path / "fixture.ply"
        m.export(p)
        out = load_model(p)
        if colored:
            assert out.face_rgb.dtype == np.uint8
            np.testing.assert_array_equal(out.face_rgb, np.tile([5, 120, 240], (12, 1)))
        else:
            assert out.face_rgb is None


def test_obj_uses_local_texture(tmp_path):
    p = tmp_path / "model.obj"
    p.write_text("mtllib texture.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nvt .1 .1\nvt .2 .1\nvt .1 .2\nusemtl skin\nf -3/1 -2/2 -1/3\n")
    (tmp_path / "texture.mtl").write_text("newmtl skin\nKd 1 0 0\nmap_Kd sample.png\n")
    Image.new("RGB", (4, 4), (5, 50, 200)).save(tmp_path / "sample.png")
    m = load_model(p)
    np.testing.assert_array_equal(m.face_rgb, [[5, 50, 200]])


@pytest.mark.parametrize("u,v,expected", [
    (-1e-18, 0., [255, 255, 0]),
    (0., -1e-18, [255, 0, 0]),
    (-1e-18, -1e-18, [0, 0, 255]),
    (-1., -1., [0, 255, 0]),
])
def test_obj_repeat_uv_just_below_zero_uses_last_texel(u, v, expected, tmp_path):
    source = tmp_path / "repeat.obj"
    source.write_text(
        f"mtllib atlas.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nvt {u} {v}\n"
        "usemtl atlas\nf 1/1 2/1 3/1\n"
    )
    (tmp_path / "atlas.mtl").write_text("newmtl atlas\nmap_Kd atlas.png\n")
    atlas = np.array([[[255, 0, 0], [0, 0, 255]], [[0, 255, 0], [255, 255, 0]]], dtype=np.uint8)
    Image.fromarray(atlas).save(tmp_path / "atlas.png")

    np.testing.assert_array_equal(load_model(source).face_rgb, [expected])


@pytest.mark.parametrize("filename", ["../outside.mtl", "https://example.invalid/x.mtl", "/tmp/x.mtl"])
def test_obj_rejects_external_resources(tmp_path, filename):
    p = tmp_path / "model.obj"
    p.write_text(f"mtllib {filename}\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    with pytest.raises(ValueError, match="references|escapes"):
        load_model(p)


def test_glb_instancing_and_material(tmp_path):
    geometry = trimesh.creation.box()
    geometry.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(baseColorFactor=[1.0, 0.0, 0.0, 1.0])
    )
    s = trimesh.Scene()
    s.add_geometry(geometry, node_name="A", geom_name="shape")
    tf = np.eye(4); tf[0, 3] = 3
    s.graph.update(frame_to="B", frame_from=s.graph.base_frame, matrix=tf, geometry="shape")
    p = tmp_path / "scene.glb"
    p.write_bytes(s.export(file_type="glb"))
    m = load_model(p)
    assert len(m.mesh.faces) == 24
    np.testing.assert_allclose(m.mesh.extents, [4000, 1000, 1000])
    np.testing.assert_array_equal(m.face_rgb, np.tile([255, 0, 0], (24, 1)))


def test_glb_without_color(tmp_path):
    p = tmp_path / "plain.glb"
    p.write_bytes(trimesh.Scene(trimesh.creation.box()).export(file_type="glb"))
    assert load_model(p).face_rgb is None


def test_gltf_local_buffer_and_remote_rejection(tmp_path):
    p = tmp_path / "a.gltf"
    files = trimesh.Scene(trimesh.creation.box()).export(file_type="gltf")
    for filename, content in files.items():
        (tmp_path / filename).write_bytes(content)
    p.write_bytes(files["model.gltf"])
    assert len(load_model(p).mesh.faces) == 12
    gl = json.loads(p.read_bytes())
    gl["buffers"][0]["uri"] = "https://example.invalid/buffer"
    p.write_text(json.dumps(gl))
    with pytest.raises(ValueError, match="references"):
        load_model(p)


def _write_3mf(p, xml):
    with zipfile.ZipFile(p, "w") as archive:
        archive.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" Target="/3D/3dmodel.model" Id="r0"/></Relationships>')
        archive.writestr("3D/3dmodel.model", xml)


def test_3mf_color_transform_units_and_component_instances(tmp_path):
    p = tmp_path / "source.3mf"
    _write_3mf(p, """<model unit="centimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
      xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">
      <resources>
        <basematerials id="10"><base name="red" displaycolor="#FF0000"/></basematerials>
        <m:colorgroup id="11"><m:color color="#00FF00"/><m:color color="#0000FF"/></m:colorgroup>
        <object id="1" pid="10" pindex="0" type="model"><mesh>
          <vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/><vertex x="0" y="0" z="1"/></vertices>
          <triangles><triangle v1="0" v2="1" v3="2"/><triangle v1="0" v2="1" v3="3" pid="11" p1="0" p2="1" p3="1"/></triangles>
        </mesh></object>
        <object id="2" type="model"><components><component objectid="1" transform="1 0 0 0 1 0 0 0 1 2 0 0"/></components></object>
      </resources>
      <build><item objectid="2" transform="1 0 0 0 1 0 0 0 1 0 3 0"/><item objectid="1"/></build>
    </model>""")
    m = load_model(p)
    np.testing.assert_allclose(m.mesh.bounds, [[0, 0, 0],[30,40,10]])
    np.testing.assert_array_equal(m.face_rgb, [[255, 0, 0],[0,85,170],[255,0,0],[0,85,170]])


def test_3mf_cycles_and_dtd_are_rejected(tmp_path):
    p = tmp_path / "invalid.3mf"
    _write_3mf(p, '''<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
    <resources><object id="1"><components><component objectid="1"/></components></object></resources>
    <build><item objectid="1"/></build></model>''')
    with pytest.raises(ValueError, match="Cyclic"):
        load_model(p)
    _write_3mf(p, '<!DOCTYPE model [<!ENTITY x "x">]><model>&x;</model>')
    with pytest.raises(ValueError, match="DTD"):
        load_model(p)


def test_mixed_glb_colors_are_not_invented_and_axes_convert(tmp_path):
    p = tmp_path / "scene.glb"
    s = trimesh.Scene()
    g = trimesh.creation.box(extents=[1, 2, 4])
    g.visual.vertex_colors = np.tile([5, 120, 240, 255], (len(g.vertices), 1))
    s.add_geometry(g)
    p.write_bytes(s.export(file_type="glb"))
    out = load_model(p)
    assert out.face_rgb is not None
    np.testing.assert_allclose(out.mesh.extents, [1000, 4000, 2000])
    s.add_geometry(trimesh.creation.icosphere(subdivisions=1))
    p.write_bytes(s.export(file_type="glb"))
    out = load_model(p)
    assert out.face_rgb is None
    assert any("incomplete color map" in w for w in out.warnings)


def test_obj_symlink_cannot_escape(tmp_path):
    inside = tmp_path / "input"
    inside.mkdir()
    (tmp_path / "outside.mtl").write_text("newmtl outside\nKd 1 0 0\n")
    (inside / "ref.mtl").symlink_to(tmp_path / "outside.mtl")
    p = inside / "source.obj"
    p.write_text("mtllib ref.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    with pytest.raises(ValueError,match="escapes"):
        load_model(p)


def test_gltf_rejects_cyclic_node_graph(tmp_path):
    p = tmp_path / "cyclic.gltf"
    p.write_text(json.dumps({"asset":{"version":"2.0"},"nodes":[{"children":[1]},{"children":[0]}],
                             "scenes":[{"nodes":[0]}]}))
    with pytest.raises(ValueError,match="Cyclic"):
        load_model(p)


def _webp_fixture(color=(11,170,30), bad_source=False, bad_bounds=False):
    import io
    import struct
    from PIL import Image, features
    if not features.check("webp"):
        pytest.skip("This Pillow build has no WebP codec.")
    m=trimesh.creation.box(extents=[.04,.02,.05])
    uv=np.tile([.25,.25],(len(m.vertices),1))
    pic=Image.new("RGB",(4,3),color)
    m.visual=trimesh.visual.texture.TextureVisuals(uv=uv,material=trimesh.visual.material.PBRMaterial(baseColorTexture=pic))
    original=m.export(file_type="glb")
    size=struct.unpack_from("<I",original,12)[0]
    h=json.loads(original[20:20+size])
    off=20+size
    b=bytearray(original[off+8:])
    data=io.BytesIO()
    pic.save(data,format="WEBP",lossless=True)
    pixels=data.getvalue()
    while len(b)%4:b.append(0)
    index=len(h["bufferViews"])
    h["bufferViews"].append({"buffer":0,"byteOffset":len(b)+(10000 if bad_bounds else 0),"byteLength":len(pixels)})
    b.extend(pixels)
    h["buffers"][0]["byteLength"]=len(b)
    while len(b)%4:b.append(0)
    h["images"][0].update(bufferView=index,mimeType="image/webp")
    h["textures"][0].pop("source",None)
    h["textures"][0]["extensions"]={"EXT_texture_webp":{"source":12345 if bad_source else 0}}
    h["extensionsUsed"]=["EXT_texture_webp"]
    h["extensionsRequired"]=["EXT_texture_webp"]
    head=json.dumps(h,separators=(",",":")).encode()
    head+=b" "*((-len(head))%4)
    return struct.pack("<4sIIII",b"glTF",2,28+len(head)+len(b),len(head),0x4E4F534A)+head+struct.pack("<I4s",len(b),b"BIN\0")+b


def test_embedded_webp_glb_preserves_sampled_color_and_mesh(tmp_path):
    p=tmp_path/"webp.glb"
    original=_webp_fixture()
    p.write_bytes(original)
    m=load_model(p)
    assert len(m.mesh.faces)==12
    np.testing.assert_array_equal(m.face_rgb,np.tile([11,170,30],(12,1)))
    np.testing.assert_allclose(m.mesh.extents,[40,50,20],atol=1.e-4)
    assert p.read_bytes()==original
    assert any("embedded WebP" in w for w in m.warnings)


@pytest.mark.parametrize("flags,pattern",[({"bad_source":True},"image index"),({"bad_bounds":True},"out of bounds")])
def test_embedded_webp_rejects_bad_references(tmp_path,flags,pattern):
    p=tmp_path/"bad.glb"
    p.write_bytes(_webp_fixture(**flags))
    with pytest.raises(ValueError,match=pattern):
        load_model(p)


def test_split_reports_corrupt_3mf_compression(tmp_path, capsys):
    from colorsplit.cli import main

    package = io.BytesIO()
    member = "3D/3dmodel.model"
    with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(member, "<model />")
    damaged = bytearray(package.getvalue())
    name_size, extra_size = struct.unpack_from("<HH", damaged, 26)
    compressed_start = 30 + name_size + extra_size
    damaged[compressed_start] = 0x07  # Invalid DEFLATE block type.
    source = tmp_path / "damaged.3mf"
    source.write_bytes(damaged)
    destination = tmp_path / "output.zip"

    assert main(["split", str(source), "-o", str(destination)]) == 1
    output = capsys.readouterr()
    report = json.loads(output.err)
    assert report["status"] == "error"
    assert "Cannot load 3MF model" in report["reason"]
    assert not output.out
    assert not destination.exists()


@pytest.mark.parametrize("document", [[], {"asset": None}])
@pytest.mark.parametrize("suffix", ["glb", "gltf"])
def test_cli_refuses_invalid_gltf_metadata(tmp_path, capsys, document, suffix):
    from colorsplit.cli import main

    metadata = json.dumps(document).encode()
    if suffix == "glb":
        metadata += b" " * (-len(metadata) % 4)
        metadata = struct.pack(
            "<4sIIII", b"glTF", 2, 20 + len(metadata), len(metadata), 0x4E4F534A,
        ) + metadata
    source = tmp_path / f"invalid.{suffix}"
    source.write_bytes(metadata)
    destination = tmp_path / "output.zip"

    assert main(["split", str(source), "-o", str(destination)]) == 1
    captured = capsys.readouterr()
    assert json.loads(captured.err) == {
        "status": "error",
        "reason": "glTF metadata must contain an asset object.",
    }
    assert not captured.out
    assert not destination.exists()


@pytest.mark.parametrize("command", ["split", "inspect"])
@pytest.mark.parametrize("meshes", [{}, [None], [{"primitives": {}}], [{"primitives": [None]}]])
def test_cli_refuses_invalid_gltf_mesh_entries(tmp_path, capsys, command, meshes):
    from colorsplit.cli import main

    metadata = json.dumps({"asset": {"version": "2.0"}, "meshes": meshes}).encode()
    metadata += b" " * (-len(metadata) % 4)
    source = tmp_path / "invalid.glb"
    source.write_bytes(
        struct.pack("<4sIIII", b"glTF", 2, 20 + len(metadata), len(metadata), 0x4E4F534A)
        + metadata
    )
    destination = tmp_path / "output.zip"
    args = [command, str(source)]
    if command == "split":
        args.extend(["-o", str(destination)])

    assert main(args) == 1
    captured = capsys.readouterr()
    report = json.loads(captured.err)
    assert report["status"] == "error"
    assert "glTF mesh" in report["reason"]
    assert not captured.out
    assert not destination.exists()
