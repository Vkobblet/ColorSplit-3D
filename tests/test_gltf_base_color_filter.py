"""GLB sampler-scope regressions for a two-color, assembly-ready solid."""

from io import BytesIO
import json
from pathlib import Path
import runpy
import struct
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image
import pytest
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from colorsplit.cli import main
from colorsplit.io import load_model


def _scene(tmp_path):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    source = load_model(tmp_path/"control__stacked-two.glb").mesh
    vertices = source.triangles.reshape(-1, 3)
    mesh = trimesh.Trimesh(vertices, np.arange(len(vertices)).reshape(-1, 3), process=False)
    axis = int(np.argmax(source.extents))
    lower = source.triangles_center[:, axis] < source.bounds[:, axis].mean()
    u = np.repeat(.5 + np.where(lower, -.125/32, .125/32), 3)
    uv = np.column_stack((u, np.tile([.25, .25, .75], len(lower))))
    rgb = np.empty((32, 32, 3), dtype=np.uint8)
    rgb[:, :16], rgb[:, 16:] = [62, 102, 220], [248, 61, 72]
    mesh.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=Image.fromarray(rgb)))
    raw = trimesh.Scene(mesh).export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    return json.loads(raw[20:20+size]), raw[20+size:]


def _write(path, header, binary):
    js = json.dumps(header, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 20+len(js)+len(binary), len(js), b"JSON")
                     + js + binary)
    return path


def _sampler(min_filter=9728, mag_filter=9728):
    result = {"wrapS": 10497, "wrapT": 10497}
    for key, value in (("minFilter", min_filter), ("magFilter", mag_filter)):
        if value is not None:
            result[key] = value
    return result


def _material_colors(bundle):
    with zipfile.ZipFile(bundle) as out:
        assert out.testzip() is None
        with zipfile.ZipFile(BytesIO(out.read("assembly.3mf"))) as assembly:
            root = ET.fromstring(assembly.read("3D/3dmodel.model"))
            return {e.get("displaycolor") for e in root.findall(".//{*}base")}


@pytest.mark.parametrize("min_filter,mag_filter,metadata", [
    (9728, 9728, "nearest_declared"),
    (9729, 9729, "unsupported"),
    (9987, 9728, "unsupported"),
    (None, 9729, "unsupported"),
    (None, 9728, "nearest_assumed"),
    (None, None, "nearest_assumed"),
])
def test_glb_base_color_filter_is_reported_at_export(tmp_path, capsys, min_filter, mag_filter, metadata):
    header, binary = _scene(tmp_path)
    if min_filter is None and mag_filter is None:
        header.pop("samplers", None)
        header["textures"][0].pop("sampler", None)
    else:
        header["samplers"] = [_sampler(min_filter, mag_filter)]
        header["textures"][0]["sampler"] = 0
    asset = _write(tmp_path/"base-color.glb", header, binary)
    output = tmp_path/"print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    captured = capsys.readouterr()
    report = json.loads(captured.out or captured.err)
    assert report["base_color_filter"] == metadata
    if metadata == "unsupported":
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"
        assert not {"palette", "score", "texture_probe"}.intersection(report)
        assert any("nearest-only audit" in w for w in report["warnings"])
        assert not load_model(asset).texture_spans
    else:
        assert code == 0 and output.exists()
        assert report["status"] == "accepted"
        assert _material_colors(output) == {"#3E66DC", "#F83D48"}
        assert any("assumes nearest" in w for w in report["warnings"]) == (metadata == "nearest_assumed")


def test_same_image_other_sampler_and_inactive_scene_do_not_block(tmp_path, capsys):
    header, binary = _scene(tmp_path)
    header["samplers"] = [_sampler(), _sampler(9729, 9729)]
    header["textures"][0]["sampler"] = 0
    header["textures"].append({**header["textures"][0], "sampler": 1})
    base = header["materials"][0]["pbrMetallicRoughness"]
    base["metallicRoughnessTexture"] = {"index": 1}
    header["materials"].append({"pbrMetallicRoughness": {**base, "baseColorTexture": {"index": 1}}})
    header["meshes"].append({"primitives": [{**header["meshes"][0]["primitives"][0], "material": 1}]})
    header["nodes"].append({"mesh": 1})
    header["scenes"].append({"nodes": [len(header["nodes"])-1]})
    asset = _write(tmp_path/"independent-sampler.glb", header, binary)

    output = tmp_path/"print.zip"
    assert main(["split", str(asset), "-o", str(output)]) == 0
    assert _material_colors(output) == {"#3E66DC", "#F83D48"}
    captured = capsys.readouterr()
    assert json.loads(captured.out or captured.err)["base_color_filter"] == "nearest_declared"

    header["scene"] = len(header["scenes"])-1
    other = _write(tmp_path/"other-active-scene.glb", header, binary)
    refused = tmp_path/"refused.zip"
    assert main(["split", str(other), "-o", str(refused)]) == 2
    assert not refused.exists()
    captured = capsys.readouterr()
    assert json.loads(captured.out or captured.err)["base_color_filter"] == "unsupported"


