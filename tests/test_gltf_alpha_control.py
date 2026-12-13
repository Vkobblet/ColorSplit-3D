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
