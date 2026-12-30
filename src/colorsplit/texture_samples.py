"""Experimental glTF base color sampling at projected surface points."""
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache, partial

import numpy as np


def identity_texture_info(ref):
    """Allow explicit identity transforms without silently ignoring a real one."""
    extensions=ref.get("extensions",{})
    if ref.get("texCoord",0)!=0 or set(extensions)-{"KHR_texture_transform"}:
        return False
    transform=extensions.get("KHR_texture_transform",{})
    return (not set(transform)-{"texCoord","offset","rotation","scale"}
            and transform.get("texCoord",0)==0 and transform.get("offset",[0,0])==[0,0]
            and transform.get("rotation",0)==0 and transform.get("scale",[1,1])==[1,1])


def active_triangle_materials(document):
    """Collect materials referenced by triangle primitives in the selected scene."""
    scenes = document.get("scenes", [])
    if not scenes:
        return document.get("materials", [])
    roots = scenes[document.get("scene", 0)].get("nodes", [])
    nodes = document.get("nodes", [])
    todo = list(roots)
    seen = set()
    mesh_ids = set()
    while todo:
        node_id = todo.pop()
        if node_id in seen:
            continue
        seen.add(node_id)
        node = nodes[node_id]
        if "mesh" in node:
            mesh_ids.add(node["mesh"])
        todo.extend(node.get("children", []))
    materials = document.get("materials", [])
    meshes = document.get("meshes", [])
    indices = {primitive["material"] for mesh_id in mesh_ids
               for primitive in meshes[mesh_id].get("primitives", [])
               if primitive.get("mode", 4) in (4, 5) and "material" in primitive}
    return [materials[index] for index in sorted(indices)]


_CONSTANT_TEXTURE_PIXEL_LIMIT = 512 * 512


def small_image_extrema(image):
    """Measure each channel separately so different materials can share this evidence."""
    if getattr(image, "n_frames", 1) != 1 or image.width * image.height > _CONSTANT_TEXTURE_PIXEL_LIMIT:
        return None
    if image.mode == "RGB" and "transparency" not in image.info:
        return image.size, (*image.getextrema(), (255, 255))
    rgba = image if image.mode == "RGBA" else image.convert("RGBA")
    return image.size, rgba.getextrema()


def constant_image_scope(stats, rgb_factor):
    if stats is None:
        return None
    size, extrema = stats
    if size == (1, 1):
        return "single_texel"
    # Filtering and mipmap selection can change a varying channel, but an
    # authored factor of exactly zero removes it from the final material color.
    if all(lo == hi or factor == 0 for (lo, hi), factor in zip(extrema, (*rgb_factor, 1))):
        return "uniform_color"
    return None


def constant_texture_scope(texture, image_stats, pbr):
    """Use verified constant color only when no extension can replace the image."""
    if texture.get("extensions"):
        return None
    factor = pbr.get("baseColorFactor", [1, 1, 1, 1])
    if (not isinstance(factor, list) or len(factor) != 4
            or any(type(value) not in (int, float) or not 0 <= value <= 1 for value in factor)):
        return None
    return constant_image_scope(image_stats.get(texture.get("source")), factor[:3])


def _is_fixed_texel_center(offset, stats):
    if stats is None or not isinstance(offset, list) or len(offset) != 2:
        return False
    size, _ = stats
    for uv, texels in zip(offset, size):
        if type(uv) not in (int, float) or not 0 < uv < 1 or float(np.float32(uv)) != uv:
            return False
        if (Fraction(uv) * texels).denominator != 2:
            return False
    return True


def requires_base_level_bilinear_proof(sampler):
    """Recognize base-level filter pairs whose equivalence needs a bilinear proof."""
    filters = (sampler.get("minFilter"), sampler.get("magFilter"))
    return (filters in ((9728, 9729), (9729, 9728), (9729, 9729))
            or (filters[0] == 9729 and "magFilter" not in sampler))


