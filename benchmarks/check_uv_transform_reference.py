"""Independently check base-color samples against an embedded GLB's raw bytes.

This is a read-only oracle for bounded flat scenes with indexed triangles,
float UVs, embedded images and repeat sampling, not a second glTF importer.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

from colorsplit.io import load_model
from colorsplit.texture_samples import gather

EXT = "KHR_texture_transform"


def glb(path):
    if path.stat().st_size > 32 * 1024**2:
        raise ValueError("oracle GLB limit exceeded")
    data = path.read_bytes()
    signature, ver, length, n_json, json_tag = struct.unpack_from("<4sIIII", data, 0)
    if (signature, ver, length, json_tag) != (b"glTF", 2, len(data), 0x4E4F534A):
        raise ValueError("expected a binary glTF v2 file")
    doc = json.loads(data[20:20+n_json])
    n_bin, bin_tag = struct.unpack_from("<I4s", data, 20+n_json)
    binary = data[28+n_json:]
    if n_bin != len(binary) or bin_tag != b"BIN\0" or len(doc["buffers"]) != 1 or doc["buffers"][0].get("uri"):
        raise ValueError("expected exactly one embedded buffer")
    return doc, binary, hashlib.sha256(data).hexdigest()


def accessor(doc, binary, i, kind):
    spec = doc["accessors"][i]
    view = doc["bufferViews"][spec["bufferView"]]
    dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[spec["componentType"]]
    dims = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[kind]
    if (spec["type"] != kind or "sparse" in spec or spec.get("normalized") or view["buffer"] != 0
            or (kind != "SCALAR") != (dtype == "<f4")):
        raise ValueError("unsupported reference accessor")
    count = spec["count"]
    off = spec.get("byteOffset", 0)
    items = np.dtype(dtype).itemsize
    row_stride = view.get("byteStride", items*dims)
    start = view.get("byteOffset", 0)
    if not (0 < count <= 400_000 and 0 <= off and row_stride >= items*dims
            and off + (count-1)*row_stride + items*dims <= view["byteLength"]
            and 0 <= start <= start + view["byteLength"] <= len(binary)):
        raise ValueError("invalid reference accessor dimensions")
    return np.ndarray((count, dims), np.dtype(dtype), binary, offset=start+off,
                      strides=(row_stride, items)).copy()


def view_image(doc, binary, index):
    image = doc["images"][index]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    if view["buffer"] != 0 or not 0 <= start < start + view["byteLength"] <= len(binary):
        raise ValueError("invalid reference image buffer")
    with Image.open(io.BytesIO(binary[start:start+view["byteLength"]])) as image:
        if image.width * image.height > 8_000_000:
            raise ValueError("reference image limit exceeded")
        return np.array(image.convert("RGB"))


def triangles_world(doc, binary, node, primitive, faces):
    xyz = accessor(doc, binary, primitive["attributes"]["POSITION"], "VEC3").astype(float)
    if "matrix" in node:
        matrix = np.asarray(node["matrix"], float).reshape(4,4).T
        xyz = xyz @ matrix[:3, :3].T + matrix[:3, 3]
    else:
        xyz = xyz * node.get("scale", [1,1,1])
        xyz = Rotation.from_quat(node.get("rotation", [0,0,0,1])).apply(xyz)
        xyz += node.get("translation", [0,0,0])
    xyz = 1000 * xyz[:, [0,2,1]]
    xyz[:, 1] *= -1
    return xyz[faces]


def reference_pixels(uv, weights, transform, image, factor):
    # Work directly in glTF coordinates with complex rotation, independent of
    # Trimesh's V flip and the production code's row-vector matrix multiply.
    local = np.einsum("ni,nij->nj", weights, uv) * transform.get("scale", [1, 1])
    phase = np.exp(1j * transform.get("rotation", 0))
    offset = complex(*transform.get("offset", [0,0]))
    result = (local[:,0] + 1j * local[:,1]) * phase + offset
    mapped = np.column_stack((result.real,result.imag))
    dims = np.array([image.shape[1], image.shape[0]])
    tex = np.floor((mapped % 1) * dims).astype(int)
    s = image[tex[:,1],tex[:,0]] / 255.
    lin = np.where(s <= .04045, s/12.92, ((s+.055)/1.055)**2.4)
    exact = np.clip(lin * factor, 0., 1.)
    rgb = np.rint(255*np.where(exact <= .0031308, exact*12.92, 1.055*exact**(1/2.4)-.055)).astype(int)
    # A comparison exactly on the grid can differ by one texel after the
    # loader's float32 V conversion. Do not silently include those ties.
    raw_pixels = mapped * dims
    boundary = np.any(np.abs(raw_pixels - np.rint(raw_pixels)) < .001, axis=1)
    return rgb, boundary


def difference(expected, actual, boundary):
    delta = np.max(np.abs(expected - actual.astype(int)), axis=1)
    inside = delta[~boundary]
    return {"samples": len(delta), "near_texel_edge": int(boundary.sum()),
            "exact_interior": int((inside == 0).sum()),
            "within_one_interior": int((inside <= 1).sum()),
            "within_two_interior": int((inside <= 2).sum()),
            "max_interior_byte_delta": int(inside.max(initial=0)),
            "above_two_at_edge": int((delta[boundary] > 2).sum())}


def inspect(path):
    doc, binary, sha = glb(path)
    model = load_model(path, capture_uv=True)
    records, used = [], set()
    for no in doc["scenes"][doc.get("scene",0)]["nodes"]:
        node = doc["nodes"][no]
        if node.get("children") or node.get("skin") is not None:
            raise ValueError("nested or skinned reference scenes are not supported")
        if "mesh" not in node:
            continue
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            material = doc["materials"][primitive["material"]]
            pbr = material.get("pbrMetallicRoughness", {})
            ref = pbr.get("baseColorTexture", {})
            tx = ref.get("extensions",{}).get(EXT)
            if tx is None or material.get("alphaMode","OPAQUE") != "OPAQUE":
                continue
            if (primitive.get("mode",4) != 4 or primitive.get("targets")
                    or "COLOR_0" in primitive["attributes"]):
                raise ValueError("unsupported source primitive for reference")
            texture = doc["textures"][ref["index"]]
            s = doc.get("samplers",[])[texture["sampler"]] if "sampler" in texture else {}
            if s.get("wrapS",10497) != 10497 or s.get("wrapT",10497) != 10497:
                raise ValueError("reference only supports repeat mode")
            image = view_image(doc,binary,texture["source"])
            faces = accessor(doc,binary,primitive["indices"],"SCALAR").reshape(-1,3)
            uv_idx = tx.get("texCoord",ref.get("texCoord",0))
            uv = accessor(doc,binary,primitive["attributes"][f"TEXCOORD_{uv_idx}"],"VEC2")[faces]
            world = triangles_world(doc,binary,node,primitive,faces)
            matches = [span for span in model.texture_spans if span.end-span.start == len(faces)
                       and np.allclose(world, model.mesh.triangles[span.start:span.end], atol=2e-6,
                                       rtol=0)]
            if len(matches) != 1 or matches[0].start in used:
                raise ValueError("cannot register one reference primitive to a unique model face range")
            span = matches[0]
            used.add(span.start)
            if span.wrap != (10497,10497):
                raise ValueError("mapped reference span lacks repeat mode")
            ids = np.arange(span.start,span.end)
            factor = np.array(pbr.get("baseColorFactor",[1,1,1,1])[:3])
            inputs = {"centroid": (np.tile([1/3]*3,(len(ids),1)), model.face_rgb[ids]),
                      "off_center": (np.tile([.19,.33,.48],(len(ids),1)), None)}
            stats = {}
            for name,(weights,actual) in inputs.items():
                expected, edge = reference_pixels(uv,weights,tx,image,factor)
                if actual is None:
                    actual = gather(model,ids,weights,{})
                stats[name] = difference(expected,actual,edge)
                rounded, _ = reference_pixels(uv,weights,tx,image,np.rint(255*factor)/255)
                stats[name]["with_8bit_factor_model"] = difference(rounded,actual,edge)
            records.append(dict(name=node.get("name"),range=[span.start,span.end],**stats))
    return {"source_sha256":sha, "transformed_opaque_primitives":records,
            "status":"measured" if records else "no_transformed_opaque_base_textures",
            "scope":"nearest base-color samples only; no rendering, export, slicing or print"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb",type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.glb),indent=2))


if __name__ == "__main__":
    main()
