"""Rebuild a labeled surface overlay with shared boundary nodes (diagnostic only)."""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
import trimesh as tr

from colorsplit.engine import _one
from colorsplit.export import _positive_face_areas

_GRID = 10_000_000
_CORNERS = ((0, 0), (_GRID, 0), (0, _GRID))


def _grid_points(points):
    points = np.rint(points).astype(np.int64)
    points[(points < 0) & (points >= -2)] = 0
    diagonal = np.abs(points.sum(axis=-1) - _GRID) <= 2
    points[diagonal, 1] = _GRID - points[diagonal, 0]
    return points


def _weights(point):
    u, v = map(int, point)
    return _GRID - u - v, u, v


def _point_key(face, vertices, point):
    weights = _weights(point)
    occupied = [(int(vertex), weight) for vertex, weight in zip(vertices, weights) if weight]
    if len(occupied) == 1:
        return ("vertex", occupied[0][0])
    if len(occupied) == 2:
        first, second = sorted(occupied)
        return ("edge", first[0], second[0], second[1])
    return ("face", face, int(point[0]), int(point[1]))


def _refine_ring(vertices, ring, registry):
    points = []
    for start, end in zip(ring, np.roll(ring, -1, axis=0)):
        points.append(tuple(start))
        first, second = _weights(start), _weights(end)
        coordinates = [i for i in range(3) if first[i] or second[i]]
        if len(coordinates) != 2:
            continue
        i, j = sorted(coordinates, key=lambda i: vertices[i])
        low, high = sorted((first[j], second[j]))
        cuts = registry[int(vertices[i]), int(vertices[j])]
        for t in sorted((t for t in cuts if low < t < high), reverse=first[j] > second[j]):
            weights = [0, 0, 0]
            weights[i], weights[j] = _GRID - t, t
            points.append((weights[1], weights[2]))
    return points


def _conform(host, triangles, parents, labels, skip):
    from shapely import Polygon, constrained_delaunay_triangles, get_parts, polygonize, union_all

    fragments = defaultdict(list)
    for i, parent in enumerate(parents):
        if labels[i] >= 0 and parent not in skip:
            fragments[int(parent)].append(i)
    boundary = Polygon(_CORNERS)
    registry = defaultdict(set)
    faces = host.faces
    vertices = host.vertices
    cells = []
    for parent, face in enumerate(faces):
        a, b, c = vertices[face]
        basis = np.linalg.pinv(np.stack((b - a, c - a), axis=1))
        by_label = defaultdict(list)
        for idx in fragments[parent]:
            points = _grid_points((triangles[idx] - a) @ basis.T * _GRID)
            polygon = Polygon(points)
            if polygon.is_valid and polygon.area:
                by_label[int(labels[idx])].append(polygon)
        regions = {
            label: union_all(polygons, grid_size=1).intersection(boundary, grid_size=1)
            for label, polygons in by_label.items()
        }
        edges = [boundary.boundary, *(region.boundary for region in regions.values() if not region.is_empty)]
        graph = union_all(edges, grid_size=1)
        partitions = list(get_parts(polygonize(list(get_parts(graph)))))
        if not partitions or abs(sum(cell.area for cell in partitions) - boundary.area) > 3 * _GRID:
            raise ValueError(f"Planar graph did not cover face {parent}.")
        for polygon in partitions:
            sample = polygon.representative_point()
            if not boundary.covers(sample):
                continue
            owners = [label for label, region in regions.items() if region.covers(sample)]
            label = -1
            if len(owners) == 1 and polygon.difference(regions[owners[0]], grid_size=1).area <= 1:
                label = owners[0]
            rings = [polygon.exterior, *polygon.interiors]
            rings = [_grid_points(np.asarray(ring.coords[:-1])) for ring in rings]
            for ring in rings:
                for point in ring:
                    key = _point_key(parent, face, point)
                    if key[0] == "edge":
                        registry[key[1:3]].add(key[3])
            cells.append((parent, rings, label))

    indices = {}
    output_vertices, output_faces, output_labels, output_parents = [], [], [], []
    for parent, rings, label in cells:
        face = faces[parent]
        rings = [_refine_ring(face, ring, registry) for ring in rings]
        cell = Polygon(rings[0], rings[1:])
        if not cell.is_valid:
            raise ValueError(f"Shared edge nodes invalidated a cell on face {parent}.")
        for triangle in get_parts(constrained_delaunay_triangles(cell)):
            points = list(triangle.exterior.coords[:3])
            a, b, c = np.asarray(points)
            if (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0]):
                points[1], points[2] = points[2], points[1]
            output = []
            for point in points:
                key = _point_key(parent, face, point)
                if key not in indices:
                    indices[key] = len(output_vertices)
                    if key[0] == "vertex":
                        vertex = vertices[key[1]]
                    elif key[0] == "edge":
                        a, b = vertices[list(key[1:3])]
                        vertex = a + (b - a) * (key[3] / _GRID)
                    else:
                        vertex = (np.asarray(_weights(point)) / _GRID) @ vertices[face]
                    output_vertices.append(vertex)
                output.append(indices[key])
            output_faces.append(output)
            output_labels.append(label)
            output_parents.append(parent)
    return tr.Trimesh(output_vertices, output_faces, process=False), np.asarray(output_labels), np.asarray(output_parents)


