"""Measure coverage of connected, face-colored regions for one axial split."""
import numpy as np
import trimesh as tr


def audit_regions(mesh, rgb, axis, cut, colors, config, texture_faces):
    # Weld positions for adjacency only: GLB material primitives often duplicate vertices.
    vertices, index = np.unique(mesh.vertices, axis=0, return_inverse=True)
    indexed = tr.Trimesh(vertices, index[mesh.faces], process=False)
    adj = indexed.face_adjacency
    same_color = np.all(rgb[adj[:, 0]] == rgb[adj[:, 1]], axis=1)
    same = adj[same_color & (texture_faces[adj[:, 0]] == texture_faces[adj[:, 1]])]
    labels = tr.graph.connected_component_labels(same, node_count=len(rgb))

    # Area fraction on each side from similar triangles. Horizontal faces lie
    # entirely on one side. Repeated low/high coordinates need no division.
    lo, mid, hi = np.sort(mesh.triangles[:, :, axis], axis=1).T
    lower = (hi < cut).astype(float)
    left = (lo < cut) & (cut <= mid)
    right = (mid < cut) & (cut <= hi)
    lower[left] = (cut-lo[left])**2 / ((mid[left]-lo[left])*(hi[left]-lo[left]))
    lower[right] = 1 - (hi[right]-cut)**2 / ((hi[right]-lo[right])*(hi[right]-mid[right]))
    # A coplanar exterior ledge belongs to the material on its inward side.
    flat = (lo == cut) & (hi == cut)
    lower[flat] = mesh.face_normals[flat, axis] > 0
    matches = [np.linalg.norm(rgb.astype(float)-col, axis=1) <= 24 for col in colors]
    area = mesh.area_faces
    total = np.bincount(labels, weights=area)
    fraction = lower*matches[0] + (1-lower)*matches[1]
    # The caller already checked every textured footprint on both sides.
    fraction[texture_faces] = 1.
    kept = np.bincount(labels, weights=area*fraction)
    coverage = np.divide(kept, total, out=np.ones_like(total), where=total > 0)
    worst = int(coverage.argmin())
    stats = {"regions": int((total > 0).sum()), "minimum_area_fraction": float(coverage[worst])}
    if coverage[worst] + 1e-10 < config.min_agreement or coverage[worst] == 0:
        mask = labels == worst
        span = np.ptp(mesh.triangles[mask, :, axis])
        stats["lost"] = {"rgb": rgb[mask][0].tolist(), "source_faces": int(mask.sum()),
                         "area_mm2": float(total[worst]), "source_face": int(np.flatnonzero(mask)[0]),
                         "axial_span_mm": float(span), "axis": "XYZ"[axis],
                         "below_nozzle_axial_span": bool(0 < span < config.nozzle_mm)}
    # One independently locatable witness per positive-area component. Pick its
    # largest face to avoid anchoring the export check on a sliver.
    order = np.lexsort((-area, labels))
    first = order[np.r_[True, np.diff(labels[order]) != 0]]
    first = first[area[first] > 0]
    return stats, (mesh.triangles_center[first], rgb[first])