@pytest.mark.parametrize("active_clamp", [False, True])
@pytest.mark.parametrize("wrap_mode", [33071, 33648])
def test_wrap_sampler_only_blocks_active_base_color(tmp_path, active_clamp, wrap_mode):
    header, binary = _scene(tmp_path)
    header["samplers"] = [_sampler(), {**_sampler(), "wrapT": wrap_mode}]
    header["textures"][0]["sampler"] = int(active_clamp)
    header["textures"].append({**header["textures"][0], "sampler": 1})
    header["materials"][0]["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {"index": 1}
    asset = _write(tmp_path/"wrap.glb", header, binary)
    output = tmp_path/"print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    if active_clamp:
        assert code == 2 and not output.exists()
    else:
        assert code == 0
        assert _material_colors(output) == {"#3E66DC", "#F83D48"}


def test_valid_base_color_data_uri_retains_print_colors(tmp_path):
    import base64

    header, binary = _scene(tmp_path)
    image = header["images"][0]
    view = header["bufferViews"][image.pop("bufferView")]
    start = 8 + view.get("byteOffset", 0)
    payload = binary[start:start + view["byteLength"]]
    image["uri"] = "data:" + image["mimeType"] + ";base64," + base64.b64encode(payload).decode("ascii")
    asset = _write(tmp_path/"data-texture.glb", header, binary)
    output = tmp_path/"print.zip"
    assert main(["split", str(asset), "-o", str(output)]) == 0
    assert _material_colors(output) == {"#3E66DC", "#F83D48"}


def test_valid_external_image_buffer_view_retains_print_colors(tmp_path):
    header, binary = _scene(tmp_path)
    header["buffers"][0]["uri"] = "model.bin"
    (tmp_path / "model.bin").write_bytes(binary[8:])
    asset = tmp_path / "external-buffer.gltf"
    asset.write_text(json.dumps(header), encoding="utf-8")
    output = tmp_path / "print.zip"
    assert main(["split", str(asset), "-o", str(output)]) == 0
    assert _material_colors(output) == {"#3E66DC", "#F83D48"}


@pytest.mark.parametrize("rotation", [False, True])
def test_independent_uv_transforms_on_closed_shell(tmp_path, capsys, rotation):
    import math

    box = trimesh.creation.box(extents=[2., 2., 4.])
    rows = [[[255, 0, 0], [0, 0, 255]]]
    if rotation:
        rows.insert(0, [[0, 255, 0], [0, 255, 0]])
    image = Image.fromarray(np.array(rows, dtype=np.uint8))
    scene = trimesh.Scene()
    bottom = box.face_normals[:, 2] < -.99
    for name, mask in (("cap", bottom), ("shell", ~bottom)):
        piece = box.submesh([mask], append=True)
        uv = np.column_stack((.8 * (piece.vertices[:, 2]+2)/4, np.full(len(piece.vertices), .5)))
        if rotation:
            uv = np.column_stack((np.full(len(uv), .5), .2 + uv[:, 0]))
        piece.visual = TextureVisuals(uv=uv, material=PBRMaterial(name=name, baseColorTexture=image))
        scene.add_geometry(piece)
    raw = scene.export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    header["extensionsUsed"] = ["KHR_texture_transform"]
    for material in header["materials"]:
        texture = material["pbrMetallicRoughness"]["baseColorTexture"]
        texture["extensions"] = {"KHR_texture_transform": {
            "offset": [.25 if material["name"] == "cap" else .12, 0.]}}
    if rotation:
        for mesh in header["meshes"]:
            for primitive in mesh["primitives"]:
                attrs = primitive["attributes"]
                attrs["TEXCOORD_1"] = attrs.pop("TEXCOORD_0")
        for material in header["materials"]:
            transform = material["pbrMetallicRoughness"]["baseColorTexture"]["extensions"]["KHR_texture_transform"]
            transform.update(texCoord=1, rotation=math.pi/2)
            transform["offset"][0] += .8
    asset = _write(tmp_path/"transformed.glb", header, raw[20+size:])
    output = tmp_path/"print.zip"
    assert main(["split", str(asset), "-o", str(output)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["cut_coordinate_mm"] == pytest.approx(1.625, abs=1e-5)
    assert report["trajectory"]["max_overlap_mm3"] == 0
    assert _material_colors(output) == {"#FF0000", "#0000FF"}
    with zipfile.ZipFile(output) as archive:
        verified = json.loads(archive.read("report.json"))
    assert verified["assembly_roundtrip"]["overlap_mm3"] == 0

    cap = next(material for material in header["materials"] if material["name"] == "cap")
    color = cap["pbrMetallicRoughness"]["baseColorTexture"]
    color["extensions"]["KHR_texture_transform"]["offset"][0] = 1.55 if rotation else .75
    mismatched = _write(tmp_path/"mismatched-cap.glb", header, raw[20+size:])
    rejected = tmp_path/"rejected.zip"
    assert main(["split", str(mismatched), "-o", str(rejected)]) == 2
    assert not rejected.exists()


@pytest.mark.parametrize("identity_transform", [False, True])
def test_gltf_repeat_rows_match_with_identity_transform(tmp_path, identity_transform):
    from colorsplit.texture_samples import _footprints, gather

    triangle = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    rows = np.array([.5, -1/256, 0., 1/256])
    vertices = (triangle + np.arange(len(rows))[:, None, None] * [2., 0., 0.]).reshape(-1, 3)
    faces = np.arange(len(vertices)).reshape(-1, 3)
    mesh = trimesh.Trimesh(vertices, faces, process=False)
    uv = np.column_stack((np.full(len(vertices), .25), np.repeat(1 - rows, 3)))
    image = Image.fromarray(np.array([[[255, 0, 0]], [[0, 0, 255]]], dtype=np.uint8))
    mesh.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=image))
    raw = trimesh.Scene(mesh).export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    if identity_transform:
        header["extensionsUsed"] = ["KHR_texture_transform"]
        color = header["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]
        color["extensions"] = {"KHR_texture_transform": {}}
    path = _write(tmp_path/"repeat.glb", header, raw[20+size:])
    model = load_model(path)
    expected = [[0, 0, 255], [0, 0, 255], [255, 0, 0], [255, 0, 0]]
    assert model.face_rgb.tolist() == expected
    assert gather(model, np.arange(4), np.full((4, 3), 1/3), {}).tolist() == expected
    assert [(face, rgb.tolist()) for face, _, rgb, _ in _footprints(model, model.mesh)] == list(enumerate(expected))


@pytest.mark.parametrize("exponent", [-30, -60])
def test_print_split_across_repeat_seam_inside_triangles(tmp_path, capsys, exponent):
    box = trimesh.creation.box(extents=[2., 2., 4.])
    # Keep both colors within one repeat boundary at V=0.
    v = (box.vertices[:, 2] - .1) * 2.**exponent
    uv = np.column_stack((np.full(len(v), .25), 1 - v))
    image = Image.fromarray(np.array([[[255, 0, 0]], [[0, 0, 255]]], dtype=np.uint8))
    box.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=image))
    raw = trimesh.Scene(box).export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    binary = raw[20+size:]
    # Write exact authored glTF values, including negatives the loader must preserve.
    attr = header["meshes"][0]["primitives"][0]["attributes"]
    view = header["bufferViews"][header["accessors"][attr["TEXCOORD_0"]]["bufferView"]]
    start = 8 + view.get("byteOffset", 0)
    authored = np.column_stack((uv[:, 0], v)).astype("<f4").tobytes()
    binary = binary[:start] + authored + binary[start + len(authored):]
    asset = _write(tmp_path/"repeat-seam.glb", header, binary)
    output = tmp_path/"print.zip"
    assert main(["split", str(asset), "-o", str(output)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["cut_coordinate_mm"] == pytest.approx(-1.625, abs=1e-5)
    assert _material_colors(output) == {"#FF0000", "#0000FF"}
    with zipfile.ZipFile(output) as archive:
        verified = json.loads(archive.read("report.json"))
    assert verified["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("paint_island", [False, True])
def test_print_audit_catches_tiny_island_across_repeat_seam(tmp_path, capsys, paint_island):
    box = trimesh.creation.box(extents=[2., 2., 4.])
    uv = np.column_stack((.12 + .8 * (box.vertices[:, 2]+2)/4, np.full(len(box.vertices), .25)))
    if paint_island:
        uv[0, 1] = -2.**-30
    pixels = [[[255, 0, 0], [0, 0, 255]], [[0, 255, 0], [0, 255, 0]]]
    box.visual = TextureVisuals(uv=uv, material=PBRMaterial(
        baseColorTexture=Image.fromarray(np.array(pixels, dtype=np.uint8))))
    raw = trimesh.Scene(box).export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    binary = raw[20+size:]
    # Write native glTF coordinates so the fixture keeps the signed corner.
    primitive = header["meshes"][0]["primitives"][0]
    accessor = header["accessors"][primitive["attributes"]["TEXCOORD_0"]]
    view = header["bufferViews"][accessor["bufferView"]]
    start = 8 + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    authored = uv.astype("<f4").tobytes()
    binary = binary[:start] + authored + binary[start + len(authored):]
    asset = _write(tmp_path/"island.glb", header, binary)
    output = tmp_path/"print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    assert report["score"] >= .999
    assert {tuple(rgb) for rgb in report["palette"]} == {(255, 0, 0), (0, 0, 255)}
    if paint_island:
        assert code == 2
        assert report["reason"] == "source_texture_color_lost"
        assert report["texture_probe"]["source_rgb"] == [0, 255, 0]
        assert not output.exists()
    else:
        assert code == 0
        assert _material_colors(output) == {"#FF0000", "#0000FF"}


@pytest.mark.parametrize("height_adjustment,covered", [(0., False), (2.**-40, True)])
def test_oblique_texel_corner_contact_has_no_paint_area(height_adjustment, covered):
    from types import SimpleNamespace
    from colorsplit.texture_samples import TextureSpan, _footprints

    u = np.array([.2161865234375, .80303955078125, .58697509765625])
    v = 1 - u + [height_adjustment, height_adjustment, -.00274658203125]
    uv = np.column_stack((u, v))
    pixels = np.zeros((2, 2, 3), dtype=np.uint8)
    pixels[1, 1] = [0, 255, 0]
    span = TextureSpan(0, 1, uv[None], Image.fromarray(pixels), np.ones(3), None, top_left=True)
    model = SimpleNamespace(texture_spans=[span])
    source = SimpleNamespace(triangles=np.array([[[0.,0.,0.], [1.,0.,0.], [0.,1.,0.]]]))
    green = any(rgb.tolist() == [0, 255, 0] for _, _, rgb, _ in _footprints(model, source))
    assert green is covered


@pytest.mark.parametrize("green_overlap", [False, True])
@pytest.mark.parametrize("cache_limit,expected_passes", [(4096, 1), (8, 2)])
def test_print_export_with_oblique_texel_contact(tmp_path, capsys, monkeypatch, green_overlap, cache_limit, expected_passes):
    from weakref import ref

    from colorsplit import texture_samples

    footprint_passes = 0
    scan = texture_samples._footprints

    def count_scan(*args):
        nonlocal footprint_passes
        footprint_passes += 1
        for index, record in enumerate(scan(*args)):
            if index == 0:
                first_polygon = ref(record[1])
            if index == 4 and footprint_passes == 2:
                assert first_polygon() is None, "The final scan retained an obsolete polygon"
            yield record

    monkeypatch.setattr(texture_samples, "_footprints", count_scan)
    monkeypatch.setattr(texture_samples, "_FOOTPRINT_CACHE_LIMIT", cache_limit)
    box = trimesh.creation.box(extents=[2., 2., 4.])
    bottom = box.face_normals[:, 2] < -.99
    surface = box.submesh([~bottom], append=True)
    uv = np.column_stack((.12 + .8 * (surface.vertices[:, 2]+2)/4,
                          np.full(len(surface.vertices), .25)))
    walls = Image.fromarray(np.array([[[255, 0, 0], [0, 0, 255]]], dtype=np.uint8))
    surface.visual = TextureVisuals(uv=uv, material=PBRMaterial(name="walls", baseColorTexture=walls))

    vertices = box.triangles[bottom].reshape(-1, 3)
    cap = trimesh.Trimesh(vertices, np.arange(len(vertices)).reshape(-1, 3), process=False)
    u = np.array([.2161865234375, .80303955078125, .58697509765625])
    # Raise the diagonal UV edge just enough to enter the lower-right texel.
    delta = 2.**-20 if green_overlap else 0.
    v = 1 - u + [delta, delta, -.00274658203125]
    cap_uv = np.tile(np.column_stack((u, 1-v)), (len(cap.faces), 1))
    cap_pixels = np.full((2, 2, 3), [255, 0, 0], dtype=np.uint8)
    cap_pixels[1, 1] = [0, 255, 0]
    cap.visual = TextureVisuals(uv=cap_uv, material=PBRMaterial(
        name="cap", baseColorTexture=Image.fromarray(cap_pixels)))
    asset = tmp_path / "oblique-contact.glb"
    asset.write_bytes(trimesh.Scene([surface, cap]).export(file_type="glb"))
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    assert footprint_passes == expected_passes
    if green_overlap:
        assert code == 2
        assert report["reason"] == "source_texture_color_lost"
        assert report["texture_probe"]["source_rgb"] == [0, 255, 0]
        assert not output.exists()
    else:
        assert code == 0, report
        assert report["cut_coordinate_mm"] == pytest.approx(1.625, abs=1e-5)
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
        with zipfile.ZipFile(output) as archive:
            verified = json.loads(archive.read("report.json"))
        assert verified["assembly_roundtrip"]["overlap_mm3"] == 0


def test_diagonal_uv_strip_skips_outside_rows(monkeypatch):
    from types import SimpleNamespace

    from colorsplit import texture_samples

    size = 32
    uv = np.array([[[0., 0.], [31.5/size, 31.5/size], [0., 0.]]])
    pixels = np.zeros((size, size, 3), dtype=np.uint8)
    pixels[:, ::2, 0] = 255
    image = Image.fromarray(pixels)
    span = texture_samples.TextureSpan(0, 1, uv, image, np.ones(3), None, top_left=True)
    source = SimpleNamespace(triangles=np.array([[[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]]]))
    model = SimpleNamespace(texture_spans=[span])
    calls = 0
    clip = texture_samples._clip

    def count_clip(*args):
        nonlocal calls
        calls += 1
        return clip(*args)

    monkeypatch.setattr(texture_samples, "_clip", count_clip)
    covered = [texel for _, _, _, texel in texture_samples._footprints(model, source)]
    assert covered == [[row, row] for row in range(size)]
    assert calls < 16 * size


@pytest.mark.parametrize("filter_value,wrap_mode,width,wide_uv,varying,green_factor,expected_code", [
    (9729, 10497, 1, False, False, 1, 0), (12345, 10497, 1, False, False, 1, 2),
    (9729, 33071, 1, False, False, 1, 0), (9729, 33648, 1, False, False, 1, 0),
    (9729, 12345, 1, False, False, 1, 2), (9729, 10497, 1, True, False, 1, 0),
    (9729, 33648, 1, True, False, 1, 0), (9728, 10497, 2, True, True, 1, 2),
    (9729, 33071, 4, True, False, 1, 0), (9729, 33071, 4, True, True, 1, 2),
    (9987, 33071, 4, True, True, 0, 0), (9987, 10497, 4, True, True, 0, 0),
    (9987, 33071, 4, True, True, 0.00001, 2), (9987, 33071, 4, True, True, 1, 2),
    (9987, 33071, 512, True, False, 1, 0), (9987, 33071, 512, True, True, 1, 2),
    (9987, 33071, 513, True, False, 1, 2),
])
def test_constant_texture_sampling(
        tmp_path, capsys, filter_value, wrap_mode, width, wide_uv, varying, green_factor, expected_code):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    source = load_model(tmp_path/"control__stacked-two.glb").mesh
    lower = source.triangles_center[:, 1] < -17
    scene = trimesh.Scene()
    for mask, rgb in ((lower, (255, 0, 0)), (~lower, (0, 0, 255))):
        mesh = source.submesh([mask], append=True)
        uv = mesh.vertices[:, [0, 2]] * 64 if wide_uv else np.tile([-1.25, 2.25], (len(mesh.vertices), 1))
        height = width if width >= 512 else 1
        image = Image.new("RGB", (width, height), rgb)
        if varying and rgb[0]:
            image.putpixel((width - 1, height - 1), (rgb[0], 8, rgb[2]))
        mesh.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=image))
        scene.add_geometry(mesh)
    raw = scene.export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    header["samplers"] = [{**_sampler(filter_value, 9728 if filter_value == 9728 else 9729), "wrapS": wrap_mode, "wrapT": wrap_mode}]
    for tex in header["textures"]:
        tex["sampler"] = 0
    for material in header["materials"]:
        material["pbrMetallicRoughness"]["baseColorFactor"] = [1, green_factor, 1, 1]
    asset = _write(tmp_path/"solid-texture.glb", header, raw[20+size:])
    output = tmp_path/"print.zip"
    assert main(["split", str(asset), "-o", str(output)]) == expected_code
    report = json.loads(capsys.readouterr().out)
    if expected_code == 0:
        assert report["base_color_filter"] == ("single_texel" if width == 1 else "uniform_color")
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
        assert report["texture_probe"]["texel_cells"] == report["input_faces"]
    else:
        if wide_uv and filter_value == 9728:
            assert report["texture_probe"]["unavailable"] == "texel_budget"
        assert report["reason"] == "texture_sampling_unavailable"
        assert not output.exists()


def test_rgb_transparent_key_keeps_alpha_variation_in_uniform_proof():
    from colorsplit.texture_samples import constant_image_scope, small_image_extrema

    image = Image.new("RGB", (512, 512), (255, 0, 0))
    image.putpixel((511, 511), (255, 8, 0))
    image.info["transparency"] = (255, 8, 0)
    assert constant_image_scope(small_image_extrema(image), (1, 0, 1)) is None


@pytest.mark.parametrize("varying_filter,invalid_view", [
    (9728, None), (9729, None), (9728, "negative_view"), (9728, "negative_buffer"),
    (9728, "decoded_length"), (9728, "declared_length"),
])
def test_mixed_samplers_with_uniform_image_in_data_buffer(tmp_path, capsys, varying_filter, invalid_view):
    import base64

    box = trimesh.creation.box(extents=[2., 2., 4.])
    bottom = box.face_normals[:, 2] < -.99
    scene = trimesh.Scene()
    for is_cap, mask in ((True, bottom), (False, ~bottom)):
        piece = box.submesh([mask], append=True)
        uv = np.column_stack((.12 + .8 * (piece.vertices[:, 2]+2)/4, np.full(len(piece.vertices), .25)))
        pixels = [[[255, 0, 0], [255, 0, 0] if is_cap else [0, 0, 255]]]
        image = Image.fromarray(np.array(pixels, dtype=np.uint8))
        piece.visual = TextureVisuals(uv=uv, material=PBRMaterial(
            name="cap" if is_cap else "walls", baseColorTexture=image))
        scene.add_geometry(piece)
    raw = scene.export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header, binary = json.loads(raw[20:20+size]), raw[20+size:]
    header["samplers"] = [{**_sampler(9729, 9729), "wrapT": 33071},
                          _sampler(varying_filter, varying_filter)]
    for material in header["materials"]:
        tex = header["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
        tex["sampler"] = 0 if material["name"] == "cap" else 1
        if material["name"] == "cap":
            image = header["images"][tex["source"]]
            view = header["bufferViews"][image["bufferView"]]
            start = 8 + view.get("byteOffset", 0)
            payload = binary[start:start + view["byteLength"]]
            header["buffers"].append({"byteLength": len(payload), "uri":
                "data:application/octet-stream;base64," + base64.b64encode(payload).decode("ascii")})
            view.update(buffer=len(header["buffers"])-1, byteOffset=0)
            if invalid_view == "negative_view":
                image["bufferView"] -= len(header["bufferViews"])
            elif invalid_view == "negative_buffer":
                view["buffer"] = -1
            elif invalid_view == "decoded_length":
                view["byteLength"] += 1
                header["buffers"][-1]["byteLength"] += 1
            elif invalid_view == "declared_length":
                header["buffers"][-1]["byteLength"] -= 1

    asset = _write(tmp_path/"mixed-data-buffer.glb", header, binary)
    output = tmp_path/"print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    captured = capsys.readouterr()
    report = json.loads(captured.out or captured.err)
    if invalid_view is not None:
        assert code == 1 and not output.exists(), report
        assert report["status"] == "error"
        assert "glTF base-color image buffer view" in report["reason"]
        return
    if varying_filter == 9728:
        assert code == 0, report
        assert report["base_color_filter"] == "nearest_declared"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
        with zipfile.ZipFile(output) as archive:
            verified = json.loads(archive.read("report.json"))
        assert verified["assembly_roundtrip"]["overlap_mm3"] == 0
    else:
        assert code == 2 and not output.exists()
        assert report["base_color_filter"] == "unsupported"


@pytest.mark.parametrize("scale, mag_filter, min_filter, offset_delta, scope, blue_red", [
    ([0, 0], 9728, 9987, 0, "nearest_magnification", None),
    ([0, 0], 9728, 9729, 0, "nearest_magnification", None),
    ([0, 0.001], 9728, 9987, 0, "unsupported", None),
    ([0, 0], 9729, 9987, 0, "texel_center_magnification", None),
    ([0, 0], None, 9987, 0, "texel_center_magnification", None),
    ([0, 0], 9729, 9987, 0.125, "unsupported", None),
    ([0, 0], None, 9987, 0.125, "unsupported", None),
    ([0, 0], 9728, 12345, 0, "unsupported", None),
    pytest.param([0, 0], 9729, 9987, 0, "texel_center_magnification", 0, id="vertex-texel-center-masked"),
    pytest.param([0, 0], 9729, 9987, 0, "texel_center_magnification", 1, id="vertex-texel-center-active"),
    pytest.param([0, 0], 9729, 9987, .125, "unsupported", 0, id="vertex-texel-center-offset"),
])
def test_min_filter_on_constant_transformed_uv(tmp_path, capsys, scale, mag_filter, min_filter, offset_delta, scope, blue_red):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    source = load_model(tmp_path / "control__stacked-two.glb").mesh
    lower = source.triangles_center[:, 1] < -17
    image = Image.fromarray(np.array([[[255, 0, 0], [blue_red or 0, 0, 255]]], dtype=np.uint8))
    scene = trimesh.Scene()
    for mask, name in ((lower, "red"), (~lower, "blue")):
        piece = source.submesh([mask], append=True)
        # Original UVs vary. The declared transform fixes the sample point.
        uv = piece.vertices[:, [0, 2]] * 64
        piece.visual = TextureVisuals(uv=uv, material=PBRMaterial(name=name, baseColorTexture=image))
        scene.add_geometry(piece)
    raw = scene.export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    header["extensionsUsed"] = ["KHR_texture_transform"]
    header["samplers"] = [_sampler(min_filter, mag_filter)]
    for texture in header["textures"]:
        texture["sampler"] = 0
    for material in header["materials"]:
        ref = material["pbrMetallicRoughness"]["baseColorTexture"]
        ref["extensions"] = {"KHR_texture_transform": {
            "scale": scale,
            "offset": [(0.25 if material["name"] == "red" else 0.75) + offset_delta, 0.5],
        }}
    binary = raw[20 + size:]
    if blue_red is not None:
        primitive = next(p for mesh in header["meshes"] for p in mesh["primitives"]
                         if header["materials"][p["material"]]["name"] == "blue")
        attrs = primitive["attributes"]
        count = header["accessors"][attrs["POSITION"]]["count"]
        color = np.ones((count, 3), dtype="<f4")
        color[0, 0] = .5
        data = binary[8:] + color.tobytes()
        header["buffers"][0]["byteLength"] = len(data)
        views = header["bufferViews"]
        views.append({"buffer": 0, "byteOffset": len(binary) - 8, "byteLength": color.nbytes})
        accessors = header["accessors"]
        accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                          "count": count, "type": "VEC3"})
        attrs["COLOR_0"] = len(accessors) - 1
        binary = struct.pack("<I4s", len(data), b"BIN\0") + data
    asset = _write(tmp_path / "constant-uv.glb", header, binary)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    assert report["base_color_filter"] == scope
    if scope != "unsupported" and blue_red != 1:
        assert code == 0, report
        assert report["texture_probe"]["texel_cells"] == report["input_faces"]
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
    else:
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"
        if blue_red == 1:
            assert report["texture_probe"]["unavailable"] == "interpolated_vertex_color"


