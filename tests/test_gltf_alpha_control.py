from pathlib import Path
import sys

BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"
sys.path.insert(0, str(BENCHMARKS))
try:
    from format_parity_control import generate
    from gltf_alpha_control import CASES, unpack, variant
finally:
    sys.path.remove(str(BENCHMARKS))


def test_alpha_controls_change_no_geometry_or_rgb(tmp_path):
    generate(tmp_path)
    base = (tmp_path / "same.glb").read_bytes()
    document, binary = unpack(base)
    assert len(CASES) == len({row[0] for row in CASES}) == 8
    for _, mode, alpha, cutoff, _ in CASES:
        out, buf = unpack(variant(base, mode, alpha, cutoff))
        assert buf == binary
        for key in document:
            if key != "materials":
                assert out[key] == document[key]
        red, = [m for m in out["materials"]
                if m["pbrMetallicRoughness"]["baseColorFactor"][:3] == [1, 0, 0]]
        assert red.get("alphaMode") == mode
        assert red.get("alphaCutoff") == cutoff
        assert red["pbrMetallicRoughness"]["baseColorFactor"][3] == alpha
        blue, = [m for m in out["materials"] if m is not red]
        assert blue in document["materials"]


def test_alpha_product_has_three_independent_multipliers(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    import pytest
    from gltf_alpha_product_control import CASES as PRODUCT_CASES, make_variant, probe

    generate(tmp_path)
    base = (tmp_path / "same.glb").read_bytes()
    base_doc, base_bin = unpack(base)
    ref_len = base_doc["buffers"][0]["byteLength"]
    outcomes = {}
    for name, *settings in PRODUCT_CASES:
        glb = make_variant(base, *settings)
        doc, buf = unpack(glb)
        assert buf[8:8+ref_len] == base_bin[8:8+ref_len]
        assert doc["accessors"][:len(base_doc["accessors"])] == base_doc["accessors"]
        outcomes[name] = probe(glb)
    assert [r["effective_alpha"] for r in outcomes["mask_vec4"]] == pytest.approx(
        [192/255*.75*.75, .75*.75])
    assert [r["kept"] for r in outcomes.pop("mask_vec4")] == [False, True]
    assert all(r["kept"] for rows in outcomes.values() for r in rows)
    assert [r["vertex_alpha"] for r in outcomes["mask_vec3"]] == [1, 1]


def test_alpha_bounds_distinguish_opaque_mask_and_blend(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_gltf_alpha_bounds import audit
    from gltf_alpha_product_control import CASES as PRODUCT_CASES, make_variant

    generate(tmp_path)
    base = (tmp_path / "same.glb").read_bytes()
    expected = {"opaque": "mask_proven_opaque", "discarded": "mask_not_proven_opaque"}
    for _, mode, alpha, cutoff, expectation in CASES:
        status = ("opaque_by_mode" if mode in (None, "OPAQUE") else
                  "blend_not_qualified" if mode == "BLEND" else expected[expectation])
        assert status in {row["status"] for row in audit(variant(base, mode, alpha, cutoff))}
    for name, *settings in PRODUCT_CASES:
        rows = audit(make_variant(base, *settings))
        assert len(rows) == 2
        status = ("mask_not_proven_opaque" if name == "mask_vec4" else
                  "opaque_by_mode" if name == "opaque_vec4" else "mask_proven_opaque")
        assert status in {row["status"] for row in rows}


def test_alpha_bounds_scope_and_unknown_image(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_gltf_alpha_bounds import audit
    from gltf_alpha_product_control import CASES as PRODUCT_CASES, make_variant, pack, red_primitive

    generate(tmp_path)
    doc, chunk = unpack(make_variant((tmp_path / "same.glb").read_bytes(), *PRODUCT_CASES[0][1:]))
    doc["images"][0]["uri"] = "unused-external.png"
    doc["images"][0].pop("bufferView")
    data = chunk[8:]
    assert "mask_unmeasured" in {r["status"] for r in audit(pack(doc, data))}
    red = next(i for i, m in enumerate(doc["meshes"]) if m["primitives"][0] is red_primitive(doc))
    other = next(i for i in range(len(doc["meshes"])) if i != red)
    doc["nodes"] = [{"children": [1]}, {"mesh": other}, {"mesh": red}]
    doc["scenes"] = [{"nodes": [2]}, {"nodes": [0]}]
    doc["scene"] = 1
    assert [r["status"] for r in audit(pack(doc, data))] == ["opaque_by_mode"]


def test_alpha_bounds_normalized_strided_vertices(monkeypatch):
    from fractions import Fraction
    from struct import pack

    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from audit_gltf_alpha_bounds import vertex_min

    values = pack("<8H", 65535, 65535, 65535, 32768, 0, 0, 0, 0)
    values += pack("<8H", 65535, 65535, 65535, 49152, 0, 0, 0, 0)
    doc = dict(buffers=[dict(byteLength=len(values))],
               bufferViews=[dict(buffer=0, byteLength=len(values), byteStride=16)],
               accessors=[dict(bufferView=0, count=2, type="VEC4", componentType=5123, normalized=True)])
    assert vertex_min(doc, values, dict(attributes={"COLOR_0": 0})) == Fraction(32768, 65535)


def test_used_uv_island_can_avoid_alpha_but_filtering_can_restore_it(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCHMARKS))
    from gltf_alpha_uv_island import CASES as UV_CASES, reference, variant as uv_variant

    generate(tmp_path)
    base = (tmp_path / "same.glb").read_bytes()
    base_doc, base_bin = unpack(base)
    ref_len = base_doc["buffers"][0]["byteLength"]
    counts = dict(nearest_island=24, linear_island=20, linear_inner=24, nearest_transparent=0)
    for name, *settings in UV_CASES:
        raw = uv_variant(base, *settings)
        doc, buf = unpack(raw)
        assert buf[8:8+ref_len] == base_bin[8:8+ref_len]
        assert doc["accessors"][:len(base_doc["accessors"])] == base_doc["accessors"]
        checks = reference(raw)
        assert checks["kept_centroids"] == counts[name]
        assert checks["all_covered"] == (counts[name] == 24)
        assert checks["whole_texture_status"] == "mask_not_proven_opaque"
