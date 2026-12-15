"""Original 2-texel GLB control for over-conservative whole-texture alpha bounds."""
import argparse
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from audit_gltf_alpha_bounds import audit
from format_parity_control import generate
from gltf_alpha_control import unpack
from gltf_alpha_product_control import floats, make_variant, pack, red_primitive


CASES = (
    ("nearest_island", 9728, .625, .875),
    ("linear_island", 9729, .625, .875),
    ("linear_inner", 9729, .8125, .9375),
    ("nearest_transparent", 9728, .125, .375),
)


def variant(base, sampler, low, high):
    doc, chunk = unpack(make_variant(base, "MASK", 3, 1., 1., (0, 255)))
    data = bytearray(chunk[8:])
    p = red_primitive(doc)
    a = doc["accessors"][p["attributes"]["TEXCOORD_0"]]
    v = doc["bufferViews"][a["bufferView"]]
    uv = np.ndarray((a["count"], 2), dtype="<f4", buffer=data,
                    offset=v["byteOffset"]+a.get("byteOffset", 0))
    uv[:, 0] = low + (high-low) * np.clip((uv[:, 0]-.25)*2, 0, 1)
    doc["samplers"][0].update(minFilter=sampler, magFilter=sampler)
    doc["materials"][p["material"]]["alphaCutoff"] = .8
    return pack(doc, data)


def reference(raw):
    """Analytic oracle restricted to this two-texel, clamp, non-mip fixture."""
    doc, chunk = unpack(raw)
    data = chunk[8:]
    p = red_primitive(doc)
    uv = floats(doc, data, p["attributes"]["TEXCOORD_0"], 2)
    a = doc["accessors"][p["indices"]]
    v = doc["bufferViews"][a["bufferView"]]
    assert a["componentType"] == 5125
    faces = np.frombuffer(data, dtype="<u4", count=a["count"],
                          offset=v["byteOffset"]+a.get("byteOffset", 0)).reshape(-1, 3)
    assert np.all(uv[faces, 1] == .5)
    assert doc["accessors"][p["attributes"]["COLOR_0"]]["type"] == "VEC3"
    m = doc["materials"][p["material"]]
    assert m["pbrMetallicRoughness"]["baseColorFactor"] == [1, 1, 1, 1]
    texture = doc["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
    sampler = doc["samplers"][texture["sampler"]]
    assert sampler["wrapS"] == sampler["wrapT"] == 33071
    assert sampler["minFilter"] == sampler["magFilter"] in (9728, 9729)
    view = doc["bufferViews"][doc["images"][texture["source"]]["bufferView"]]
    with Image.open(BytesIO(data[view["byteOffset"]:view["byteOffset"]+view["byteLength"]])) as image:
        assert image.mode == "RGBA" and image.size == (2, 1)
        assert [image.getpixel((x, 0)) for x in range(2)] == [(255, 0, 0, 0), (255, 0, 0, 255)]

    u = uv[faces, 0].astype(np.float64)
    alpha = ((u.mean(axis=1) >= .5).astype(float) if sampler["magFilter"] == 9728 else
             np.clip(2*u.mean(axis=1)-.5, 0, 1))
    # With clamping, each fixture's 1D alpha function is monotonic.
    # Barycentric UV interpolation stays in the used vertex interval.
    low, high = float(u.min()), float(u.max())
    lower, upper = ((float(low >= .5), float(high >= .5)) if sampler["magFilter"] == 9728 else
                    (float(np.clip(2*low-.5, 0, 1)), float(np.clip(2*high-.5, 0, 1))))
    cutoff = m["alphaCutoff"]
    return dict(u_interval=[low, high], alpha_interval=[lower, upper], cutoff=cutoff,
                all_covered=lower >= cutoff, kept_centroids=int(np.count_nonzero(alpha >= cutoff)),
                total_centroids=len(alpha),
                whole_texture_status=next(r["status"] for r in audit(raw) if r["mode"] == "MASK"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    records = {}
    with TemporaryDirectory() as tmp:
        generate(Path(tmp))
        base = (Path(tmp) / "same.glb").read_bytes()
    for name, *settings in CASES:
        raw = variant(base, *settings)
        (args.directory / (name + ".glb")).write_bytes(raw)
        records[name] = reference(raw)
    print(json.dumps(records, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