@pytest.mark.parametrize("u_range,min_filter,exported", [
    ((.18, .22), 9729, True),
    ((1.18, 1.22), 9729, True),
    ((.44, .49), 9729, False),
    ((.98, 1.02), 9729, False),
    ((.18, .22), 9987, False),
])
def test_linear_glb_checks_every_contributing_neighbor(tmp_path, capsys, u_range, min_filter, exported):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    source = load_model(tmp_path / "control__stacked-two.glb").mesh
    vertices = source.triangles.reshape(-1, 3)
    mesh = trimesh.Trimesh(vertices, np.arange(len(vertices)).reshape(-1, 3), process=False)
    lower = source.triangles_center[:, 1] < -17
    u = np.where(lower[:, None], [u_range[0], u_range[0], u_range[1]], [.68, .68, .72])
    uv = np.column_stack((u.ravel(), np.tile([.25, .75, .25], len(lower))))
    rgb = np.empty((2, 8, 3), dtype=np.uint8)
    rgb[:, :4], rgb[:, 4:] = [255, 0, 0], [0, 0, 255]
    mesh.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=Image.fromarray(rgb)))
    raw = trimesh.Scene(mesh).export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    header["samplers"] = [_sampler(min_filter, 9729)]
    header["textures"][0]["sampler"] = 0
    asset = _write(tmp_path / "linear.glb", header, raw[20+size:])
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if exported:
        assert code == 0, report
        assert report["base_color_filter"] == "linear_uniform_neighborhood"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
        assert report["texture_probe"]["texel_cells"] > 0
    else:
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"


