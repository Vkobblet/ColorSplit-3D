"""Conservative glTF alpha warnings; never rewrite or reject geometry."""
import math
import struct


MASK_WARNING = (
    "glTF MASK opacity could not be verified. RGB is sampled without alpha clipping; "
    "the color score does not verify which surfaces should be visible."
)
BLEND_WARNING = (
    "glTF BLEND transparency is not reproduced. RGB is sampled without blending; "
    "the color score does not verify the blended appearance."
)


def _entry(items, index):
    return items[index] if type(index) is int and 0 <= index < len(items) else {}


def _opaque_png(payload):
    """Prove unit alpha for non-animated 8-bit RGB/gray PNG by chunk framing."""
    if len(payload) < 33 or payload[:8] != b"\x89PNG\r\n\x1a\n":
        return False
    size, kind, width, height, depth, color, compression, filtering, interlace = (
        struct.unpack_from(">I4sIIBBBBB", payload, 8)
    )
    if (size != 13 or kind != b"IHDR" or not 0 < width*height <= 4096**2
            or depth != 8 or color not in (0, 2) or compression or filtering or interlace not in (0, 1)):
        return False
    pos = 33
    pixels = False
    # The normal decoder validates image contents. This advisory does not
    # decompress, copy or traverse IDAT payloads, and has bounded chunk work.
    for _ in range(256):
        if pos + 12 > len(payload):
            return False
        length, kind = struct.unpack_from(">I4s", payload, pos)
        pos += 12 + length
        if pos > len(payload) or kind in {b"IHDR", b"tRNS", b"acTL", b"fcTL", b"fdAT"}:
            return False
        if kind == b"IEND":
            return pixels and length == 0 and pos == len(payload)
        if kind == b"IDAT" and length > 0:
            pixels = True
        if kind[0] & 32 == 0 and kind not in {b"IDAT", b"PLTE"}:
            return False
    return False


def _embedded_opaque_png(document, glb, image):
    if (glb is None or len(glb) < 28 or image.get("mimeType") != "image/png"
            or "uri" in image or image.get("extensions")):
        return False
    buffers = document.get("buffers", [])
    view = _entry(document.get("bufferViews", []), image.get("bufferView"))
    if (len(buffers) != 1 or "uri" in buffers[0] or view.get("buffer") != 0
            or view.get("extensions") or "byteStride" in view):
        return False
    declared = buffers[0].get("byteLength")
    start, size = view.get("byteOffset", 0), view.get("byteLength")
    if (any(type(x) is not int for x in (declared, start, size))
            or not 0 <= start < start+size <= declared):
        return False
    bin_offset = 20 + struct.unpack_from("<I", glb, 12)[0]
    if bin_offset + 8 > len(glb):
        return False
    size_bin, kind = struct.unpack_from("<I4s", glb, bin_offset)
    if kind != b"BIN\0" or bin_offset+8+size_bin != len(glb) or not 0 <= size_bin-declared <= 3:
        return False
    start += bin_offset + 8
    return _opaque_png(memoryview(glb)[start:start+size])


def _mask_proven(material, primitive, accessors, texture_opaque):
    cutoff = material.get("alphaCutoff", .5)
    if type(cutoff) not in (int, float) or not 0 <= cutoff <= 1 or not math.isfinite(cutoff):
        return False
    if cutoff == 0:
        return True
    # Deliberately do not infer coverage from Trimesh RGB, a single texel,
    # or the alpha stored on a detached material after visual conversion.
    pbr = material.get("pbrMetallicRoughness", {})
    if material.get("extensions", {}).keys() - {"KHR_materials_unlit"}:
        return False
    attrs = primitive.get("attributes", {})
    if "COLOR_0" in attrs and _entry(accessors, attrs["COLOR_0"]).get("type") != "VEC3":
        return False
    factor = pbr.get("baseColorFactor", [1, 1, 1, 1])
    if not (isinstance(factor, list) and len(factor) == 4 and type(factor[3]) in (int, float)
            and 0 <= factor[3] <= 1 and factor[3] >= cutoff):
        return False
    return "baseColorTexture" not in pbr or texture_opaque(pbr["baseColorTexture"])


def alpha_warnings(document, *, glb=None):
    """Report unqualified alpha on triangle primitives in the imported scene."""
    scenes = document.get("scenes", [])
    nodes = document.get("nodes", [])
    meshes = document.get("meshes", [])
    materials = document.get("materials", [])
    accessors = document.get("accessors", [])
    stack = list(_entry(scenes, document.get("scene", 0)).get("nodes", []))
    visited_nodes, visited_meshes = set(), set()
    cache = {}

    def texture_opaque(ref):
        tex = _entry(document.get("textures", []), ref.get("index"))
        if tex.get("extensions") or ref.get("extensions", {}).keys() - {"KHR_texture_transform"}:
            return False
        source = tex.get("source")
        if type(source) is not int:
            return False
        if source not in cache:
            if len(cache) >= 128:
                return False
            image = _entry(document.get("images", []), source)
            cache[source] = _embedded_opaque_png(document, glb, image)
        return cache[source]

    mask = blend = False
    while stack:
        index = stack.pop()
        if type(index) is not int or index in visited_nodes:
            continue
        visited_nodes.add(index)
        node = _entry(nodes, index)
        stack.extend(node.get("children", []))
        mesh = node.get("mesh")
        if type(mesh) is not int or mesh in visited_meshes:
            continue
        visited_meshes.add(mesh)
        for primitive in _entry(meshes, mesh).get("primitives", []):
            if primitive.get("mode", 4) not in (4, 5):
                continue
            material = _entry(materials, primitive.get("material"))
            mode = material.get("alphaMode", "OPAQUE")
            if mode == "MASK" and not mask:
                mask = not _mask_proven(material, primitive, accessors, texture_opaque)
            if mode == "BLEND":
                blend = True
        if mask and blend:
            break
    return [warning for active, warning in ((mask, MASK_WARNING), (blend, BLEND_WARNING)) if active]
