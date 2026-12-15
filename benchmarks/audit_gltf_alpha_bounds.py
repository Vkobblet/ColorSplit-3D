"""Conservative core alpha bounds on reachable primitives of embedded GLB 2.0."""
import argparse
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image

from gltf_alpha_control import unpack


def reachable_meshes(doc):
    scenes = doc.get("scenes", [])
    nodes = doc.get("nodes", [])
    roots = scenes[doc.get("scene", 0)].get("nodes", []) if scenes else range(len(nodes))
    stack, visited, meshes = list(roots), set(), set()
    while stack:
        index = stack.pop()
        if index in visited:
            continue
        visited.add(index)
        node = nodes[index]
        if "mesh" in node:
            meshes.add(node["mesh"])
        stack.extend(node.get("children", []))
    return sorted(meshes)


def buffer_view(doc, data, index):
    view = doc["bufferViews"][index]
    if view["buffer"] != 0 or doc["buffers"][0].get("uri") or view.get("extensions"):
        raise ValueError("non-core embedded buffer view")
    start = view.get("byteOffset", 0)
    stop = start + view["byteLength"]
    if not 0 <= start <= stop <= min(len(data), doc["buffers"][0]["byteLength"]):
        raise ValueError("buffer view out of bounds")
    return memoryview(data)[start:stop], view.get("byteStride")


def vertex_min(doc, data, primitive):
    index = primitive["attributes"].get("COLOR_0")
    if index is None:
        return Fraction(1)
    if primitive.get("extensions"):
        raise ValueError("extended primitive")
    acc = doc["accessors"][index]
    if acc["type"] == "VEC3":
        return Fraction(1)
    if acc["type"] != "VEC4" or "sparse" in acc or "bufferView" not in acc:
        raise ValueError("unsupported vertex alpha accessor")
    dtype, maximum = {5126: ("<f4", 1), 5121: ("u1", 255), 5123: ("<u2", 65535)}[acc["componentType"]]
    if maximum != 1 and not acc.get("normalized"):
        raise ValueError("unnormalized vertex alpha")
    width = np.dtype(dtype).itemsize
    view, stride = buffer_view(doc, data, acc["bufferView"])
    count, start = acc["count"], acc.get("byteOffset", 0)
    stride = 4 * width if stride is None else stride
    if not (0 < count <= 2_000_000 and stride >= 4 * width and
            0 <= start and start + (count - 1) * stride + 4 * width <= len(view)):
        raise ValueError("unsupported vertex alpha span")
    a = np.ndarray((count,), dtype=dtype, buffer=view, offset=start + 3 * width, strides=(stride,))
    low, high = float(a.min()), float(a.max())
    if not 0 <= low <= high <= maximum:
        raise ValueError("invalid vertex alpha")
    return Fraction(low) / maximum


def texture_min(doc, data, pbr, cache):
    entry = pbr.get("baseColorTexture")
    if entry is None:
        return Fraction(1)
    texture = doc["textures"][entry["index"]]
    if texture.get("extensions"):
        raise ValueError("extended texture source")
    index = texture["source"]
    if index not in cache:
        image = doc["images"][index]
        if "uri" in image or image.get("mimeType") not in {"image/png", "image/jpeg"}:
            raise ValueError("unsupported image source")
        view, stride = buffer_view(doc, data, image["bufferView"])
        if stride is not None or len(view) > 24_000_000:
            raise ValueError("unsupported image span")
        with Image.open(BytesIO(view)) as decoded:
            if decoded.format != {"image/png": "PNG", "image/jpeg": "JPEG"}[image["mimeType"]]:
                raise ValueError("image MIME does not match payload")
            if decoded.width * decoded.height > 4096**2:
                raise ValueError("image pixel cap")
            # Pillow's 8-bit RGBA conversion is not a proof for 16-bit PNG alpha.
            if decoded.format == "PNG" and (len(view) < 25 or view[24] > 8):
                raise ValueError("unsupported PNG bit depth")
            low = decoded.convert("RGBA").getchannel("A").getextrema()[0]
        cache[index] = Fraction(low, 255)
    return cache[index]


def audit(raw):
    doc, chunk = unpack(raw)
    if chunk and (len(chunk) < 8 or struct.unpack_from("<II", chunk) != (len(chunk) - 8, 0x004E4942)):
        raise ValueError("unsupported GLB chunks")
    data = chunk[8:]
    materials, cache, rows = doc.get("materials", []), {}, []
    for mesh in reachable_meshes(doc):
        for index, primitive in enumerate(doc["meshes"][mesh]["primitives"]):
            material = materials[primitive["material"]] if "material" in primitive else {}
            mode = material.get("alphaMode", "OPAQUE")
            row = dict(mesh=mesh, primitive=index, material=primitive.get("material"),
                       name=material.get("name"), mode=mode)
            if mode == "OPAQUE":
                row["status"] = "opaque_by_mode"
            elif mode == "BLEND":
                row["status"] = "blend_not_qualified"
            elif mode != "MASK":
                row["status"] = "unknown_mode"
            else:
                try:
                    cutoff = Fraction(material.get("alphaCutoff", .5))
                    pbr = material.get("pbrMetallicRoughness", {})
                    factor = Fraction(pbr.get("baseColorFactor", [1, 1, 1, 1])[3])
                    if not (0 <= factor <= 1 and cutoff >= 0):
                        raise ValueError("invalid cutoff or factor")
                    if "KHR_materials_pbrSpecularGlossiness" in material.get("extensions", {}):
                        raise ValueError("alternate material model")
                    vertex = vertex_min(doc, data, primitive)
                    texture = texture_min(doc, data, pbr, cache)
                except (KeyError, IndexError, TypeError, ValueError, OSError, Image.DecompressionBombError) as err:
                    row.update(status="mask_unmeasured", reason=str(err))
                else:
                    lower = factor * vertex * texture
                    row.update(status="mask_proven_opaque" if lower >= cutoff else "mask_not_proven_opaque",
                               factor=float(factor), vertex_min=float(vertex), texture_min=float(texture),
                               lower=float(lower), cutoff=float(cutoff))
            rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    args = parser.parse_args()
    output = []
    for path in args.inputs:
        if path.stat().st_size > 96_000_000:
            raise ValueError(f"{path.name}: GLB byte cap")
        data = path.read_bytes()
        output.append(dict(file=path.name, sha256=sha256(data).hexdigest(), primitives=audit(data)))
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