def _linear_atlas_asset(tmp_path, corners, blue_texel, sampler, transform=None, *, atlas_size=(8, 8), blue_sampler=None):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    source = load_model(tmp_path / "control__stacked-two.glb").mesh
    lower = source.triangles_center[:, 1] < -17
    width, height = atlas_size
    atlas = np.full((height, width, 3), [255, 0, 0], dtype=np.uint8)
    col, row = blue_texel
    atlas[row, col] = [0, 0, 255]
    triangles = np.array(corners).reshape(-1, 3, 2)
    # Trimesh exports V-up visual UVs to top-left glTF coordinates.
    triangles[:, :, 1] = 1 - triangles[:, :, 1]
    blue_image = Image.new("RGB", (1, 1), "blue")
    if blue_sampler is not None:
        blue_image = Image.new("RGB", (8, 8), "blue")
        blue_image.putpixel((7, 7), (255, 0, 0))
    scene = trimesh.Scene()
    for mask, name, image in ((lower, "red", Image.fromarray(atlas)), (~lower, "blue", blue_image)):
        vertices = source.triangles[mask].reshape(-1, 3)
        mesh = trimesh.Trimesh(vertices, np.arange(len(vertices)).reshape(-1, 3), process=False)
        uv = (np.full((len(vertices), 2), 5 / 16) if name == "blue" and blue_sampler is not None
              else triangles[np.arange(mask.sum()) % len(triangles)].reshape(-1, 2))
        mesh.visual = TextureVisuals(
            uv=uv,
            material=PBRMaterial(name=name, baseColorTexture=image),
        )
        scene.add_geometry(mesh)
    raw = scene.export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    header["samplers"] = [sampler]
    for texture in header["textures"]:
        texture["sampler"] = 0
    if blue_sampler is not None:
        header["samplers"].append(blue_sampler)
        blue_material = next(m for m in header["materials"] if m["name"] == "blue")
        ref = blue_material["pbrMetallicRoughness"]["baseColorTexture"]
        header["textures"][ref["index"]]["sampler"] = 1
    if transform is not None:
        header["extensionsUsed"] = ["KHR_texture_transform"]
        for material in header["materials"]:
            if material["name"] == "red":
                ref = material["pbrMetallicRoughness"]["baseColorTexture"]
                ref["extensions"] = {"KHR_texture_transform": {"offset": transform}}
    return _write(tmp_path / "diagonal-linear.glb", header, raw[20+size:])