def base_color_filter_scope(document, materials, image_stats, fixed_face_uv_materials):
    """Classify filters for the selected triangle materials."""
    textures = document.get("textures", [])
    samplers = document.get("samplers", [])
    scope = None
    verify_linear = False
    prove_optional_magnification = False
    for material in materials:
        pbr = material.get("pbrMetallicRoughness", {})
        ref = pbr.get("baseColorTexture")
        if ref is None:
            continue
        texture = textures[ref["index"]]
        sampler_id = texture.get("sampler")
        if sampler_id is not None and (type(sampler_id) is not int
                                       or not 0 <= sampler_id < len(samplers)):
            return "unsupported"
        sampler = {} if sampler_id is None else samplers[sampler_id]
        filters = (sampler.get("minFilter"), sampler.get("magFilter"))
        constant_scope = constant_texture_scope(texture, image_stats, pbr)
        if (constant_scope is not None
                and filters[0] in (None, 9728, 9729, 9984, 9985, 9986, 9987)
                and filters[1] in (None, 9728, 9729)):
            if scope in (None, "single_texel"):
                scope = constant_scope
            continue
        transform = ref.get("extensions", {}).get("KHR_texture_transform")
        scale = transform.get("scale") if isinstance(transform, dict) else None
        if (filters[0] in (9728, 9729, 9984, 9985, 9986, 9987)
                and not texture.get("extensions") and scale == [0, 0]
                and all(type(value) in (int, float) for value in scale)):
            # A zero UV derivative selects magnification at the fixed sample point.
            # The UV adapter validates and applies the declared transform.
            if filters[1] == 9728 and filters[0] != 9728:
                if scope not in ("nearest_assumed", "texel_center_magnification"):
                    scope = "nearest_magnification"
                continue
            if (filters[1] == 9729 or "magFilter" not in sampler) and _is_fixed_texel_center(
                transform.get("offset"), image_stats.get(texture.get("source"))
            ):
                # At the exact center, linear and nearest use the same texel.
                if scope != "nearest_assumed":
                    scope = "texel_center_magnification"
                continue
        if requires_base_level_bilinear_proof(sampler) and not texture.get("extensions"):
            verify_linear = True
            continue
        if filters[0] == 9728 and "magFilter" not in sampler and not texture.get("extensions"):
            prove_optional_magnification = True
            continue
        if (filters[0] in (9984, 9985, 9986, 9987)
                and (filters[1] in (9728, 9729) or "magFilter" not in sampler)
                and not texture.get("extensions")):
            # Decode the authored corners before deciding whether minification can occur.
            fixed_face_uv_materials.append(material)
            if filters[1] != 9728:
                verify_linear = True
            elif scope not in ("nearest_assumed", "texel_center_magnification"):
                scope = "nearest_magnification"
            continue
        if any(f is not None and f != 9728 for f in filters):
            return "unsupported"
        if None in filters:
            scope = "nearest_assumed"
        elif scope in (None, "single_texel", "uniform_color"):
            scope = "nearest_declared"
    if verify_linear:
        return "unsupported" if scope == "nearest_assumed" else "linear_uniform_neighborhood"
    if prove_optional_magnification and scope != "nearest_assumed":
        return "optional_magnification_proof"
    return scope


@dataclass
class TextureSpan:
    start: int
    end: int
    uv_at_corners: np.ndarray
    image: object
    factor: np.ndarray
    vertex_at_corners: np.ndarray | None
    top_left: bool = False


def texture_vertex_rgb(visual, faces):
    """Read the linear RGB multipliers retained by the texture visual."""
    colors = getattr(visual, "vertex_attributes", {}).get("color")
    if colors is None:
        return None
    colors = np.asarray(colors)
    rgb = colors[faces, :3].astype(np.float64)
    if colors.dtype.kind == "u":
        rgb /= np.iinfo(colors.dtype).max
    elif colors.dtype.kind != "f" or rgb.max(initial=0) > 1:
        rgb /= 255.
    return rgb


def fold_constant_vertex_rgb(factor, corners):
    """Fold an exactly constant RGB multiplier over the whole texture span."""
    if corners is not None and len(corners):
        fixed = corners[0, 0]
        if np.all((fixed >= 0) & (fixed <= 1)) and np.all(corners == fixed):
            return factor * fixed, None
    return factor, corners


