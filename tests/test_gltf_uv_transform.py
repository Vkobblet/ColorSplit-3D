import base64
import io
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
import pytest

from colorsplit.io import load_model
from colorsplit.texture_samples import gather

RED, GREEN, BLUE, YELLOW = (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)


def fixture(path: Path, transform, uv0=(.125, .125), uv1=(.625, .625),
            wrap=(10497, 10497), omit_uv1=False, alpha="OPAQUE", factor=None, paint=None):
    if paint is None:
        paint = Image.new("RGB", (2, 2))
        paint.putdata((RED, GREEN, BLUE, YELLOW))
    png = io.BytesIO()
    paint.save(png, format="PNG")
    def corners(uv):
        return np.tile(uv, (3, 1)) if np.shape(uv) == (2,) else uv

    chunks = [np.array(x, dtype="<f4").tobytes() for x in (
        [[0, 0, 0], [1, 0, 0], [0, 1, 0]], corners(uv0), corners(uv1),
    )]
    binary = b"".join(chunks)
    views = [{"buffer": 0, "byteOffset": sum(map(len, chunks[:i])), "byteLength": len(c)}
             for i, c in enumerate(chunks)]
    spec = "KHR_texture_transform"
    base = {"index": 0}
    attrs = {"POSITION": 0, "TEXCOORD_0": 1}
    if not omit_uv1:
        attrs["TEXCOORD_1"] = 2
    doc = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}], "meshes": [{"primitives": [{"attributes": attrs, "material": 0}]}],
        "accessors": [{"bufferView": i, "componentType": 5126, "count": 3,
                       "type": "VEC3" if i == 0 else "VEC2"} for i in range(3)],
        "bufferViews": views, "buffers": [{"byteLength": len(binary)}],
        "materials": [{"pbrMetallicRoughness": {"baseColorTexture": base}, "alphaMode": alpha}],
        "textures": [{"source": 0, "sampler": 0}], "images": [
            {"uri": "data:image/png;base64," + base64.b64encode(png.getvalue()).decode()}],
        "samplers": [{"wrapS": wrap[0], "wrapT": wrap[1]}],
    }
    if factor is not None:
        doc["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"] = factor
    if transform is not None:
        doc["extensionsUsed"] = [spec]
        doc["extensionsRequired"] = [spec]
        base["extensions"] = {spec: transform}
    if path.suffix == ".gltf":
        doc["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(binary).decode()
        path.write_text(json.dumps(doc), encoding="utf-8")
    else:
        head = json.dumps(doc).encode()
        head += b" " * (-len(head) % 4)
        path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(head) + len(binary),
                                     len(head), 0x4E4F534A) + head
                         + struct.pack("<I4s", len(binary), b"BIN\0") + binary)
    return path


@pytest.mark.parametrize(("tx", "uv0", "wrap", "expected"), [
    ({}, (.125, .125), (10497, 10497), RED),
    ({"offset": [.5, 0]}, (.125, .125), (10497, 10497), GREEN),
    ({"scale": [1, 5]}, (.125, .125), (10497, 10497), BLUE),
    ({"rotation": np.pi / 2}, (.625, .125), (10497, 10497), YELLOW),
    ({"texCoord": 1}, (.125, .125), (10497, 10497), YELLOW),
    ({"scale": [2, 1], "rotation": np.pi / 2, "offset": [.75, 0]}, (.375, .125),
     (10497, 10497), YELLOW),
    ({"offset": [-.5, 0]}, (.125, .125), (10497, 10497), GREEN),
    ({"offset": [-.5, 0]}, (.125, .125), (33071, 33071), RED),
    ({"offset": [-.875, 0]}, (.125, .125), (33648, 33648), GREEN),
    ({"offset": [-.125, -.125]}, (.125, .125), (10497, 10497), RED),
])
def test_gltf_uv_pixels_match_centroid_and_projected_hits(tmp_path, tx, uv0, wrap, expected):
    source = fixture(tmp_path / "texture.glb", tx, uv0, wrap=wrap)
    initial = source.read_bytes()
    model = load_model(source, capture_uv=True)
    assert model.face_rgb.tolist() == [list(expected)]
    assert len(model.texture_spans) == 1
    assert gather(model, np.array([0]), np.array([[.2, .5, .3]]), {}).tolist() == [list(expected)]
    assert source.read_bytes() == initial


def test_separate_gltf_and_untransformed_control(tmp_path):
    old = fixture(tmp_path / "old.gltf", None)
    mapped = fixture(tmp_path / "mapped.gltf", {"offset": [.5, .5]})
    assert load_model(old).face_rgb.tolist() == [list(RED)]
    assert load_model(mapped).face_rgb.tolist() == [list(YELLOW)]


@pytest.mark.parametrize("tx,omit", [({"texCoord": 1}, True), ({"scale": [1]}, False),
                                      ({"rotation": True}, False), ({"offset": [0, float("inf")]}, False)])
def test_bad_uv_transforms_are_not_silently_discarded(tmp_path, tx, omit):
    with pytest.raises(ValueError, match="KHR_texture_transform"):
        load_model(fixture(tmp_path / "bad.gltf", tx, omit_uv1=omit))


def test_blended_material_not_eligible_for_opaque_projected_validation(tmp_path):
    model = load_model(fixture(tmp_path / "alpha.glb", {"offset": [.5, 0]}, alpha="BLEND"),
                       capture_uv=True)
    assert model.face_rgb.tolist() == [list(GREEN)]
    assert model.texture_spans == []



