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
