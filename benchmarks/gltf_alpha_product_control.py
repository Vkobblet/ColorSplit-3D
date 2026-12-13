"""Generate and independently probe layered alpha in one original GLB solid."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from format_parity_control import generate
from gltf_alpha_control import unpack


CASES = (
    ("mask_vec4", "MASK", 4, .75, .75, (192, 255)),
    ("opaque_vec4", "OPAQUE", 4, .75, .75, (192, 255)),
    ("mask_vec3", "MASK", 3, .75, 1., (192, 255)),
    ("mask_no_factor_loss", "MASK", 4, 1., .75, (192, 255)),
    ("mask_full_texture_alpha", "MASK", 4, .75, .75, (255, 255)),
)


def pack(gltf, data):
    text = json.dumps(gltf, separators=(",", ":"), allow_nan=False).encode("utf-8")
    text += b" " * (-len(text) % 4)
    data = bytes(data) + b"\0" * (-len(data) % 4)
    return (struct.pack("<4sIIII", b"glTF", 2, 28+len(text)+len(data), len(text), 0x4E4F534A)
            + text + struct.pack("<II", len(data), 0x004E4942) + data)


def floats(doc, data, index, dimension):
    """Only dense, packed float attributes of our original controls."""
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    if acc["componentType"] != 5126 or acc["type"] != f"VEC{dimension}" or "byteStride" in view:
        raise ValueError("unexpected control accessor")
    return np.frombuffer(data, dtype="<f4", count=acc["count"]*dimension,
                         offset=view.get("byteOffset", 0)+acc.get("byteOffset", 0)).reshape(-1, dimension)


def red_primitive(doc):
    mesh, = [m for m in doc["meshes"] if m.get("name") == "red"]
    primitive, = mesh["primitives"]
    return primitive


def make_variant(base, mode, channels, factor_alpha, vertex_alpha, tex_alpha):
    doc, chunk = unpack(base)
    data = bytearray(chunk[8:])
    p = red_primitive(doc)
    positions = floats(doc, bytes(data), p["attributes"]["POSITION"], 3)
    count = len(positions)

    def view(payload):
        data.extend(b"\0" * (-len(data) % 4))
        index, offset = len(doc["bufferViews"]), len(data)
        data.extend(payload)
        doc["bufferViews"].append(dict(buffer=0, byteOffset=offset, byteLength=len(payload)))
        return index

    def attribute(values, n):
        i = len(doc["accessors"])
        doc["accessors"].append(dict(componentType=5126, count=count, type=f"VEC{n}",
                                     bufferView=view(np.asarray(values, dtype="<f4").tobytes())))
        return i

    uv = np.column_stack((.5 + .25 * positions[:, 0] / .012, np.full(count, .5)))
    color = np.ones((count, channels))
    if channels == 4:
        color[:, 3] = vertex_alpha
    p["attributes"].update(TEXCOORD_0=attribute(uv, 2), COLOR_0=attribute(color, channels))

    texture = Image.new("RGBA", (2, 1))
    texture.putdata([(255, 0, 0, x) for x in tex_alpha])
    encoded = BytesIO()
    texture.save(encoded, format="PNG")
    doc["images"] = [dict(bufferView=view(encoded.getvalue()), mimeType="image/png")]
    doc["textures"] = [dict(sampler=0, source=0)]
    doc["samplers"] = [dict(magFilter=9728, minFilter=9728, wrapS=33071, wrapT=33071)]
    material = doc["materials"][p["material"]]
    material["alphaMode"] = mode
    if mode == "MASK":
        material["alphaCutoff"] = .50
    material["pbrMetallicRoughness"].update(baseColorFactor=[1., 1., 1., factor_alpha],
                                          baseColorTexture=dict(index=0))
    doc["buffers"][0]["byteLength"] = len(data)
    return pack(doc, data)


def probe(glb):
    """Read alpha back from encoded bytes and sample two rendered-face centroids."""
    doc, bin_chunk = unpack(glb)
    data = bin_chunk[8:]
    p = red_primitive(doc)
    attrs = p["attributes"]
    uv = floats(doc, data, attrs["TEXCOORD_0"], 2)
    channels = int(doc["accessors"][attrs["COLOR_0"]]["type"][-1])
    colors = floats(doc, data, attrs["COLOR_0"], channels)
    a = doc["accessors"][p["indices"]]
    view = doc["bufferViews"][a["bufferView"]]
    if a["componentType"] != 5125:
        raise ValueError("unexpected packed uint32 indices")
    ids = np.frombuffer(data, dtype="<u4", count=a["count"],
                        offset=view["byteOffset"]+a.get("byteOffset", 0)).reshape(-1, 3)
    centers = uv[ids].mean(axis=1)
    mat = doc["materials"][p["material"]]
    pbr = mat["pbrMetallicRoughness"]
    tex = doc["textures"][pbr["baseColorTexture"]["index"]]
    sampler = doc["samplers"][tex["sampler"]]
    assert sampler["magFilter"] == sampler["minFilter"] == 9728
    image = doc["images"][tex["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    im = Image.open(BytesIO(data[view["byteOffset"]:view["byteOffset"]+view["byteLength"]]))
    assert im.mode == "RGBA" and im.size == (2, 1)
    out = []
    for aim in (.25, .75):
        k = int(np.argmin(np.linalg.norm(centers-[aim, .5], axis=1)))
        center = centers[k]
        assert np.allclose(center, [aim, .5], atol=1e-6)
        rgba = im.getpixel((int(2*center[0]), 0))
        v = float(colors[ids[k], 3].mean()) if channels == 4 else 1.
        assert rgba[:3] == (255, 0, 0) and np.all(colors[ids[k], :3] == 1.)
        alpha = (rgba[3]/255) * v * pbr["baseColorFactor"][3]
        keep = mat["alphaMode"] == "OPAQUE" or alpha >= mat.get("alphaCutoff", .5)
        out.append(dict(triangle=k, uv=center.tolist(), texture_alpha=rgba[3], vertex_alpha=v,
                        factor_alpha=pbr["baseColorFactor"][3], effective_alpha=alpha, kept=keep))
    return out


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
        glb = make_variant(base, *settings)
        (args.directory / (name+".glb")).write_bytes(glb)
        records[name] = probe(glb)
    print(json.dumps(records, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
