"""Bound colors for an explicit surface footprint on a repeat-wrapped GLB atlas."""

import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh as tr

from colorsplit.io import _gl_header, _read
from colorsplit.texture_samples import _clip, identity_texture_info


def box_mipmaps(image):
    """Build the declared diagnostic reference in linear RGB."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float64) / 255
    levels = [np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)]
    while levels[-1].shape[:2] != (1, 1):
        level = levels[-1]
        height, width = level.shape[:2]
        dy, dx = min(height, 2), min(width, 2)
        levels.append(level.reshape(height // dy, dy, width // dx, dx, 3).mean(axis=(1, 3)))
    return levels


def face_color_bounds(uv, levels, lod, budget, *, tight=False, nearest_mag=False):
    """Enclose every bilinear sample and blend at the selected reference LOD."""
    lower_level = int(np.floor(lod))
    blend = lod - lower_level
    rgb = np.zeros((2, 3))
    for index in range(lower_level, int(np.ceil(lod)) + 1):
        image = levels[index]
        height, width = image.shape[:2]
        coords = uv * [width, height] - .5
        lo = np.nextafter(coords.min(axis=0), -np.inf)
        hi = np.nextafter(coords.max(axis=0), np.inf)
        lower = np.floor(lo).astype(np.int64)
        upper = np.floor(hi).astype(np.int64) + 1
        extent = upper - lower + 1
        nx, ny = np.minimum(extent, [width, height])
        if tight and np.all(hi - lo <= [width, height]):
            # Within a bilinear cell extrema over a rectangle occur at its corners.
            # Evaluate each clipped cell corner, sharing adjacent endpoints.
            xs, ys = [np.r_[start, np.arange(first + 1, last), end]
                      for start, end, first, last in zip(lo, hi, lower, upper)]
            budget -= len(xs) * len(ys)
            if budget < 0:
                raise ValueError("Mip diagnostic exceeded its texel budget.")
            x, y = np.meshgrid(xs, ys)
            ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
            fx, fy = (x - ix)[..., None], (y - iy)[..., None]
            a = image[iy % height, ix % width]
            b = image[iy % height, (ix + 1) % width]
            c = image[(iy + 1) % height, ix % width]
            d = image[(iy + 1) % height, (ix + 1) % width]
            pixels = ((1 - fx) * a + fx * b) * (1 - fy) + ((1 - fx) * c + fx * d) * fy
        else:
            budget -= int(nx * ny)
            if budget < 0:
                raise ValueError("Mip diagnostic exceeded its texel budget.")
            columns = (lower[0] + np.arange(nx)) % width
            rows = (lower[1] + np.arange(ny)) % height
            pixels = image[np.ix_(rows, columns)]
        minimum, maximum = pixels.min(axis=(0, 1)), pixels.max(axis=(0, 1))
        if tight and nearest_mag and lod == 0:
            nearest = uv * [width, height]
            start = np.floor(np.nextafter(nearest.min(axis=0), -np.inf)).astype(np.int64)
            end = np.floor(np.nextafter(nearest.max(axis=0), np.inf)).astype(np.int64)
            nx, ny = np.minimum(end - start + 1, [width, height])
            budget -= int(nx * ny)
            if budget < 0:
                raise ValueError("Mip diagnostic exceeded its texel budget.")
            texels = image[np.ix_((start[1] + np.arange(ny)) % height, (start[0] + np.arange(nx)) % width)]
            minimum = np.minimum(minimum, texels.min(axis=(0, 1)))
            maximum = np.maximum(maximum, texels.max(axis=(0, 1)))
        weight = 1 - blend if index == lower_level else blend
        rgb[0] += weight * minimum
        rgb[1] += weight * maximum
    srgb = np.where(rgb <= .0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - .055)
    return np.clip(srgb * 255, 0, 255), budget


def _inset_regions(points, inset):
    """Partition a source face into a closed box and its disjoint exterior."""
    lower, upper, _ = inset
    inside = np.eye(3)
    outside = []
    for axis in range(3):
        for sign, bound in ((1, lower[axis]), (-1, upper[axis])):
            coordinates = sign * points[:, axis]
            threshold = sign * bound
            if not np.all(coordinates == threshold):
                outside.append(_clip(inside, -coordinates, -threshold))
                inside = _clip(inside, coordinates, threshold)
            if len(inside) < 3:
                return inside, outside
    return inside, outside


def _subtriangles(triangle):
    a, b, c = triangle
    ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.array(((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)))


def _valid_face_label(label, count, remaining=5):
    if isinstance(label, list):
        return (remaining > 0 and len(label) == 4
                and all(_valid_face_label(child, count, remaining - 1) for child in label))
    return label is None or (type(label) is int and 0 <= label < count)


def _has_assignment(label):
    return any(map(_has_assignment, label)) if isinstance(label, list) else label is not None


def _assigned_areas(uv, label, palette, levels, lod, depth, budget, nearest_mag):
    if label is None:
        return np.array([0., 0., 1.]), budget
    if isinstance(label, list):
        total = np.zeros(3)
        for triangle, child in zip(_subtriangles(uv), label, strict=True):
            fractions, budget = _assigned_areas(triangle, child, palette, levels, lod, depth, budget, nearest_mag)
            total += .25 * fractions
        return total, budget
    return palette_areas(uv, None, 0., palette[label:label + 1], levels, lod, depth, budget,
                         nearest_mag=nearest_mag)


def palette_areas(uv, coordinates, cut, palette, levels, lod, depth, budget, *,
                  nearest_mag=False, points=None, inset=None):
    """Return certified, outside-tolerance and unresolved fractions of a face."""
    fractions = np.zeros(3)
    if inset is None:
        exterior = [np.eye(3)]
        regions = []
    else:
        inside, exterior = _inset_regions(points, inset)
        regions = [(inside, inset[2][None, :])]
    if coordinates is None:
        regions.extend((polygon, palette) for polygon in exterior)
    elif np.all(coordinates == cut):
        fractions[2] = sum(abs(float(np.linalg.det(polygon[[0, i, i + 1]])))
                           for polygon in exterior for i in range(1, len(polygon) - 1))
    else:
        regions.extend((_clip(polygon, sign * coordinates, sign * cut), color[None, :])
                       for polygon in exterior
                       for sign, color in zip((-1, 1), palette))
    for polygon, colors in regions:
        pending = [(polygon[[0, i, i + 1]], depth) for i in range(1, len(polygon) - 1)]
        while pending:
            triangle, remaining = pending.pop()
            area = abs(float(np.linalg.det(triangle)))
            if area == 0:
                continue
            box, budget = face_color_bounds(triangle @ uv, levels, lod, budget,
                                            tight=True, nearest_mag=nearest_mag)
            upper = np.linalg.norm(np.max(np.abs(box[:, None, :] - colors), axis=0), axis=1)
            lower = np.linalg.norm(np.maximum(np.maximum(box[0] - colors, colors - box[1]), 0), axis=1)
            if np.any(upper <= 24):
                fractions[0] += area
            elif np.all(lower > 24):
                fractions[1] += area
            elif remaining:
                pending.extend((piece, remaining - 1) for piece in _subtriangles(triangle))
            else:
                fractions[2] += area
    return fractions, budget


def check_reference(document):
    if document.get("extensionsRequired") or any(
        "uri" in resource for key in ("buffers", "images") for resource in document.get(key, [])
    ):
        raise ValueError("The diagnostic requires a self-contained, uncompressed GLB.")
    materials = document.get("materials", [])
    if len(materials) != 1:
        raise ValueError("Expected one material.")
    material = materials[0]
    pbr = material.get("pbrMetallicRoughness", {})
    ref = pbr.get("baseColorTexture")
    if (material.get("alphaMode", "OPAQUE") != "OPAQUE" or not ref or not identity_texture_info(ref)
            or pbr.get("baseColorFactor", [1, 1, 1, 1]) != [1, 1, 1, 1]):
        raise ValueError("Expected opaque base color with identity UV mapping and multiplier.")
    for mesh in document.get("meshes", []):
        for primitive in mesh["primitives"]:
            if (primitive.get("material") != 0 or primitive.get("mode", 4) != 4
                    or "COLOR_0" in primitive["attributes"] or primitive.get("extensions")
                    or primitive.get("targets")):
                raise ValueError("Expected plain triangles using the atlas without vertex colors.")
    if document.get("skins"):
        raise ValueError("Skinned models are outside the diagnostic reference.")
    texture = document["textures"][ref["index"]]
    sampler = document["samplers"][texture["sampler"]]
    if (texture.get("extensions") or sampler.get("minFilter") != 9987
            or sampler.get("magFilter") not in (None, 9728, 9729)
            or any(sampler.get(key, 10497) != 10497 for key in ("wrapS", "wrapT"))):
        raise ValueError("Expected a repeat-wrapped LINEAR_MIPMAP_LINEAR atlas.")
    return sampler.get("magFilter") != 9729


def measure(path, target_mm, footprints, *, palette=None, axis=0, cut=0., depth=3,
            node=None, show_failures=False, inset=None, face_labels=None):
    if not np.isfinite(target_mm) or target_mm <= 0 or any(
        not np.isfinite(mm) or mm <= 0 for mm in footprints
    ):
        raise ValueError("Size and footprints must be finite and positive.")
    if show_failures and (node is None or palette is None):
        raise ValueError("Face detail requires a node and a palette.")
    if face_labels is not None and (node is None or palette is None or axis is not None):
        raise ValueError("Face labels require a selected node and a palette without an axial cut.")
    if inset is not None:
        if node is None or palette is None or axis is None:
            raise ValueError("An inset requires a selected node and an axial palette cut.")
        inset = np.asarray(inset, dtype=float)
        if (inset.shape != (3, 3) or not np.isfinite(inset).all()
                or np.any(inset[0] >= inset[1]) or np.any((inset[2] < 0) | (inset[2] > 255))):
            raise ValueError("Expected finite inset bounds with positive extent and an RGB swatch.")
    raw = _read(path)
    nearest_mag = check_reference(_gl_header(raw, "glb"))
    scene = tr.load_scene(io.BytesIO(raw), file_type="glb", resolver={}, process=False)
    nodes = sorted(scene.graph.nodes_geometry)
    if not nodes or sum(len(scene.geometry[scene.graph[node][1]].faces) for node in nodes) > 100_000:
        raise ValueError("The diagnostic requires 1–100,000 triangles.")
    if node is not None:
        if node not in nodes:
            raise ValueError(f"Unknown scene node: {node}")
        nodes = [node]
    extent = float(scene.extents.max())
    if not np.isfinite(extent) or extent <= 0:
        raise ValueError("Model has no finite extent.")
    scale = target_mm / extent
    center = scene.bounds.mean(axis=0)
    if palette is not None:
        palette = np.asarray(palette, dtype=float)
        expected_counts = range(1, 9) if axis is None else (2,)
        if (palette.ndim != 2 or palette.shape[1] != 3 or len(palette) not in expected_counts
                or not np.all((palette >= 0) & (palette <= 255))):
            raise ValueError("Expected two RGB colors for a cut or one to eight colors without a cut.")
        if not 0 <= depth <= 5 or (axis is not None and (axis not in range(3) or not np.isfinite(cut))):
            raise ValueError("Expected depth between 0 and 5 and a finite axial cut if specified.")
    elif axis is None:
        raise ValueError("A palette is required to measure color coverage without a cut.")
    image = scene.geometry[scene.graph[nodes[0]][1]].visual.material.baseColorTexture
    if (image.width * image.height > 512 * 512
            or any(length & (length - 1) for length in image.size)):
        raise ValueError("Expected a power-of-two atlas with at most 262,144 pixels.")
    # Trimesh exposes UVs in row-up coordinates. Mirror image rows to match.
    levels = [level[::-1] for level in box_mipmaps(image)]
    budget = 2_000_000
    reports = []
    for node in nodes:
        transform, geometry = scene.graph[node]
        mesh = scene.geometry[geometry]
        position = ((tr.transform_points(mesh.vertices, transform) - center) * scale)[mesh.faces]
        if face_labels is not None:
            if (not isinstance(face_labels, (list, tuple)) or len(face_labels) != len(mesh.faces)
                    or not all(_valid_face_label(label, len(palette)) for label in face_labels)):
                raise ValueError("Expected one palette index, null, or four-child subdivision per original face.")
        uv = mesh.visual.uv[mesh.faces]
        if not np.isfinite(position).all() or not np.isfinite(uv).all() or np.max(np.abs(uv)) >= 2**30:
            raise ValueError("UVs or positions exceed the diagnostic range.")
        edges = (position[:, 1:] - position[:, :1]).transpose(0, 2, 1)
        area = np.linalg.norm(np.cross(edges[:, :, 0], edges[:, :, 1]), axis=1) / 2
        valid = area > 0
        if not np.any(valid):
            raise ValueError("A surface region has no positive-area triangles.")
        texture_edges = ((uv[:, 1:] - uv[:, :1]) * image.size).transpose(0, 2, 1)
        jacobians = texture_edges[valid] @ np.linalg.pinv(edges[valid])
        density = np.linalg.svd(jacobians, compute_uv=False)[:, 0]
        by_scale = {}
        for mm in footprints:
            lods = np.clip(np.log2(np.maximum(1, density * mm)), 0, len(levels) - 1)
            bounds = []
            for corners, lod in zip(uv[valid], lods):
                box, budget = face_color_bounds(corners, levels, lod, budget)
                bounds.append(box)
            bounds = np.asarray(bounds)
            widths = np.linalg.norm(bounds[:, 1] - bounds[:, 0], axis=1)
            within = widths <= 24
            by_scale[str(mm)] = {
                "max_lod": float(max(lods)),
                "max_rgb_box_diameter": float(max(widths)),
                "area_fraction_rgb_box_at_most_24": float(area[valid][within].sum() / area[valid].sum()),
                "rgb_bounds": [bounds[:, 0].min(axis=0).tolist(), bounds[:, 1].max(axis=0).tolist()],
            }
            if palette is not None:
                totals = np.zeros(3)
                failures = []
                face_ids = np.flatnonzero(valid)
                for face, corners, points, lod, face_area in zip(face_ids, uv[valid], position[valid], lods, area[valid]):
                    if face_labels is not None:
                        fractions, budget = _assigned_areas(
                            corners, face_labels[face], palette, levels, lod, depth, budget, nearest_mag,
                        )
                    else:
                        fractions, budget = palette_areas(
                            corners, None if axis is None else points[:, axis], cut, palette, levels, lod, depth, budget,
                            nearest_mag=nearest_mag, points=points, inset=inset,
                        )
                    totals += fractions * face_area
                    if show_failures and fractions[1] > 0:
                        failures.append({
                            "face": int(face),
                            "center_mm": points.mean(axis=0).tolist(),
                            "outside_tolerance_mm2": float(fractions[1] * face_area),
                        })
                if show_failures:
                    failures.sort(key=lambda row: (-row["outside_tolerance_mm2"], row["face"]))
                    by_scale[str(mm)]["largest_rejected_faces"] = failures[:20]
                by_scale[str(mm)]["palette_area_fractions"] = dict(zip(
                    ("certified", "outside_tolerance", "unresolved"), (totals / area[valid].sum()).tolist(),
                ))
        reports.append({"node": node, "surface_area_mm2": float(area[valid].sum()),
                        "triangles": int(valid.sum()),
                        "zero_area_triangles": int((~valid).sum()), "footprints_mm": by_scale})
    result = {"input_sha256": hashlib.sha256(raw).hexdigest(), "target_mm": target_mm,
            "atlas_size": list(image.size), "regions": reports,
            "scope": "Linear RGB box-generated mipmaps, isotropic footprint, conservative RGB boxes. Digital diagnostic only."}
    if palette is not None:
        settings = {"subdivision_depth": depth, "tolerance_rgb": 24,
                    "includes_nearest_magnification": nearest_mag}
        if face_labels is not None:
            result["face_palette"] = {**settings, "rgb": palette.tolist(),
                                      "assigned_faces": sum(_has_assignment(label) for label in face_labels)}
        elif axis is None:
            result["palette_only"] = {**settings, "rgb": palette.tolist()}
        else:
            result["palette_cut"] = {**settings, "axis": "xyz"[axis], "offset_mm": cut,
                                     "below_above_rgb": palette.tolist()}
    if inset is not None:
        result["palette_cut"]["inset"] = {
            "bounds_mm": inset[:2].tolist(), "rgb": inset[2].tolist(),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument("--size", type=float, default=65)
    parser.add_argument("--footprint", type=float, action="append")
    parser.add_argument("--palette", nargs="+", metavar="RGB",
                        help="Six hex digits per color, below then above for a cut")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--face-labels", type=Path, help="JSON array of palette indices or nulls in source face order")
    mode.add_argument("--palette-only", action="store_true",
                        help="Allow any palette color at each surface patch, without testing a cut")
    parser.add_argument("--node", help="Measure one named scene node in the original scene coordinates")
    parser.add_argument("--show-failures", action="store_true",
                        help="List up to 20 faces of the selected node by rejected area")
    parser.add_argument("--inset", nargs=7,
                        metavar=("XMIN", "YMIN", "ZMIN", "XMAX", "YMAX", "ZMAX", "RGB"),
                        help="Override the axial palette inside a box on the selected node")
    parser.add_argument("--axis", choices="xyz", default="x")
    parser.add_argument("--cut-mm", type=float, default=0)
    parser.add_argument("--depth", type=int, default=3)
    args = parser.parse_args()
    try:
        palette = None
        if args.palette is not None:
            palette = np.array([list(bytes.fromhex(color)) for color in args.palette], dtype=float)
        inset = None
        if args.inset is not None:
            bounds = np.array(args.inset[:6], dtype=float).reshape(2, 3)
            inset = [*bounds, list(bytes.fromhex(args.inset[6]))]
        face_labels = None
        if args.face_labels is not None:
            face_labels = json.loads(args.face_labels.read_text())
            if not isinstance(face_labels, list):
                raise ValueError("Expected a JSON array of source face labels.")
        result = measure(args.glb, args.size, args.footprint or [.2, .4], palette=palette,
                         axis=None if args.palette_only or args.face_labels is not None else "xyz".index(args.axis),
                         cut=args.cut_mm, depth=args.depth, node=args.node, show_failures=args.show_failures, inset=inset,
                         face_labels=face_labels)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