@pytest.mark.parametrize("min_filter,mag_filter,crossing,exported", [
    (9728, None, False, True),
    (None, None, False, False),
    (9728, None, True, False),
    (9728, 9728, False, True),
    (9728, 9728, True, False),
])
def test_mixed_material_filter_proof_includes_clamp_mapping(
        tmp_path, capsys, min_filter, mag_filter, crossing, exported):
    clamp = {**_sampler(min_filter, mag_filter), "wrapS": 33071}
    left = .04 if crossing else .18
    corners = [[left, .18], [.25, .18], [left, .31]]
    asset = _linear_atlas_asset(tmp_path, corners, (7, 7), clamp, blue_sampler=_sampler(9728, 9729))
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if exported:
        assert code == 0, report
        assert report["base_color_filter"] == "linear_uniform_neighborhood"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
    else:
        assert code == 2 and not output.exists()
        assert report["base_color_filter"] == "unsupported"
        assert report["reason"] == "texture_sampling_unavailable"
        if crossing:
            assert any("could not be mapped" in w for w in report["warnings"])


@pytest.mark.parametrize("corners,blue_texel,offset,exported", [
    ([[.18, .18], [.72, .18], [.18, .72]], (5, 5), (0, 0), True),
    ([[.18, .18], [.72, .18], [.18, .72]], (5, 5), (-1, -1), True),
    ([[.32, .32], [.88, .32], [.32, .88]], (5, 5), (0, 0), False),
    ([[.10, .10], [1.11, 1.11], [1.10, 1.11]], (5, 1), (0, 0), True),
    ([[.10, .10], [1.11, 1.11], [1.10, 1.11]], (5, 1), (-2, -3), True),
    ([[.10, .10], [1.11, 1.11], [1.10, 1.11]], (5, 1), (0, .32), False),
    ([[.25, .25], [.875, .25], [.25, .875]], (5, 5), (0, 0), True),
    ([[.25, .25], [.875 + 2**-12, .25], [.25, .875 + 2**-12]], (5, 5), (0, 0), False),
    ([[.5625, .61], [.5625, .79], [.5625, .70]], (5, 5), (0, 0), True),
    ([[.5625, .61], [.5625, .79], [.5625, .70]], (5, 5), (2**-12, 0), False),
    ([[.5625, .6875]] * 3, (5, 5), (0, 0), True),
    ([[.5625, .6875]] * 3, (5, 5), (2**-12, 0), False),
], ids=["diagonal", "diagonal-offset", "bilinear-only-color", "repeat", "repeat-offset", "repeat-blend",
        "corner-contact", "corner-interior", "line-contact", "line-interior", "point-contact", "point-interior"])
