"""Conservative glTF alpha warnings; never rewrite or reject geometry."""
import math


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


def _mask_proven(material, primitive, accessors):
    cutoff = material.get("alphaCutoff", .5)
    if type(cutoff) not in (int, float) or not 0 <= cutoff <= 1 or not math.isfinite(cutoff):
        return False
    if cutoff == 0:
        return True
    # Deliberately do not infer coverage from Trimesh RGB, a single texel,
    # or the alpha stored on a detached material after visual conversion.
    pbr = material.get("pbrMetallicRoughness", {})
    if ("baseColorTexture" in pbr or material.get("extensions", {}).keys()
            - {"KHR_materials_unlit"}):
        return False
    attrs = primitive.get("attributes", {})
    if "COLOR_0" in attrs and _entry(accessors, attrs["COLOR_0"]).get("type") != "VEC3":
        return False
    factor = pbr.get("baseColorFactor", [1, 1, 1, 1])
    return (isinstance(factor, list) and len(factor) == 4 and type(factor[3]) in (int, float)
            and 0 <= factor[3] <= 1 and factor[3] >= cutoff)


def alpha_warnings(document):
    """Report unqualified alpha on triangle primitives in the imported scene."""
    scenes = document.get("scenes", [])
    nodes = document.get("nodes", [])
    meshes = document.get("meshes", [])
    materials = document.get("materials", [])
    accessors = document.get("accessors", [])
    stack = list(_entry(scenes, document.get("scene", 0)).get("nodes", []))
    visited_nodes, visited_meshes = set(), set()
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
            if mode == "MASK" and not mask and not _mask_proven(material, primitive, accessors):
                mask = True
            if mode == "BLEND":
                blend = True
        if mask and blend:
            break
    return [warning for active, warning in ((mask, MASK_WARNING), (blend, BLEND_WARNING)) if active]
