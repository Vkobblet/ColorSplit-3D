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
            wrap=(10497, 10497), omit_uv1=False, alpha="OPAQUE"):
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