def test_linear_glb_checks_support_against_uv_triangle(
    tmp_path, capsys, corners, blue_texel, offset, exported
):
    asset = _linear_atlas_asset(tmp_path, np.array(corners) + offset, blue_texel, _sampler(9729, 9729))
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if exported:
        assert code == 0, (report.get("reason"), report.get("warnings"))
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
        with zipfile.ZipFile(output) as archive:
            assert json.loads(archive.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0
    else:
        # The blue texel has positive bilinear weight, but its nearest cell
        # is outside the triangle. A nearest-only audit would miss the color.
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"


def test_linear_repeat_support_bounds_expansion_before_allocation(monkeypatch):
    from colorsplit import texture_samples

    pixels = np.full((8, 8, 3), [255, 0, 0], dtype=np.uint8)
    pixels[1, 5] = [0, 0, 255]
    # Both extents pass the coordinate limit. Their product exceeds int64.
    uv = np.array([[[.10, .10], [2**33, 2**33], [2**33 - 1, 2**33]]])
    span = texture_samples.TextureSpan(0, 1, uv, Image.fromarray(pixels), np.ones(3), None, top_left=True)
    arange = np.arange

    def bounded_arange(start, end):
        assert end - start <= 8
        return arange(start, end)

    monkeypatch.setattr(texture_samples.np, "arange", bounded_arange)
    assert not texture_samples.linear_neighborhoods_uniform([span])


def test_linear_zero_weight_exact_checks_share_budget(monkeypatch):
    from colorsplit import texture_samples

    pixels = np.full((8, 8, 3), [255, 0, 0], dtype=np.uint8)
    pixels[5, 5] = [0, 0, 255]
    uv = np.array([[[.25, .25], [.875, .25], [.25, .875]]])
    first = texture_samples.TextureSpan(0, 1, uv, Image.fromarray(pixels), np.ones(3), None, top_left=True)
    second = texture_samples.TextureSpan(1, 2, uv, first.image, first.factor, None, top_left=True)
    monkeypatch.setattr(texture_samples, "_EXACT_BILINEAR_CHECK_LIMIT", 1)
    assert texture_samples.linear_neighborhoods_uniform([first])
    assert not texture_samples.linear_neighborhoods_uniform([first, second])


@pytest.mark.parametrize("min_filter,mag_filter", [
    (9729, 9729), (9729, None), (9728, None), (9728, 9729), (9729, 9728), (9728, 9728),
], ids=["explicit-linear", "linear-min-omitted-mag", "nearest-min-omitted-mag",
        "nearest-min-linear-mag", "linear-min-nearest-mag", "explicit-nearest"])
@pytest.mark.parametrize("wrap_axis,corners,blue_texel,transform,exported", [
    ("wrapS", [[.18, .18], [.72, .18], [.18, .72]], (5, 5), None, True),
    ("wrapT", [[.18, .18], [.72, .18], [.18, .72]], (5, 5), None, True),
    ("wrapS", [[-.07, .18], [.47, .18], [-.07, .72]], (5, 5), [.25, 0], True),
    ("wrapS", [[.0625, .18], [.25, .18], [.0625, .31]], (7, 1), None, True),
    ("wrapS", [[.0625 - 2**-12, .18], [.25, .18], [.0625 - 2**-12, .31]], (7, 1), None, False),
    ("wrapS", [[.01, .18], [.03, .18], [.01, .31]], (7, 1), None, True),
    ("wrapS", [[-.04, .19], [.02, .19], [-.04, .29]], (7, 1), None, True),
    ("wrapS", [[.97, .19], [1.01, .19], [.97, .29]], (0, 1), None, True),
    ("wrapT", [[.19, -.04], [.19, .02], [.29, -.04]], (1, 7), None, True),
    ("wrapS", [[.46, .19], [.52, .19], [.46, .29]], (7, 1), [-.5, 0], True),
    ("wrapS", [[-.04, .19], [.02, .19], [-.04, .29]], (0, 1), None, False),
    ("wrapS", [[.18, .18], [.72, .18], [.18, .72]], (7, 1), [-.17, 0], False),
], ids=["interior-u", "interior-v", "transform-into-interior", "outer-texel-center", "just-outside-center",
        "near-seam-left", "outside-left", "outside-right", "outside-top", "transform-onto-left-edge",
        "edge-texel-mixes", "transform-crosses-center"])
def test_linear_clamp_only_with_repeat_equivalent_uvs(
    tmp_path, capsys, wrap_axis, corners, blue_texel, transform, exported, min_filter, mag_filter
):
    sampler = _sampler(min_filter, mag_filter)
    sampler[wrap_axis] = 33071
    asset = _linear_atlas_asset(tmp_path, corners, blue_texel, sampler, transform)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if exported:
        assert code == 0, (report.get("reason"), report.get("warnings"))
        assert report["base_color_filter"] == "linear_uniform_neighborhood"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
    else:
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"
        if min_filter == 9728:
            assert report["base_color_filter"] == "unsupported"


@pytest.mark.parametrize("min_filter,mag_filter", [
    (9729, 9729), (9729, None), (9728, None), (9728, 9729), (9729, 9728), (9728, 9728),
], ids=["explicit-linear", "linear-min-omitted-mag", "nearest-min-omitted-mag",
        "nearest-min-linear-mag", "linear-min-nearest-mag", "explicit-nearest"])
@pytest.mark.parametrize("axis,tile,blue_texel,crosses,transform,exported", [
    (0, 0, (6, 1), False, None, True),
    (0, 2, (6, 1), False, None, True),
    (0, 1, (6, 1), False, None, True),
    (0, -1, (6, 1), False, None, True),
    (0, -2, (6, 1), False, None, True),
    (1, 1, (1, 6), False, None, True),
    (0, -1, (6, 1), False, [-1.25, 0], True),
    (0, 1, (1, 1), False, None, False),
    (0, 1, (6, 1), True, None, False),
], ids=["tile-zero", "positive-even", "positive-odd", "negative-odd", "negative-even",
        "vertical-odd", "transformed-negative-odd", "reflected-color", "crossing"])
def test_linear_mirror_checks_addressed_texels(
    tmp_path, capsys, axis, tile, blue_texel, crosses, transform, exported, min_filter, mag_filter
):
    corners = np.array([[.19, .19], [.29, .19], [.19, .29]])
    if tile % 2:
        corners[:, axis] = 1 - corners[:, axis]
    corners[:, axis] += tile
    if crosses:
        corners[0, axis] = tile + 1.01
    if transform is not None:
        corners -= transform
    sampler = _sampler(min_filter, mag_filter)
    sampler[("wrapS", "wrapT")[axis]] = 33648
    asset = _linear_atlas_asset(tmp_path, corners, blue_texel, sampler, transform)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if exported:
        assert code == 0, (report.get("reason"), report.get("warnings"))
        assert report["base_color_filter"] == "linear_uniform_neighborhood"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
    else:
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"
        if min_filter == 9728:
            assert report["base_color_filter"] == "unsupported"


def test_linear_clamp_edge_requires_representable_center():
    from colorsplit.gltf_uv import repeat_equivalent_uv

    uv = np.array([[-.08, .19], [.02, .19], [-.04, .29]])
    faces = np.array([[0, 1, 2]])
    assert repeat_equivalent_uv(uv, faces, (3, 8), (33071, 10497)) is None


@pytest.mark.parametrize("wrap", [33071, 33648], ids=["clamp", "mirror"])
@pytest.mark.parametrize("singleton_axis", [0, 1], ids=["one-column", "one-row"])
@pytest.mark.parametrize("crosses_color", [False, True], ids=["solid-band", "mixed-band"])
def test_linear_wrap_on_single_texel_axis(tmp_path, capsys, wrap, singleton_axis, crosses_color):
    corners = np.array([[-.33, .16], [1.33, .16], [-.10, .22]])
    atlas_size = (1, 8)
    blue_texel = (0, 2 if crosses_color else 5)
    if singleton_axis == 1:
        corners = corners[:, ::-1]
        atlas_size = atlas_size[::-1]
        blue_texel = blue_texel[::-1]
    sampler = _sampler(9729, 9729)
    sampler[("wrapS", "wrapT")[singleton_axis]] = wrap
    asset = _linear_atlas_asset(tmp_path, corners, blue_texel, sampler, atlas_size=atlas_size)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if crosses_color:
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"
    else:
        assert code == 0, (report.get("reason"), report.get("warnings"))
        assert report["base_color_filter"] == "linear_uniform_neighborhood"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}


@pytest.mark.parametrize("tile,variant,exported", [
    (1, "solid", True),
    (-1, "solid", True),
    (2, "solid", True),
    (1, "crosses", False),
    (1, "mixed", False),
], ids=["positive-odd", "negative-odd", "even", "crosses-tile", "reflected-color"])
def test_linear_mirror_separate_tiles_in_one_primitive(tmp_path, capsys, tile, variant, exported):
    first = np.array([[.19, .19], [.29, .19], [.19, .29]])
    second = first.copy()
    if variant == "mixed":
        second[:, 0] += .40
    if tile % 2:
        second[:, 0] = 1 - second[:, 0]
    second[:, 0] += tile
    if variant == "crosses":
        second[0, 0] = tile - .10
    sampler = _sampler(9729, 9729)
    sampler["wrapS"] = 33648
    asset = _linear_atlas_asset(tmp_path, [first, second], (5, 1), sampler)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if exported:
        assert code == 0, (report.get("reason"), report.get("warnings"))
        assert report["base_color_filter"] == "linear_uniform_neighborhood"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
    else:
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"


def test_linear_mirror_rejects_shared_vertex_across_tiles():
    from colorsplit.gltf_uv import repeat_equivalent_uv

    uv = np.array([[.19, .19], [.29, .19], [.19, .29], [1.71, .19], [1.81, .29]])
    faces = np.array([[0, 1, 2], [0, 3, 4]])
    assert repeat_equivalent_uv(uv, faces, (8, 8), (33648, 10497)) is None


@pytest.mark.parametrize("regions,blue_texel,exported", [
    (([-.04, .02, -.04], [.19, .29, .19]), (7, 1), True),
    (([.97, 1.01, .97], [.19, .29, .19]), (4, 1), True),
    (([-.04, .02, -.04], [.97, 1.01, .97]), (4, 1), True),
    (([-.04, .02, -.04], [.01, .29, .19]), (7, 1), False),
    (([-.04, .02, -.04], [.19, .29, .19]), (1, 1), False),
], ids=["left-and-interior", "right-and-interior", "opposing-edges", "crosses-center", "interior-mixes"])
def test_linear_clamp_separate_regions_in_one_primitive(tmp_path, capsys, regions, blue_texel, exported):
    corners = [np.column_stack((u, [.19, .19, .29])) for u in regions]
    sampler = _sampler(9729, 9729)
    sampler["wrapS"] = 33071
    asset = _linear_atlas_asset(tmp_path, corners, blue_texel, sampler)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if exported:
        assert code == 0, (report.get("reason"), report.get("warnings"))
        assert report["base_color_filter"] == "linear_uniform_neighborhood"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
    else:
        assert code == 2 and not output.exists()
        assert report["reason"] == "texture_sampling_unavailable"


def test_linear_clamp_regions_agree_on_shared_center_vertex():
    from colorsplit.gltf_uv import repeat_equivalent_uv

    uv = np.array([[.0625, .19], [-.04, .19], [.02, .29], [.19, .19], [.29, .29]])
    faces = np.array([[0, 1, 2], [0, 3, 4]])
    equivalent = repeat_equivalent_uv(uv, faces, (8, 8), (33071, 10497))
    expected = uv.copy()
    expected[:3, 0] = .0625
    np.testing.assert_array_equal(equivalent, expected)