def conform_overlay(host, triangles, parents, labels):
    """Return a closed diagnostic mesh, swatches and any original faces left uncolored.

    Each labeled fragment must be contained in the plane of its reported host
    face. Unknown and conflicting swatches remain -1. No faces are moved off
    their original host planes to repair topology.
    """
    if not _one(host) or not _positive_face_areas(host):
        raise ValueError("Expected a closed host with finite positive face areas.")
    triangles, parents, labels = map(np.asarray, (triangles, parents, labels))
    if (triangles.shape != (len(parents), 3, 3) or labels.shape != parents.shape or parents.ndim != 1
            or not np.issubdtype(parents.dtype, np.integer) or not np.issubdtype(labels.dtype, np.integer)
            or np.any((parents < 0) | (parents >= len(host.faces))) or np.any(labels < -1)
            or not np.isfinite(triangles).all()):
        raise ValueError("Invalid overlay fragment data.")
    source_faces = host.triangles[parents]
    distances = np.einsum("fvi,fi->fv", triangles - source_faces[:, :1], host.face_normals[parents])
    if np.any(np.abs(distances) > 1e-6):
        raise ValueError("Overlay fragment is outside its reported host plane.")
    mesh, colors, origins = _conform(host, triangles, parents, labels, set())
    zero = mesh.area_faces <= 0
    skipped = set()
    if zero.any():
        degenerate = np.unique(origins[zero])
        adjacent = np.isin(host.face_adjacency, degenerate).any(axis=1)
        skipped = set(degenerate) | set(host.face_adjacency[adjacent].ravel())
        mesh, colors, _ = _conform(host, triangles, parents, labels, skipped)
    if (not _one(mesh) or not _positive_face_areas(mesh)
            or not np.allclose(mesh.bounds, host.bounds, rtol=0, atol=1e-7)
            or not np.isclose(mesh.area, host.area, rtol=1e-9, atol=1e-9)
            or not np.isclose(mesh.volume, host.volume, rtol=1e-9, atol=1e-9)):
        raise ValueError("Conforming the overlay failed the solid or geometry checks.")
    return mesh, colors, np.asarray(sorted(skipped), dtype=np.intp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="NPZ with host_vertices, host_faces, triangles, parent and labels")
    parser.add_argument("output", type=Path, help="New NPZ with vertices, faces, labels and uncolored_faces")
    args = parser.parse_args()
    with np.load(args.input) as data:
        host = tr.Trimesh(data["host_vertices"], data["host_faces"], process=False)
        try:
            mesh, colors, skipped = conform_overlay(host, data["triangles"], data["parent"], data["labels"])
        except ModuleNotFoundError as error:
            if error.name != "shapely":
                raise
            parser.error("Install Shapely 2.1 or later to run this optional diagnostic.")
    with args.output.open("xb") as target:
        np.savez_compressed(target, vertices=mesh.vertices, faces=mesh.faces, labels=colors, uncolored_faces=skipped)


if __name__ == "__main__":
    main()
