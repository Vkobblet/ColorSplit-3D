"""An axial shell with a third stripe between the two dominant colors."""
from pathlib import Path
import runpy

import pytest

from colorsplit.engine import Config, split
from colorsplit.io import load_model


def stripe_model(directory, width):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    boxes = [((0,0,0),(35,30,17),0), ((0,0,17),(35,30,17+width),2),
             ((0,0,17+width),(35,30,40),1)]
    path = directory / "third-stripe.glb"
    controls["make_control"](path, boxes, controls["PALETTE"])
    return load_model(path)


@pytest.mark.parametrize("width", [.12, 1.0])
def test_third_stripe_cannot_disappear(tmp_path, width):
    result = split(stripe_model(tmp_path, width), Config())
    assert result.report["reason"] == "source_region_color_lost"
    assert not result.parts
    lost = result.report["lost_color_region"]
    assert lost["source_faces"] == 8
    assert lost["area_mm2"] > 0
    assert lost["rgb"] != result.report["palette"][0]
    assert lost["below_nozzle_axial_span"] == (width == .12)


@pytest.mark.parametrize("marked", [False, True])
def test_off_center_glb_texels_checked_before_export(tmp_path, marked):
    import numpy as np
    import trimesh
    from PIL import Image
    from trimesh.visual.material import PBRMaterial
    from trimesh.visual.texture import TextureVisuals

    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    mesh = load_model(tmp_path/"control__stacked-two.glb").mesh
    points = mesh.triangles.reshape(-1, 3)
    body = trimesh.Trimesh(points, np.arange(len(points)).reshape(-1,3), process=False)
    uv = np.tile([[.03,.1],[.47,.1],[.25,.95]], (len(mesh.faces),1))
    upper = mesh.triangles_center[:,1] < -17
    uv[np.repeat(upper,3),0] += .5
    image = np.empty((32,32,3),dtype=np.uint8)
    image[:,:16], image[:,16:] = [62,102,220], [248,61,72]
    if marked:
        image[11,7] = [249,235,50]
    body.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=Image.fromarray(image)))
    path = tmp_path/"atlas.glb"
    path.write_bytes(trimesh.Scene(body).export(file_type="glb"))
    result = split(load_model(path))
    if marked:
        assert result.report["reason"] == "source_texture_color_lost"
        assert result.report["texture_probe"]["source_rgb"] == [249,235,50]
    else:
        assert result.report["status"] == "accepted"
        assert result.report["texture_probe"]["texel_cells"] > 7 * len(mesh.faces)
        assert split(load_model(path, capture_uv=False)).report["reason"] == "texture_sampling_unavailable"


def test_texture_boundary_is_located_inside_triangle():
    from types import SimpleNamespace
    import numpy as np
    from PIL import Image
    from colorsplit.texture_samples import TextureSpan, audit_print_texture, texture_boundary_planes

    palette = np.array([[0, 0, 255], [255, 0, 0]])
    image = Image.fromarray(palette.astype(np.uint8)[None, :, :])
    uv = np.array([[[0., 0.], [.8, 0.], [0., .8]]])
    span = TextureSpan(0, 1, uv, image, np.ones(3), None)
    model = SimpleNamespace(texture_spans=[span])
    source = SimpleNamespace(triangles=np.array([[[0.,0.,0.], [8.,0.,0.], [0.,8.,0.]]]))
    cut, = texture_boundary_planes(model, source, palette)[0]
    assert cut == pytest.approx(5.)
    assert "source_rgb" in audit_print_texture(model, source, 0, 4.9, palette)
    assert "source_rgb" not in audit_print_texture(model, source, 0, cut, palette)


@pytest.mark.parametrize("slot", ["baseColorTexture", "metallicRoughnessTexture"])
@pytest.mark.parametrize("source", ["missing", "corrupt_external", "corrupt_embedded", "corrupt_data_uri", "corrupt_external_buffer"])
def test_unreadable_texture_cannot_export_material_fallback(tmp_path, slot, source):
    import json
    import struct

    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    path = tmp_path / "control__stacked-two.glb"
    data = path.read_bytes()
    json_size = struct.unpack_from("<I", data, 12)[0]
    document = json.loads(data[20:20+json_size])
    tail = data[20+json_size:]
    if source in ("corrupt_embedded", "corrupt_external_buffer"):
        document["images"] = [{"bufferView": 0, "mimeType": "image/png"}]
    elif source == "corrupt_data_uri":
        document["images"] = [{"uri": "data:image/png;base64,aW52YWxpZCBQTkc="}]
    else:
        if source == "corrupt_external":
            (tmp_path / "missing.png").write_bytes(b"invalid PNG")
        document["images"] = [{"uri": "missing.png"}]
    document["textures"] = [{"source": 0}]
    document["materials"][0]["pbrMetallicRoughness"][slot] = {"index": 0}
    header = json.dumps(document).encode()
    header += b" " * (-len(header) % 4)
    path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 20+len(header)+len(tail),
                                 len(header), 0x4E4F534A) + header + tail)
    if source == "corrupt_external_buffer":
        (tmp_path / "model.bin").write_bytes(tail[8:])
        document["buffers"][0]["uri"] = "model.bin"
        path = tmp_path / "model.gltf"
        path.write_text(json.dumps(document), encoding="utf-8")
    result = split(load_model(path))
    if slot == "baseColorTexture":
        assert result.report["reason"] == "texture_sampling_unavailable"
        assert not result.parts
    else:
        assert result.report["status"] == "accepted"


@pytest.mark.parametrize("flat_cap", [False, True])
def test_closed_box_with_texture_seam_inside_faces_exports(tmp_path, flat_cap):
    import json
    import zipfile
    import numpy as np
    import trimesh
    from PIL import Image
    from trimesh.visual.texture import TextureVisuals
    from trimesh.visual.material import PBRMaterial
    from colorsplit.export import write_bundle

    box = trimesh.creation.box(extents=[2., 2., 4.])
    uv = np.column_stack((.12 + .8 * (box.vertices[:, 2]+2)/4, np.full(len(box.vertices), .5)))
    image = Image.fromarray(np.array([[[255,0,0],[0,0,255]]], dtype=np.uint8))
    box.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=image))
    path = tmp_path / "seam.glb"
    scene = trimesh.Scene()
    if flat_cap:
        bottom = box.face_normals[:, 2] < -.99
        cap = box.submesh([bottom], append=True)
        cap.visual = TextureVisuals(material=PBRMaterial(baseColorFactor=[255, 0, 0, 255]))
        scene.add_geometry(cap)
        box = box.submesh([~bottom], append=True)
    scene.add_geometry(box)
    path.write_bytes(scene.export(file_type="glb"))
    result = split(load_model(path))
    assert result.report["status"] == "accepted", result.report["reason"]
    assert result.report["score"] == 1
    assert result.axis == 1
    assert result.report["cut_coordinate_mm"] == pytest.approx(1.625, abs=1e-5)
    bundle = write_bundle(result, tmp_path/"parts.zip")
    with zipfile.ZipFile(bundle) as archive:
        report = json.loads(archive.read("report.json"))
    assert report["assembly_roundtrip"]["overlap_mm3"] == 0
    assert report["trajectory"]["max_overlap_mm3"] == 0