@pytest.mark.parametrize("u_red, delta, mag_filter, expected_code, vertex_case", [
    (.25, 0., 9728, 0, None),
    (.25, 1 / 1024, 9728, 2, None),
    (7 / 16, 0., 9729, 0, None),  # Exact texel center next to an unlike texel.
    (.25, 0., 9729, 0, None),     # Uniform off-center neighborhood.
    (31 / 64, 0., 9729, 2, None),  # Positive weights on two unlike texels.
    (.25, 1 / 1024, 9729, 2, None),  # Uniform neighborhood, but minification is possible.
    pytest.param(7 / 16, 0., None, 0, None, id="omitted-mag-at-texel-center"),
    pytest.param(.25, 0., None, 0, None, id="omitted-mag-uniform-neighborhood"),
    pytest.param(31 / 64, 0., None, 2, None, id="omitted-mag-mixed-neighborhood"),
    pytest.param(.25, 1 / 1024, None, 2, None, id="omitted-mag-possible-minification"),
    pytest.param(5 / 16, 0., 9728, 0, "outside", id="vertex-red-outside-nearest-support"),
    pytest.param(5 / 16, 0., 9728, 2, "center", id="vertex-red-at-nearest-center"),
    pytest.param(5 / 16, 1 / 1024, 9728, 2, "outside", id="vertex-red-possible-minification"),
    pytest.param(5 / 16, 0., 9729, 0, "outside", id="vertex-red-outside-linear-support"),
    pytest.param(5 / 16, 0., 9729, 2, "center", id="vertex-red-at-linear-center"),
    pytest.param(5 / 16, 0., 9729, 2, "mixed", id="vertex-red-in-mixed-linear-support"),
    pytest.param(5 / 16, 0., None, 0, "omitted-mag", id="vertex-omitted-mag-proven"),
    pytest.param(5 / 16, 0., None, 2, "omitted-mag-mixed", id="vertex-omitted-mag-mixed"),
    pytest.param(5 / 16, 0., None, 2, "omitted-both", id="vertex-omitted-both"),
    pytest.param(5 / 16, 0., None, 0, "omitted-mag-linear-min", id="vertex-omitted-mag-linear-min-proven"),
    pytest.param(5 / 16, 0., None, 2, "omitted-mag-linear-min-mixed", id="vertex-omitted-mag-linear-min-mixed"),
])
def test_mipmapped_glb_magnification_on_fixed_face_uv(
        tmp_path, capsys, u_red, delta, mag_filter, expected_code, vertex_case):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    source = load_model(tmp_path / "control__stacked-two.glb").mesh
    vertices = source.triangles.reshape(-1, 3)
    mesh = trimesh.Trimesh(vertices, np.arange(len(vertices)).reshape(-1, 3), process=False)
    lower = source.triangles_center[:, 1] < -17
    u = np.repeat(np.where(lower, u_red, 13 / 16), 3)
    u[0] += delta
    uv = np.column_stack((u, np.full(len(u), .25)))
    rgb = np.array([[[255, 0, 0]] * 4 + [[0, 0, 255]] * 4], dtype=np.uint8)
    if vertex_case:
        rgb[0, :4] = [0, 255, 0]
        center = int(u[0] * rgb.shape[1])
        rgb[0, center if vertex_case == "center" else center - 1, 0] = 1
        if vertex_case in ("mixed", "omitted-mag-mixed", "omitted-mag-linear-min-mixed"):
            uv[:3, 0] -= 1 / 32
    image = Image.fromarray(rgb)
    mesh.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=image))
    raw = trimesh.Scene(mesh).export(file_type="glb")
    size = struct.unpack_from("<I", raw, 12)[0]
    header = json.loads(raw[20:20+size])
    min_filter = 9987
    if vertex_case in ("omitted-mag", "omitted-mag-mixed"):
        min_filter = 9728
    elif vertex_case in ("omitted-mag-linear-min", "omitted-mag-linear-min-mixed"):
        min_filter = 9729
    elif vertex_case == "omitted-both":
        min_filter = None
    header["samplers"] = [_sampler(min_filter, mag_filter)]
    header["textures"][0]["sampler"] = 0
    binary = raw[20 + size:]
    if vertex_case:
        color = np.ones((len(vertices), 3), dtype="<f4")
        color[0, 0] = .5
        data = binary[8:] + color.tobytes()
        header["buffers"][0]["byteLength"] = len(data)
        views = header["bufferViews"]
        views.append({"buffer": 0, "byteOffset": len(binary) - 8, "byteLength": color.nbytes})
        accessors = header["accessors"]
        accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                          "count": len(color), "type": "VEC3"})
        header["meshes"][0]["primitives"][0]["attributes"]["COLOR_0"] = len(accessors) - 1
        binary = struct.pack("<I4s", len(data), b"BIN\0") + data
    asset = _write(tmp_path / "mipmapped-fixed-faces.glb", header, binary)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    assert code == expected_code, report
    if expected_code == 0:
        expected_scope = "nearest_magnification" if mag_filter == 9728 else "linear_uniform_neighborhood"
        assert report["base_color_filter"] == expected_scope
        if vertex_case in ("omitted-mag", "omitted-mag-linear-min"):
            assert all("assumes nearest" not in warning for warning in report["warnings"])
        assert report["texture_probe"]["texel_cells"] == report["input_faces"]
        assert _material_colors(output) == ({"#00FF00", "#0000FF"} if vertex_case else {"#FF0000", "#0000FF"})
        with zipfile.ZipFile(output) as bundle:
            assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0
    else:
        assert report["reason"] == "texture_sampling_unavailable"
        assert not output.exists()
        if vertex_case == "center":
            expected_scope = "nearest_magnification" if mag_filter == 9728 else "linear_uniform_neighborhood"
            assert report["base_color_filter"] == expected_scope
            assert report["texture_probe"]["unavailable"] == "interpolated_vertex_color"
        if vertex_case in ("omitted-mag-mixed", "omitted-both"):
            assert report["base_color_filter"] == "nearest_assumed"
            assert report["texture_probe"]["unavailable"] == "interpolated_vertex_color"
        if vertex_case in ("mixed", "omitted-mag-linear-min-mixed") or delta:
            assert report["base_color_filter"] == "unsupported"