def source_texture_span(mesh, faces, start, pixel_limit, *, uv_override=None, linear_factor=None):
    visual=mesh.visual
    if visual.kind!="texture" or visual.uv is None:
        return None
    mat=visual.material
    image=getattr(mat,"baseColorTexture",None)
    if image is None:
        image=getattr(mat,"image",None)
    if image is None:
        return None
    if image.width*image.height>pixel_limit:
        raise ValueError("Material texture exceeds the pixel limit.")
    coords = visual.uv if uv_override is None else uv_override
    uv=np.asarray(coords[faces],dtype=np.float64)
    if not np.isfinite(uv).all():
        raise ValueError("Non-finite texture coordinates.")
    factor=getattr(mat,"baseColorFactor",None)
    factor=np.ones(3) if factor is None else np.asarray(factor[:3],dtype=float)/255.
    if linear_factor is not None:
        factor = np.asarray(linear_factor)
    factor, vertex = fold_constant_vertex_rgb(factor, texture_vertex_rgb(visual, faces))
    return TextureSpan(start, start+len(faces), uv, image, factor, vertex, top_left=uv_override is not None)


def _support_may_touch_triangle(centers, triangle):
    # Each contributor has a square support extending one texel from
    # its center. The caller already checked the two square axes by
    # enumerating the enclosing rectangle. Check the triangle edge axes.
    edges = np.roll(triangle, -1, axis=0) - triangle
    axes = edges[:, [1, 0]] * [1, -1]
    projected_triangle = (triangle - triangle[0]) @ axes.T
    projected_centers = (centers - triangle[0]) @ axes.T
    radius = np.abs(axes).sum(axis=1)
    # Keep contacts and numerical near-contacts in the proof.
    scale = max(1.0, float(np.abs(triangle).max()))
    padding = 32 * np.finfo(float).eps * scale * radius
    reach = radius + padding
    return np.all((projected_centers + reach >= projected_triangle.min(axis=0)) &
                  (projected_centers - reach <= projected_triangle.max(axis=0)), axis=1)


_EXACT_BILINEAR_CHECK_LIMIT = 4_096


def mipmapped_faces_uniform(spans):
    """Prove each face color independent of UV and mip level."""
    for span in spans:
        stats = small_image_extrema(span.image)
        if stats is None:
            return False
        vertex = span.vertex_at_corners
        if vertex is None:
            if constant_image_scope(stats, span.factor) is None:
                return False
            continue
        _, extrema = stats
        if extrema[3][0] != extrema[3][1] or not np.all((vertex >= 0) & (vertex <= 1)):
            return False
        if not np.all(vertex == vertex[:, :1]):
            return False
        varying_rgb = np.array([lo != hi for lo, hi in extrema[:3]])
        effective = vertex[:, 0] * span.factor
        if np.any(effective[:, varying_rgb] != 0):
            return False
    return bool(spans)


def linear_neighborhoods_uniform(spans):
    """Conservatively prove identical bilinear contributors over each UV triangle."""
    remaining = 250_000
    exact_remaining = _EXACT_BILINEAR_CHECK_LIMIT
    for span in spans:
        width, height = span.image.size
        if getattr(span.image, "n_frames", 1) != 1 or width * height > _CONSTANT_TEXTURE_PIXEL_LIMIT:
            return False
        pixels = np.asarray(span.image.convert("RGBA"))
        if not span.top_left:
            pixels = pixels[::-1]
        if np.all(pixels == pixels[0, 0]):
            continue
        size = np.array([width, height])
        coords = span.uv_at_corners * size - 0.5
        if np.max(np.abs(coords), initial=0.0) >= 2**40:
            return False
        # A bilinear sample uses floor(uv * size - 0.5) and its next
        # neighbor on each axis. The corner bounds enclose the entire UV
        # triangle. Include additional neighbors at exact boundaries.
        lo = np.floor(np.nextafter(coords.min(axis=1), -np.inf)).astype(np.int64)
        hi = np.floor(np.nextafter(coords.max(axis=1), np.inf)).astype(np.int64) + 1
        extent = hi - lo + 1
        lengths = np.minimum(extent, size)
        remaining -= int(np.prod(lengths, axis=1).sum())
        if remaining < 0:
            return False
        for (x, y), (nx, ny), (full_nx, full_ny), triangle, uv in zip(
            lo, lengths, extent, coords, span.uv_at_corners
        ):
            rows = np.arange(y, y+ny) % height
            cols = np.arange(x, x+nx) % width
            neighborhood = pixels[np.ix_(rows, cols)]
            if np.all(neighborhood == neighborhood[0, 0]):
                continue
            if (full_nx, full_ny) != (nx, ny):
                # A uniform wrapped neighborhood needs one copy per texel.
                # An unlike texel must be tested at every unwrapped location.
                # Use Python integers because large UV ranges can overflow
                # int64 when multiplied, even before any array is allocated.
                remaining -= int(full_nx) * int(full_ny) - int(nx) * int(ny)
                if remaining < 0:
                    return False
                rows = np.arange(y, y+full_ny) % height
                cols = np.arange(x, x+full_nx) % width
                neighborhood = pixels[np.ix_(rows, cols)]
            ref_x, ref_y = np.floor(uv[0] * size).astype(np.int64) % size
            dy, dx = np.nonzero(np.any(neighborhood != pixels[ref_y, ref_x], axis=2))
            centers = np.column_stack((x + dx, y + dy))
            for center in centers[_support_may_touch_triangle(centers, triangle)]:
                if exact_remaining == 0:
                    return False
                exact_remaining -= 1
                if _exact_bilinear_contributes(uv, size, center):
                    return False
    return bool(spans)


