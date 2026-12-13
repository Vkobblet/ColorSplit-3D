import json

import pytest

from colorsplit.gltf_alpha import BLEND_WARNING, MASK_WARNING, alpha_warnings
from colorsplit.io import load_geometry_groups, load_model
from test_gltf_uv_transform import fixture


def document(material, attributes=None):
    return {
        "scene": 0, "scenes": [{"nodes": [0]}, {"nodes": [2]}],
        "nodes": [{"children": [1]}, {"mesh": 0}, {"mesh": 1}],
        "meshes": [{"primitives": [
            {"attributes": attributes or {}, "material": 0},
            {"mode": 1, "material": 1},
        ]}, {"primitives": [{"material": 1}]}],
        "materials": [material, {"alphaMode": "BLEND"}],
        "accessors": [{"type": "VEC3"}, {"type": "VEC4"}],
    }


@pytest.mark.parametrize(("material", "attrs", "expected"), [
    ({}, {}, []),
    ({"alphaMode": "OPAQUE", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 0]}}, {}, []),
    ({"alphaMode": "BLEND"}, {}, [BLEND_WARNING]),
    ({"alphaMode": "MASK"}, {}, []),
    ({"alphaMode": "MASK", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, .5]}}, {}, []),
    ({"alphaMode": "MASK", "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, .49]}}, {},
     [MASK_WARNING]),
    ({"alphaMode": "MASK"}, {"COLOR_0": 0}, []),
    ({"alphaMode": "MASK"}, {"COLOR_0": 1}, [MASK_WARNING]),
    ({"alphaMode": "MASK", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}, {},
     [MASK_WARNING]),
    ({"alphaMode": "MASK", "alphaCutoff": 0}, {"COLOR_0": 1}, []),
])
def test_alpha_advisory_is_scoped_to_reachable_triangles(material, attrs, expected):
    doc = document(material, attrs)
    assert alpha_warnings(doc) == expected
    doc["scene"] = 1
    assert alpha_warnings(doc) == [BLEND_WARNING]


@pytest.mark.parametrize("ext", [".glb", ".gltf"])
def test_advisory_reaches_import_preview_without_changing_samples(tmp_path, ext):
    opaque = load_model(fixture(tmp_path / ("opaque" + ext), {"offset": [.5, 0]}), capture_uv=True)
    for mode, warning in [("MASK", MASK_WARNING), ("BLEND", BLEND_WARNING)]:
        path = fixture(tmp_path / (mode + ext), {"offset": [.5, 0]}, alpha=mode)
        loaded = load_model(path, capture_uv=True)
        assert [x for x in loaded.warnings if x in (MASK_WARNING, BLEND_WARNING)] == [warning]
        assert warning not in load_geometry_groups(path)[1]
        assert loaded.face_rgb.tolist() == opaque.face_rgb.tolist()
        assert loaded.mesh.faces.tolist() == opaque.mesh.faces.tolist()
        assert loaded.mesh.vertices.tolist() == opaque.mesh.vertices.tolist()
        assert not loaded.texture_spans


def test_inactive_blend_material_does_not_warn_from_actual_default_scene(tmp_path):
    path = fixture(tmp_path / "scenes.gltf", None)
    doc = json.loads(path.read_text())
    doc["materials"].append({"alphaMode": "BLEND"})
    doc["meshes"].append({"primitives": [{"attributes": {"POSITION": 0}, "material": 1}]})
    doc["nodes"].append({"mesh": 1})
    doc["scenes"].append({"nodes": [1]})
    for scene, expected in [(0, False), (1, True)]:
        doc["scene"] = scene
        path.write_text(json.dumps(doc))
        assert (BLEND_WARNING in load_model(path).warnings) is expected


def embedded_fixture(path, mode, transparency=None, alpha=.75):
    import base64
    import struct

    from PIL import Image

    source = fixture(path.with_suffix(".gltf"), None, alpha="MASK",
                     factor=[1, 1, 1, alpha], paint=Image.new(mode, (2, 2), 255))
    doc = json.loads(source.read_text())
    data = base64.b64decode(doc["buffers"][0].pop("uri").split(",", 1)[1])
    if transparency is not None:
        from io import BytesIO

        pic = Image.new("RGB", (2, 2), (255, 0, 0))
        encoded = BytesIO()
        pic.save(encoded, format="PNG", transparency=transparency)
        png = encoded.getvalue()
    else:
        png = base64.b64decode(doc["images"][0]["uri"].split(",", 1)[1])
    doc["images"][0] = dict(mimeType="image/png", bufferView=len(doc["bufferViews"]))
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(png)))
    data += png
    doc["buffers"][0]["byteLength"] = len(data)
    data += b"\0" * (-len(data) % 4)
    head = json.dumps(doc).encode()
    head += b" " * (-len(head) % 4)
    path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28+len(head)+len(data),
                                 len(head), 0x4E4F534A) + head +
                     struct.pack("<I4s", len(data), b"BIN\0") + data)
    return path, png


@pytest.mark.parametrize(("mode", "trns", "factor", "expected"), [
    ("RGB", None, .75, False),
    ("RGB", None, .5, False),
    ("L", None, .75, False),
    ("RGB", (255, 0, 0), .75, True),
    ("RGBA", None, .75, True),
    ("RGB", None, .49, True),
])
def test_embedded_png_only_affects_advisory(tmp_path, mode, trns, factor, expected):
    path, _ = embedded_fixture(tmp_path / "texture.glb", mode, trns, factor)
    before = path.read_bytes()
    model = load_model(path)
    assert (MASK_WARNING in model.warnings) is expected
    assert len(model.mesh.faces) == 1
    assert path.read_bytes() == before


def test_png_metadata_requires_complete_chunk_framing(tmp_path):
    import struct

    from colorsplit.gltf_alpha import _opaque_png

    _, png = embedded_fixture(tmp_path / "texture.glb", "RGB")
    assert _opaque_png(memoryview(png))
    assert not _opaque_png(memoryview(png[:-1]))
    assert not _opaque_png(memoryview(png+b"x"))
    assert not _opaque_png(memoryview(png[:33]+struct.pack(">I", 2**31)+png[37:]))
    chunk = struct.pack(">I4sI", 0, b"tEXt", 0)
    assert not _opaque_png(memoryview(png[:33]+chunk*256+png[33:]))