def test_projected_sample_interpolates_varying_transformed_uv(tmp_path):
    p = fixture(tmp_path / "varying.glb", {"offset": [.15, .15]},
                uv0=((.1, .1), (.7, .1), (.1, .7)))
    model = load_model(p, capture_uv=True)
    assert model.face_rgb.tolist() == [list(RED)]
    hits = gather(model, np.array([0, 0, 0]), np.eye(3), {})
    assert hits.tolist() == [list(RED), list(GREEN), list(BLUE)]



def test_transformed_material_does_not_quantize_linear_base_factor(tmp_path):
    p = fixture(tmp_path / "linear-factor.glb", {"offset": [.5, .5]},
                factor=[.01, .07, .14, 1.])
    model = load_model(p, capture_uv=True)
    # The source texel is yellow. Exact .01 linear produces 25 rather
    # than 28 (the result of first rounding the factor to 3/255).
    assert model.face_rgb.tolist() == [[25, 75, 0]]
    assert gather(model, np.array([0]), np.array([[.2, .5, .3]]), {}).tolist() == [[25, 75, 0]]


@pytest.mark.parametrize("factor", [[1.,1.,1.], [1.,1.,0.,True], [1.,1.,float("nan"),1.]])
def test_bad_transformed_base_factor_is_rejected(tmp_path, factor):
    p = fixture(tmp_path / "bad-factor.gltf", {}, factor=factor)
    with pytest.raises(ValueError, match="base-color factor"):
        load_model(p)


def test_full_4k_base_texture_samples_small_detail_at_native_resolution(tmp_path):
    with Image.new("RGB", (4096, 4096), RED) as texture:
        texture.putpixel((2560, 512), GREEN)
        source = fixture(tmp_path / "native-4k.glb", {"offset": [.5, 0]}, paint=texture)
    original = source.read_bytes()
    model = load_model(source, capture_uv=True)
    assert model.face_rgb.tolist() == [list(GREEN)]
    assert gather(model, np.array([0]), np.array([[.2, .5, .3]]), {}).tolist() == [list(GREEN)]
    assert model.texture_spans[0].image.size == (4096, 4096)
    assert source.read_bytes() == original


def test_base_texture_above_4k_pixel_budget_is_refused(tmp_path):
    with Image.new("L", (4097, 4096)) as texture:
        source = fixture(tmp_path / "above-budget.glb", None, paint=texture)
    with pytest.raises(ValueError, match="pixel limit"):
        load_model(source)


def test_gltf_geometry_copy_does_not_duplicate_texture_material(tmp_path, monkeypatch):
    from colorsplit import io as model_io

    source = fixture(tmp_path / "geometry-copy.glb", {"offset": [.5, 0]})
    original_load = model_io.trimesh.load_scene

    def unexpected_copy():
        pytest.fail("glTF assembly copied the decoded material")

    def instrumented_load(*args, **kwargs):
        scene = original_load(*args, **kwargs)
        for mesh in scene.geometry.values():
            if mesh.visual.kind == "texture":
                monkeypatch.setattr(mesh.visual.material, "copy", unexpected_copy)
        return scene

    monkeypatch.setattr(model_io.trimesh, "load_scene", instrumented_load)
    model = load_model(source, capture_uv=True)
    assert model.face_rgb.tolist() == [list(GREEN)]
    np.testing.assert_array_equal(model.mesh.bounds, [[0, 0, 0], [1000, 0, 1000]])
    assert gather(model, np.array([0]), np.array([[.2, .5, .3]]), {}).tolist() == [list(GREEN)]


@pytest.mark.parametrize(("wrap", "uv", "expected"), [
    ((33071, 10497), (1.125, .125), GREEN),
    ((33648, 10497), (-.875, .125), GREEN),
    ((10497, 33071), (.125, 1.125), BLUE),
    ((10497, 33648), (.125, -.875), BLUE),
    ((33071, 33071), (1., 1.), YELLOW),
])
def test_core_sampler_without_transform_honors_each_wrap_axis(tmp_path, wrap, uv, expected):
    path = fixture(tmp_path / "core-sampler.glb", None, uv0=uv, wrap=wrap)
    initial = path.read_bytes()
    model = load_model(path, capture_uv=True)
    assert model.face_rgb.tolist() == [list(expected)]
    assert len(model.texture_spans) == 1
    assert gather(model, np.array([0]), np.array([[.25, .5, .25]]), {}).tolist() == [list(expected)]
    assert path.read_bytes() == initial


def test_core_texture_info_can_choose_second_uv_set(tmp_path):
    path = fixture(tmp_path / "core-uv1.gltf", None)
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["texCoord"] = 1
    path.write_text(json.dumps(doc), encoding="utf-8")
    model = load_model(path, capture_uv=True)
    assert model.face_rgb.tolist() == [list(YELLOW)]
    assert gather(model, np.array([0]), np.array([[.25, .5, .25]]), {}).tolist() == [list(YELLOW)]


def test_invalid_core_sampler_cannot_fallback_to_repeat(tmp_path):
    source = fixture(tmp_path / "unknown-wrap.glb", None, wrap=(12345, 10497))
    with pytest.raises(ValueError, match="unsupported texture wrap"):
        load_model(source)