def gather(model,ids,weights,pixels, *, spans=None):
    rgb=model.face_rgb[ids].copy()
    selected_spans = model.texture_spans if spans is None else spans
    for span in selected_spans:
        use=(ids>=span.start)&(ids<span.end)
        if not use.any():
            continue
        uv=span.uv_at_corners[ids[use]-span.start]
        # Anchor interpolation at a corner to preserve constant rows exactly.
        origin = uv[:, 0]
        texcoords = origin + np.einsum("ni,nij->nj", weights[use, 1:], uv[:, 1:] - origin[:, None])
        # Imported glTF spans use top-left UVs. Other spans may use V-up.
        # Both paths use nearest sampling with repeat wrapping.
        uv_repeat=np.mod(texcoords,1.)
        key=id(span.image)
        if key not in pixels:
            pixels[key]=np.asarray(span.image.convert("RGB"))
        im=pixels[key]
        h,w=im.shape[:2]
        # Floating-point modulo can round tiny negative inputs to exactly 1.
        col, row = np.minimum((uv_repeat*[w,h]).astype(int), [w-1,h-1]).T
        if not span.top_left:
            row = h-1-row
        u=im[row,col].astype(float)/255.
        linear=np.where(u<=.04045,u/12.92,((u+.055)/1.055)**2.4)*span.factor
        if span.vertex_at_corners is not None:
            v=span.vertex_at_corners[ids[use]-span.start]
            # Anchoring at a corner preserves an exactly constant face factor.
            origin = v[:, 0]
            linear *= origin + np.einsum("ni,nij->nj", weights[use, 1:], v[:, 1:] - origin[:, None])
        linear=np.clip(linear,0,1)
        rgb[use]=np.rint(255*np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)).astype(np.uint8)
    return rgb


def _clip(polygon, values, threshold):
    """Clip in barycentric space, including when the UV map is singular."""
    if not len(polygon):
        return polygon
    d = polygon @ values - threshold
    result = []
    for i, end in enumerate(polygon):
        j = i - 1
        if (d[j] >= 0) != (d[i] >= 0):
            result.append(polygon[j] + d[j] / (d[j] - d[i]) * (end - polygon[j]))
        if d[i] >= 0:
            result.append(end)
    return np.asarray(result)


def _exact_bilinear_contributes(uv, size, center):
    """Find positive weight inside the texel's open support square."""
    u, v = (np.array([Fraction(float(value)) * int(length) - Fraction(1, 2)
                      for value in axis]) for axis, length in zip(uv.T, size))
    x, y = map(int, center)
    corners = np.eye(3, dtype=int).astype(object)
    strip = _clip(_clip(corners, u, x - 1), -u, -x - 1)
    footprint = _clip(_clip(strip, v, y - 1), -v, -y - 1)
    if not len(footprint):
        return False
    # The mean of the clipped vertices is strictly within each support
    # bound unless every vertex lies on that bound. This also works for
    # faces whose UVs collapse to a line or point.
    midpoint = footprint.sum(axis=0) / Fraction(len(footprint))
    return x - 1 < midpoint @ u < x + 1 and y - 1 < midpoint @ v < y + 1


