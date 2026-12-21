"""glTF base-color UV adapter. No rendering, image changes or on-disk rewriting."""
from dataclasses import dataclass
from fractions import Fraction
import math

import numpy as np

EXT = "KHR_texture_transform"
_SAMPLER_MODES = {10497, 33071, 33648}


@dataclass(frozen=True)
class BaseUVPlan:
    offset: tuple[float, float]
    scale: tuple[float, float]
    angle: float
    wrap: tuple[int, int]
    linear_rgb: tuple[float, float, float]


def _color_factor(pbr):
    value = pbr.get("baseColorFactor", [1., 1., 1., 1.])
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError(f"{EXT}: expected four base-color factors")
    if any(type(x) not in (int, float) or not 0 <= x <= 1 for x in value):
        raise ValueError(f"{EXT}: base-color factors must be finite numbers from 0 to 1")
    return tuple(map(float, value[:3]))


def _number(value):
    if type(value) not in (int, float) or not -1e9 <= value <= 1e9:
        raise ValueError(f"{EXT}: invalid or excessive UV transform value")
    return float(value)


def _pair(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{EXT}: expected a two-number UV vector")
    return tuple(map(_number, value))


def _entry(values, index, label):
    if type(index) is not int or not 0 <= index < len(values):
        raise ValueError(f"{EXT}: invalid {label} index")
    return values[index]


def _normalized_unsigned_uv(accessor):
    return (accessor.get("type") == "VEC2"
            and accessor.get("componentType") in (5121, 5123)
            and accessor.get("normalized") is True
            and "bufferView" in accessor and "sparse" not in accessor)


def adapt_base_uv(gl, selected_materials, force_plan=()):
    """Select the source UV accessor and tag the material for post-load math."""
    plans = {}
    pending = {}
    materials = gl.get("materials", [])
    occupied = {m.get("name") for m in materials if isinstance(m.get("name"), str)}
    access = gl.get("accessors", [])
    selected = {id(material) for material in selected_materials}
    for i, material in enumerate(materials):
        if id(material) not in selected:
            continue
        pbr = material.get("pbrMetallicRoughness", {})
        ref = pbr.get("baseColorTexture", {})
        extensions = ref.get("extensions", {})
        if not ref:
            continue
        tx = extensions.get(EXT, {})
        if (not isinstance(tx, dict) or set(tx) - {"offset", "scale", "rotation", "texCoord", "extensions", "extras"}
                or tx.get("extensions")):
            raise ValueError(f"{EXT}: unsupported base-color transform fields")
        offset = _pair(tx.get("offset", [0, 0]))
        scale = _pair(tx.get("scale", [1, 1]))
        angle = _number(tx.get("rotation", 0))
        coord = tx.get("texCoord", ref.get("texCoord", 0))
        if type(coord) is not int or not 0 <= coord <= 255:
            raise ValueError(f"glTF base color ({EXT}): invalid base-color UV set")
        texture = _entry(gl.get("textures", []), ref.get("index"), "base-color texture")
        sampler = (_entry(gl.get("samplers", []), texture["sampler"], "sampler")
                   if "sampler" in texture else {})
        wrap = tuple(sampler.get(key, 10497) for key in ("wrapS", "wrapT"))
        if any(type(x) is not int or x not in _SAMPLER_MODES for x in wrap):
            raise ValueError("glTF base color: unsupported texture wrap mode")
        # Trimesh quantizes PBR factors to bytes. Keep authored factors so
        # a small nonzero value cannot be mistaken for an exact zero.
        remap_uv = (EXT in extensions or wrap != (10497, 10497) or coord != 0
                    or id(material) in force_plan)
        if not remap_uv and "baseColorFactor" not in pbr:
            # Leave the legacy default repeat/UV0 path unchanged.
            continue
        name = f"__colorsplit_base_uv_{i}"
        while name in occupied:
            name += "_"
        occupied.add(name)
        material["name"] = name
        # Do not let a future Trimesh reader transform this a second time.
        if EXT in extensions:
            extensions.pop(EXT)
            if not extensions:
                ref.pop("extensions")
        ref.pop("texCoord", None)
        if remap_uv:
            pending[i] = coord
        plans[name] = BaseUVPlan(offset, scale, angle, wrap, _color_factor(pbr))

    for mesh in gl.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            index = primitive.get("material")
            if index not in pending or primitive.get("mode", 4) not in (4, 5):
                continue
            attrs = primitive.get("attributes", {})
            source = attrs.get(f"TEXCOORD_{pending[index]}")
            uv = _entry(access, source, "base-color UV accessor")
            xyz = _entry(access, attrs.get("POSITION"), "position accessor")
            dense_float = (uv.get("type") == "VEC2" and uv.get("componentType") == 5126
                           and not uv.get("normalized", False)
                           and "sparse" not in uv and "bufferView" in uv)
            if not (dense_float or _normalized_unsigned_uv(uv)) or uv.get("count") != xyz.get("count"):
                raise ValueError(f"{EXT}: expected dense FLOAT or normalized unsigned VEC2 base-color UVs")
            attrs["TEXCOORD_0"] = source
    return plans


def preserve_base_uv(gl, selected_materials):
    """Expose authored UVs as a custom attribute before Trimesh flips V."""
    selected = {id(material) for material in selected_materials
                if material.get("pbrMetallicRoughness", {}).get("baseColorTexture")}
    materials = gl.get("materials", [])
    primitives = [primitive for mesh in gl.get("meshes", [])
                  for primitive in mesh.get("primitives", [])]
    name = "_COLORSPLIT_BASE_UV"
    occupied = {key for primitive in primitives for key in primitive.get("attributes", {})}
    while name in occupied:
        name += "_"
    used = False
    for primitive in primitives:
        material = primitive.get("material")
        attrs = primitive.get("attributes", {})
        if (material is not None and id(materials[material]) in selected
                and primitive.get("mode", 4) in (4, 5) and "TEXCOORD_0" in attrs):
            accessors = gl["accessors"]
            accessor = _entry(accessors, attrs["TEXCOORD_0"], "base-color UV accessor")
            if accessor.get("componentType") != 5126 or accessor.get("type") != "VEC2":
                position = _entry(accessors, attrs.get("POSITION"), "position accessor")
                if not _normalized_unsigned_uv(accessor) or accessor.get("count") != position.get("count"):
                    raise ValueError("glTF base color: expected FLOAT or normalized unsigned VEC2 UVs")
            attrs[name] = attrs["TEXCOORD_0"]
            used = True
    return name if used else None


def transformed_uv(uv, plan, *, top_left=False):
    uv = np.array(uv, dtype=np.float64, copy=True)
    # Trimesh provides V-up; restore glTF top-left coordinates first.
    if not top_left:
        uv[:, 1] = 1 - uv[:, 1]
    uv *= plan.scale
    c, s = math.cos(plan.angle), math.sin(plan.angle)
    return uv @ np.array([[c, s], [-s, c]]) + plan.offset


def repeat_equivalent_uv(uv, faces, size, wrap):
    """Map a verified clamp or mirror interval to repeat UVs, or return None."""
    mapped = uv
    for axis, (length, mode) in enumerate(zip(size, wrap)):
        if mode == 10497:
            continue
        corners = uv[faces, axis]
        if not np.isfinite(corners).all():
            return None
        edge = Fraction(1, 2 * length)
        if length == 1:
            # Every tap on a singleton axis addresses its only texel.
            replacement = 0.5
        elif mode == 33648:
            tiles = np.floor(corners)
            if np.any(tiles != tiles[:, :1]):
                return None
            # Measure each corner from the edge that maps to zero. The
            # subtraction is exact within a tile (or a negation in tile -1).
            replacement = np.where(tiles % 2 == 0, corners - tiles, (tiles + 1) - corners)
            lo = Fraction(float(replacement.min()))
            hi = Fraction(float(replacement.max()))
            if lo < edge or hi > 1 - edge:
                return None
        else:
            lo, hi = (Fraction(float(value)) for value in (corners.min(), corners.max()))
            if lo >= edge and hi <= 1 - edge:
                continue
            first, last = float(edge), float(1 - edge)
            if Fraction(first) != edge or Fraction(last) != 1 - edge:
                return None
            face_lo, face_hi = corners.min(axis=1), corners.max(axis=1)
            # Vertex clamping preserves interpolation only while each face
            # stays in one affine region of the clamp function.
            crosses_first = (face_lo < first) & (face_hi > first)
            crosses_last = (face_lo < last) & (face_hi > last)
            if np.any(crosses_first | crosses_last):
                return None
            replacement = np.clip(corners, first, last)
        if mapped is uv:
            mapped = uv.copy()
        # All incident faces use the same addressed UV for a shared vertex.
        mapped[faces, axis] = replacement
    return mapped
