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