def _fan_determinants(polygon):
    if len(polygon) < 3:
        return np.empty(0)
    # Use local differences so a small corner footprint keeps its area.
    # Clipping yields a convex polygon, so any noncollinear fan triangle suffices.
    x, y = (polygon[1:, :2] - polygon[0, :2]).T
    return x[:-1]*y[1:] - y[:-1]*x[1:]


def _exact_cell_has_area(u, v, x, y):
    """Resolve a borderline floating-point footprint from the original UVs."""
    corners = np.array([[Fraction(int(i == j)) for j in range(3)] for i in range(3)])
    exact_u = np.array([Fraction(value) for value in u])
    exact_v = np.array([Fraction(value) for value in v])
    strip = _clip(_clip(corners, exact_u, x), -exact_u, -x-1)
    footprint = _clip(_clip(strip, exact_v, y), -exact_v, -y-1)
    return bool(np.any(_fan_determinants(footprint)))


class TextureAuditUnavailable(ValueError):
    pass


def _texel_color_table(factor, vertex_factor=None):
    """Map the 256 byte values in each color channel through the material factor."""
    srgb = np.arange(256, dtype=float)[:, None] / 255
    linear = np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055)**2.4)
    linear = linear * factor
    if vertex_factor is not None:
        linear *= vertex_factor
    linear = np.clip(linear, 0, 1)
    return np.rint(255*np.where(linear <= .0031308, 12.92*linear,
                                1.055*linear**(1/2.4)-.055)).astype(int)


def _footprints(model, source):
    checked = 0
    budget = 250_000
    triangles = source.triangles
    corners = np.eye(3)
    channels = np.arange(3)
    for span in model.texture_spans:
        image = np.asarray(span.image.convert("RGB"))
        height, width = image.shape[:2]
        extrema = small_image_extrema(span.image)
        vertex = span.vertex_at_corners
        face_variation = None
        if vertex is not None:
            if not np.all((vertex >= 0) & (vertex <= 1)):
                raise TextureAuditUnavailable("interpolated_vertex_color")
            masked = span.factor == 0
            varying = np.any(vertex != vertex[:, :1], axis=(0, 1))
            if np.any(varying & ~masked) and extrema is not None:
                # A channel that is zero at every texel stays zero under filtering.
                masked |= ~image.any(axis=(0, 1))
            if np.any(varying & ~masked):
                # Each of these importer scopes guarantees that the nearest
                # footprint represents the source filter on the face.
                if model.base_color_filter not in (
                    "nearest_declared", "nearest_magnification", "texel_center_magnification",
                    "linear_uniform_neighborhood",
                ):
                    raise TextureAuditUnavailable("interpolated_vertex_color")
                face_variation = np.any(vertex != vertex[:, :1], axis=1) & ~masked
            face_factors = np.where(masked, 1, vertex[:, 0])
        if vertex is None:
            color_table = _texel_color_table(span.factor)
            constant_color = constant_image_scope(extrema, span.factor) is not None
        else:
            # Bound memory even when each face has a distinct multiplier.
            face_table = lru_cache(maxsize=64)(partial(_texel_color_table, span.factor))
        for face, uv in enumerate(span.uv_at_corners, span.start):
            varying_channels = () if face_variation is None else np.flatnonzero(
                face_variation[face - span.start]
            )
            if vertex is not None:
                vertex_factor = face_factors[face - span.start]
                color_table = face_table(tuple(vertex_factor))
                constant_color = (not len(varying_channels)
                                  and constant_image_scope(extrema, span.factor * vertex_factor) is not None)
            if constant_color:
                # The entire face samples the same color.
                if checked == budget:
                    raise TextureAuditUnavailable("texel_budget")
                checked += 1
                yield face, triangles[face], color_table[image[0, 0], channels], [0, 0]
                continue
            u, v = (uv * [width, height]).T
            x0, x1 = int(np.floor(u.min())), int(np.floor(u.max()))
            y0, y1 = int(np.floor(v.min())), int(np.floor(v.max()))
            cells = (x1 - x0 + 1) * (y1 - y0 + 1)
            if checked + cells > budget:
                raise TextureAuditUnavailable("texel_budget")
            checked += cells
            for x in range(x0, x1 + 1):
                strip = _clip(_clip(corners, u, x), -u, -x-1)
                if not len(strip):
                    continue
                first_row, last_row = y0, y1
                if y1-y0 > 2 and max(abs(y0), abs(y1)) < 2**40:
                    # Keep one neighboring row beyond either rounded bound.
                    # Very large coordinates retain the full scan because
                    # their rounding error can approach a texel.
                    strip_v = strip @ v
                    first_row = max(y0, int(np.floor(strip_v.min())) - 1)
                    last_row = min(y1, int(np.floor(strip_v.max())) + 1)
                for y in range(first_row, last_row + 1):
                    footprint = _clip(_clip(strip, v, y), -v, -y-1)
                    area = np.max(np.abs(_fan_determinants(footprint)), initial=0.)
                    if not area:
                        continue
                    # Below this scale, confirm area using exact input floats.
                    # A real small patch still counts toward color coverage.
                    if area <= 1e-14 and not _exact_cell_has_area(u, v, x, y):
                        continue
                    row = y % height if span.top_left else height-1-y % height
                    column = x % width
                    texel = image[row, column]
                    if len(varying_channels) and texel[varying_channels].any():
                        raise TextureAuditUnavailable("interpolated_vertex_color")
                    rgb = color_table[texel, channels]
                    yield face, footprint @ triangles[face], rgb, [column, y % height]