@pytest.mark.parametrize("component, normalized, transformed, expected_code", [
    (5123, True, False, 0),
    (5121, True, False, 0),
    (5123, True, True, 0),
    (5123, False, False, 1),
])
def test_gltf_decodes_normalized_base_color_uv(tmp_path, capsys, component, normalized, transformed, expected_code):
    header, binary = _scene(tmp_path)
    header["samplers"] = [_sampler()]
    header["textures"][0]["sampler"] = 0
    reference = _write(tmp_path / "float-uv.glb", header, binary)
    attrs = header["meshes"][0]["primitives"][0]["attributes"]
    accessor = header["accessors"][attrs["TEXCOORD_0"]]
    view = header["bufferViews"][accessor["bufferView"]]
    offset = 8 + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    uv = np.frombuffer(binary, dtype="<f4", count=2 * accessor["count"], offset=offset).reshape(-1, 2)
    dtype = np.dtype("u1" if component == 5121 else "<u2")
    maximum = np.iinfo(dtype).max
    encoded = np.rint(uv * maximum).astype(dtype)
    # Each vertex attribute element starts on a four-byte boundary.
    packed = np.zeros((len(uv), 4), dtype=np.uint8)
    packed[:, :2 * dtype.itemsize] = encoded.view(np.uint8).reshape(len(uv), -1)
    blob = bytearray(binary)
    blob[offset:offset+packed.nbytes] = packed.tobytes()
    view.update(byteLength=packed.nbytes, byteStride=4)
    accessor.update(componentType=component, normalized=normalized)
    for key in ("min", "max"):
        accessor.pop(key, None)
    if transformed:
        attrs["TEXCOORD_1"] = attrs.pop("TEXCOORD_0")
        header["extensionsUsed"] = ["KHR_texture_transform"]
        ref = header["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]
        ref["extensions"] = {"KHR_texture_transform": {"texCoord": 1, "offset": [1, 0]}}
    asset = _write(tmp_path / "integer-uv.glb", header, blob)
    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    captured = capsys.readouterr()
    report = json.loads(captured.out or captured.err)
    assert code == expected_code, report
    if expected_code == 1:
        assert "normalized" in report["reason"]
        assert not output.exists()
        return

    assert report["score"] == 1
    assert _material_colors(output) == {"#3E66DC", "#F83D48"}
    source = load_model(asset)
    np.testing.assert_array_equal(source.face_rgb, load_model(reference).face_rgb)
    corners = source.texture_spans[0].uv_at_corners
    expected = encoded.astype(float).reshape(corners.shape) / maximum
    if transformed:
        expected[..., 0] += 1
    np.testing.assert_allclose(corners, expected, atol=0, rtol=0)


@pytest.mark.parametrize("component, storage, changed_vertices, red_factor, atlas_red", [
    (5121, "u1", 1, 1, None), (5123, "<u2", 1, 1, None),
    (5123, "<u2", 3, 1, None), (5123, "<u2", 0, 1, None),
    pytest.param(5123, "<u2", 1, 0, None, id="zero-masked-red"),
    pytest.param(5123, "<u2", 1, 1e-12, None, id="tiny-nonzero-red"),
    pytest.param(5123, "<u2", 1, 1, 0, id="black-red-channel"),
    pytest.param(5123, "<u2", 1, 1, (12, 16), id="one-contributing-red-texel"),
    pytest.param(5123, "<u2", 1, 1, (0, 0), id="one-uncovered-red-texel"),
])
def test_textured_glb_normalizes_vertex_rgb_factors(tmp_path, capsys, component, storage,
                                                  changed_vertices, red_factor, atlas_red):
    import base64
    from copy import deepcopy

    from colorsplit.texture_samples import TextureFootprints, gather

    header, binary = _scene(tmp_path)
    header["samplers"] = [_sampler()]
    header["textures"][0]["sampler"] = 0
    header["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"] = [red_factor, 1, 1, 1]
    if atlas_red is not None:
        image = header["images"][0]
        view = header["bufferViews"][image.pop("bufferView")]
        start = 8 + view.get("byteOffset", 0)
        with Image.open(BytesIO(binary[start:start + view["byteLength"]])) as original:
            pixels = np.array(original.convert("RGB"))
        pixels[..., 0] = 0
        if atlas_red != 0:
            row, column = atlas_red
            pixels[row, column, 0] = 1
        payload = BytesIO()
        Image.fromarray(pixels).save(payload, format="PNG")
        image["uri"] = "data:image/png;base64," + base64.b64encode(payload.getvalue()).decode("ascii")
    count = header["accessors"][header["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]["count"]
    maximum = np.iinfo(storage).max
    encoded = np.rint(np.array([.5, .25, .75, 1.]) * maximum).astype(storage)
    encoded = np.tile(encoded, (count, 1))
    encoded[:changed_vertices, 0] += maximum // 8
    decoded = encoded.astype(np.float64) / maximum
    models = {}
    for encoding, color, color_component in (
        ("float", decoded.astype("<f4"), 5126),
        ("normalized", encoded, component),
    ):
        document = deepcopy(header)
        data = binary[8:] + color.tobytes()
        document["buffers"][0]["byteLength"] = len(data)
        views = document["bufferViews"]
        views.append({"buffer": 0, "byteOffset": len(binary) - 8,
                      "byteLength": color.nbytes})
        accessors = document["accessors"]
        accessors.append({"bufferView": len(views)-1, "componentType": color_component,
                          "count": count, "type": "VEC4", "normalized": encoding == "normalized"})
        attrs = document["meshes"][0]["primitives"][0]["attributes"]
        attrs["COLOR_0"] = len(accessors) - 1
        path = _write(tmp_path / f"{encoding}-color.glb", document,
                      struct.pack("<I4s", len(data), b"BIN\x00") + data)
        models[encoding] = load_model(path, capture_uv=True)

    reference = models["float"]
    actual = models["normalized"]
    assert len(np.unique(reference.face_rgb, axis=0)) >= 2
    np.testing.assert_array_equal(actual.face_rgb, reference.face_rgb)
    span = actual.texture_spans[0]
    if changed_vertices:
        np.testing.assert_array_equal(span.factor, [red_factor, 1, 1])
        np.testing.assert_array_equal(span.vertex_at_corners, decoded[actual.mesh.faces, :3])
    else:
        assert span.vertex_at_corners is None
        np.testing.assert_array_equal(span.factor, decoded[0, :3])
    ids = np.arange(len(reference.face_rgb))
    weights = np.tile([.25, .5, .25], (len(ids), 1))
    sampled = gather(actual, ids, weights, {})
    np.testing.assert_array_equal(sampled, gather(reference, ids, weights, {}))
    black_sampled_red = atlas_red in (0, (0, 0))
    should_export = changed_vertices != 1 or red_factor == 0 or black_sampled_red
    if should_export:
        for face, _, rgb, _ in TextureFootprints(actual, actual.mesh):
            np.testing.assert_array_equal(rgb, sampled[face])

    output = tmp_path / "vertex-multiplier.zip"
    code = main(["split", str(path), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if not should_export:
        assert code == 2, report
        assert report["reason"] == "texture_sampling_unavailable"
        assert report["texture_probe"]["unavailable"] == "interpolated_vertex_color"
        assert not output.exists()
    else:
        assert code == 0, report
        assert report["score"] == 1.0
        assert report["texture_probe"]["texel_cells"] == 320
        colors = _material_colors(output)
        if red_factor == 0 or black_sampled_red:
            assert colors == {"#0033C2", "#001C3E"}
        else:
            assert len(colors) == 2 and "#2B33C2" in colors
            if changed_vertices == 0:
                assert "#B61C3E" in colors
        with zipfile.ZipFile(output) as bundle:
            assert json.loads(bundle.read("report.json"))["assembly_roundtrip"]["overlap_mm3"] == 0


@pytest.mark.parametrize("green_multiplier", [0.0, 0.5])
def test_mipmapped_varying_uv_with_vertex_mask(tmp_path, capsys, green_multiplier):
    header, binary = _scene(tmp_path)
    primitive = header["meshes"][0]["primitives"][0]
    # The shared image varies only in green. The UVs still vary within faces.
    image = np.array([[[255, 0, 255], [255, 255, 255]]], dtype=np.uint8)
    png = BytesIO()
    Image.fromarray(image).save(png, format="PNG")
    data = bytearray(binary[8:])
    image_view = header["bufferViews"][header["images"][0]["bufferView"]]
    image_view.update(byteOffset=len(data), byteLength=len(png.getvalue()))
    data.extend(png.getvalue())
    data.extend(b"\0" * (-len(data) % 4))

    uv_accessor = header["accessors"][primitive["attributes"]["TEXCOORD_0"]]
    uv_view = header["bufferViews"][uv_accessor["bufferView"]]
    uv = np.frombuffer(data, dtype="<f4", count=2 * uv_accessor["count"],
                       offset=uv_view.get("byteOffset", 0) + uv_accessor.get("byteOffset", 0)).reshape(-1, 2)
    red = (uv[:, 0] < .5).astype(np.float32)
    rgb = np.column_stack((red, np.full(len(red), green_multiplier), 1 - red)).astype("<f4")
    del uv
    views, accessors = header["bufferViews"], header["accessors"]
    views.append({"buffer": 0, "byteOffset": len(data), "byteLength": rgb.nbytes})
    accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                      "count": len(rgb), "type": "VEC3"})
    primitive["attributes"]["COLOR_0"] = len(accessors) - 1
    data.extend(rgb.tobytes())
    header["buffers"][0]["byteLength"] = len(data)
    header["samplers"] = [_sampler(9987, None)]
    header["textures"][0]["sampler"] = 0
    asset = _write(tmp_path / "vertex-mask.glb", header, struct.pack("<I4s", len(data), b"BIN\0") + data)

    output = tmp_path / "print.zip"
    code = main(["split", str(asset), "-o", str(output)])
    report = json.loads(capsys.readouterr().out)
    if green_multiplier == 0:
        assert code == 0, report
        assert report["base_color_filter"] == "mipmapped_uniform_faces"
        assert _material_colors(output) == {"#FF0000", "#0000FF"}
        assert report["trajectory"]["max_overlap_mm3"] == 0
    else:
        assert code == 2
        assert report["reason"] == "texture_sampling_unavailable"
        assert not output.exists()