_FOOTPRINT_CACHE_LIMIT = 4096


class TextureFootprints:
    """Reuse a complete small scan within one split, or stream large scans."""
    def __init__(self, model, source):
        self._model = model
        self._source = source
        self._cached = None

    def __iter__(self):
        if self._cached is not None:
            yield from self._cached
            return
        records = []
        for record in _footprints(self._model, self._source):
            if records is not None:
                if len(records) == _FOOTPRINT_CACHE_LIMIT:
                    records = None
                else:
                    records.append(record)
            yield record
        # Reaching here certifies the scan completed without a budget error.
        self._cached = records

    def replay(self):
        """Read completed coverage or stream a fresh scan without buffering."""
        if self._cached is not None:
            return iter(self._cached)
        return _footprints(self._model, self._source)


def audit_print_texture(model, source, axis, cut, colors, *, footprints=None):
    """Check all positive-area nearest/repeat texel footprints on both sides."""
    checked = 0
    if footprints is None:
        footprints = _footprints(model, source)
    try:
        for face, polygon, rgb, texel in footprints:
            checked += 1
            positions = polygon[:, axis]
            if np.all(source.triangles[face, :, axis] == cut):
                occupied = (source.face_normals[face, axis] > 0,
                            source.face_normals[face, axis] < 0)
            else:
                occupied = (positions.min() < cut-1e-10, positions.max() > cut+1e-10)
            for side, present in enumerate(occupied):
                if present and np.linalg.norm(rgb-colors[side]) > 24:
                    return {"texel_cells": checked, "face": face, "source_rgb": rgb.tolist(),
                            "output_rgb": colors[side].tolist(), "texel": texel}
    except TextureAuditUnavailable as error:
        return {"unavailable": str(error), "texel_cells": checked}
    return {"texel_cells": checked}


def texture_boundary_planes(model, source, palette, *, footprints=None):
    """Find axial separators between texels exclusive to either output color."""
    if len(palette) != 2:
        return [[], [], []]
    low = np.full((2, 3), np.inf)
    high = np.full((2, 3), -np.inf)
    if footprints is None:
        footprints = _footprints(model, source)
    try:
        for _, polygon, rgb, _ in footprints:
            matches = np.flatnonzero(np.linalg.norm(palette.astype(float)-rgb, axis=1) <= 24)
            # Keep separators for known colors even if a later full audit
            # must reject a footprint outside the two-color palette.
            if len(matches) == 1:
                k = matches[0]
                low[k] = np.minimum(low[k], polygon.min(axis=0))
                high[k] = np.maximum(high[k], polygon.max(axis=0))
    except TextureAuditUnavailable:
        return [[], [], []]
    planes = [[], [], []]
    if np.isfinite(low).all():
        for axis in range(3):
            for a, b in ((0, 1), (1, 0)):
                if high[a, axis] <= low[b, axis] + 1e-10:
                    planes[axis].append(float((high[a, axis] + low[b, axis])/2))
    return planes
