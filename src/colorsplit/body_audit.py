"""Private/local geometry diagnostic; never emits printable parts."""

from itertools import product

import numpy as np
import trimesh

from .engine import Config, _closest, _intersect, _prepared, _sample
from .io import load_geometry_groups


_VIEW_DIRECTIONS = np.array([d for d in product((-1, 0, 1), repeat=3) if any(d)], dtype=float)
_VIEW_DIRECTIONS /= np.linalg.norm(_VIEW_DIRECTIONS, axis=1, keepdims=True)
_MAX_VISIBILITY_FACE_SAMPLES = 2_000_000
_MAX_SURFACE_FACE_SAMPLES = 4_000_000


def _clean(mesh):
    m = mesh.copy()
    m.merge_vertices(merge_tex=True, merge_norm=True)
    m.update_faces(m.unique_faces() & m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    return m


def _first_hit_samples(mesh, points):
    visible = np.zeros(len(points), dtype=bool)
    offset = np.linalg.norm(mesh.extents) + 1.0
    for direction in _VIEW_DIRECTIONS:
        pending = np.flatnonzero(~visible)
        if not len(pending):
            break
        # Bound the temporary triangle/ray pairs returned by the ray index.
        for start in range(0, len(pending), 16):
            batch = pending[start:start + 16]
            targets = points[batch]
            locations, ray_ids, _ = mesh.ray.intersects_location(
                targets - offset * direction, np.broadcast_to(direction, targets.shape),
                multiple_hits=False,
            )
            if not len(ray_ids):
                continue
            matched = np.linalg.norm(locations - targets[ray_ids], axis=1) <= 1e-5
            visible[batch[ray_ids[matched]]] = True
    return visible


def _measured_distances(mesh, points):
    try:
        distances, _ = _closest(mesh, points)
    except (ValueError, RuntimeError):
        return None
    return distances if np.isfinite(distances).all() else None


def _sample_visibility(mesh, points):
    if len(mesh.faces) * len(points) > _MAX_VISIBILITY_FACE_SAMPLES:
        return {"status": "ray_budget_exceeded"}, None
    visible = _first_hit_samples(mesh, points)
    return {
        "status": "measured",
        "directions": len(_VIEW_DIRECTIONS),
        "first_hit_samples": int(np.count_nonzero(visible)),
    }, visible


def _reverse_deviation(points, face_ids, distances, limit, *, visibility_mesh=None):
    """Summarize sampled candidate surface outside the source distance limit."""
    exceeded = np.flatnonzero(distances > limit)
    order = np.argsort(-distances[exceeded], kind="stable")
    report = {
        "threshold_mm": float(limit),
        "sample_count": len(points),
        "above_threshold_samples": len(exceeded),
        "witnesses": [
            {
                "candidate_face": int(face_ids[index]),
                "position_mm": points[index].tolist(),
                "distance_mm": float(distances[index]),
            }
            for index in exceeded[order[:8]]
        ],
    }
    if visibility_mesh is not None:
        report["visibility"], visible = _sample_visibility(visibility_mesh, points[exceeded])
        if visible is not None:
            for witness, index in zip(report["witnesses"], order[:8]):
                witness["first_hit"] = bool(visible[index])
    return report


def _triangle_areas(triangles):
    edges = triangles[:, 1:] - triangles[:, :1]
    return np.linalg.norm(np.cross(edges[:, 0], edges[:, 1]), axis=1) / 2


def _subdivide_triangles(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.concatenate([np.stack(corners, axis=1) for corners in (
        (a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca),
    )])


def _bound_reverse_area(source, triangles, limit, *, budget):
    """Bound candidate area by unsigned distance to the source surface."""
    area = _triangle_areas(triangles)
    total = area.sum()
    within = above = 0.0
    margin = 1e-5
    if np.isfinite(total) and total > 0:
        for _ in range(6):
            count = min(len(triangles), budget // 4)
            if not count:
                break
            if count < len(triangles):
                selected = np.argsort(-area, kind="stable")[:count]
                triangles, area = triangles[selected], area[selected]
            budget -= 4 * count
            centers = triangles.mean(axis=1)
            try:
                distances, center_faces = _closest(source, centers)
            except (ValueError, RuntimeError):
                break
            if not np.isfinite(distances).all():
                break
            radii = np.linalg.norm(triangles - centers[:, None], axis=2).max(axis=1)
            close = distances + radii + margin <= limit
            far = distances - radii - margin > limit
            pending = np.flatnonzero(~(close | far))
            if len(pending):
                patches = triangles[pending]
                vertices = patches.reshape(-1, 3)
                try:
                    _, faces = _closest(source, vertices)
                except (ValueError, RuntimeError):
                    break
                # Any one source triangle can bound the whole patch by convexity.
                references = np.column_stack((center_faces[pending], faces.reshape(-1, 3)))
                for reference_faces in references.T:
                    facets = np.repeat(source.triangles[reference_faces], 3, axis=0)
                    nearest = trimesh.triangles.closest_point(facets, vertices)
                    vertex_errors = np.linalg.norm(nearest - vertices, axis=1).reshape(-1, 3)
                    close[pending] |= vertex_errors.max(axis=1) + margin <= limit
            within += area[close].sum() / total
            above += area[far].sum() / total
            triangles = _subdivide_triangles(triangles[~(close | far)])
            area = _triangle_areas(triangles)
    return {"within_limit": float(within), "above_limit": float(above),
            "unresolved": float(max(0.0, 1 - within - above))}


def _solid_occupancy(mesh, points):
    """Return 1 inside, -1 outside and 0 for unresolved off-surface points."""
    result = np.zeros(len(points), dtype=np.int8)
    if not len(points) or not mesh.is_volume:
        return result
    triangles = mesh.triangles[mesh.area_faces > 0]
    batch_size = max(1, min(16, 100_000 // max(1, len(triangles))))
    for start in range(0, len(points), batch_size):
        batch = points[start:start + batch_size]
        a, b, c = np.moveaxis(triangles[None] - batch[:, None, None], 2, 0)
        la, lb, lc = (np.linalg.norm(vectors, axis=-1) for vectors in (a, b, c))
        ab = np.einsum("...i,...i->...", a, b)
        bc = np.einsum("...i,...i->...", b, c)
        ca = np.einsum("...i,...i->...", c, a)
        det = np.einsum("...i,...i->...", a, np.cross(b, c))
        denominator = la * lb * lc + ab * lc + bc * la + ca * lb
        winding = np.arctan2(det, denominator).sum(axis=1) / (2 * np.pi)
        out = result[start:start + len(batch)]
        out[np.abs(winding - 1) <= 1e-6] = 1
        out[np.abs(winding) <= 1e-6] = -1
    return result


def _bound_deviation_surface(candidate, triangles, limit, *, budget):
    """Enclose each surface patch in a ball and bound its nearest-surface distance."""
    pending = triangles
    area = _triangle_areas(triangles)
    total = area.sum()
    buried = within = outside = 0.0
    margin = 1e-5
    for depth in range(6):
        budget -= len(pending)
        if budget < 0 or not len(pending):
            break
        centers = pending.mean(axis=1)
        distances = _measured_distances(candidate, centers)
        if distances is None:
            break
        radius = np.linalg.norm(pending - centers[:, None], axis=2).max(axis=1)
        # A ball clear of the boundary lies wholly on the center's side.
        away = distances > radius + margin
        occupancy = np.zeros(len(centers), dtype=np.int8)
        occupancy[away] = _solid_occupancy(candidate, centers[away])
        covered = occupancy == 1
        close = ~covered & (distances + radius + margin <= limit)
        exposed = (occupancy == -1) & (distances - radius - margin > limit)
        buried += area[covered].sum()
        within += area[close].sum()
        outside += area[exposed].sum()
        pending = pending[~(covered | close | exposed)]
        if depth == 5 or not len(pending):
            break
        pending = _subdivide_triangles(pending)
        area = _triangle_areas(pending)
    return {"buried": float(buried / total), "within_limit": float(within / total),
            "outside_limit": float(outside / total),
            "unresolved": float(max(0., 1 - (buried + within + outside) / total))}


def _source_deviation(mesh, components, points, face_ids, distances, limit, *, check_visibility):
    outliers = distances > limit
    report = {
        "threshold_mm": limit,
        "sample_count": len(distances),
        "above_threshold_samples": int(np.count_nonzero(outliers)),
        "islands_with_deviation": 0,
        "islands": [],
    }
    visible = None
    if check_visibility:
        report["visibility"], visible = _sample_visibility(mesh, points[outliers])
    if not report["above_threshold_samples"]:
        return report

    face_count = sum(len(component) for component in components)
    anchors = np.empty(face_count, dtype=np.intp)
    for component in components:
        anchors[component] = component.min()
    sampled_anchors = anchors[face_ids]
    outlier_anchors = sampled_anchors[outliers]
    counts = np.bincount(outlier_anchors)
    affected = np.flatnonzero(counts)
    ranked = sorted(affected, key=lambda anchor: (-counts[anchor], anchor))
    report["islands_with_deviation"] = len(affected)
    report["islands"] = [
        {
            "first_clean_face": int(anchor),
            "sample_count": int(np.count_nonzero(sampled_anchors == anchor)),
            "above_threshold_samples": int(counts[anchor]),
            "max_distance_mm": float(distances[sampled_anchors == anchor].max()),
        }
        for anchor in ranked[:5]
    ]
    if visible is not None:
        for island in report["islands"]:
            island["first_hit_samples"] = int(np.count_nonzero(
                visible & (outlier_anchors == island["first_clean_face"])))
    return report


def audit(path, *, target_mm=65., repair_pitch_mm=None, check_assembly=False,
          joint=None, joint_gap=.25, joint_bands=1, joint_direction=None, check_visible_deviation=False,
          check_deviation_surface=False):
    if not np.isfinite(target_mm) or not 1 <= target_mm <= 400:
        raise ValueError("Audit size must be in [1, 400] mm.")
    if repair_pitch_mm is not None and (not np.isfinite(repair_pitch_mm) or not .25 <= repair_pitch_mm <= 2):
        raise ValueError("Audit repair pitch must be in [0.25, 2] mm.")
    if joint_direction is not None and joint is None:
        raise ValueError("--joint-direction requires --joint.")
    if joint is not None:
        from .clearance_pocket import fit_pocket_directions, validate_joint_options

        validate_joint_options(gap=joint_gap, bands=joint_bands, direction=joint_direction)
    groups, warnings = load_geometry_groups(path)
    if len(groups) > 24 or sum(len(m.faces) for m in groups) > 100_000:
        raise ValueError("Audit limit is 24 groups and 100,000 triangles.")
    joint_pair = None
    if joint is not None:
        base, insert = joint
        if base == insert or not all(1 <= group <= len(groups) for group in joint):
            raise ValueError(f"Pocket trial requires two different source-group IDs in [1, {len(groups)}].")
        joint_pair = (min(base, insert), max(base, insert))
    bounds = np.concatenate([m.bounds for m in groups])
    extent = np.ptp(bounds, axis=0)
    if max(extent) <= 0:
        raise ValueError("Audit input has zero spatial extent.")
    scale = target_mm / max(extent)
    origin = np.array([*((bounds.min(axis=0) + bounds.max(axis=0)) / 2)[:2], bounds[:, 2].min()])
    cfg = Config(repair=repair_pitch_mm is not None, repair_pitch_mm=repair_pitch_mm or .85)
    results, candidates, sources = [], {}, {}
    for idx, imported in enumerate(groups, 1):
        m = imported.copy()
        m.apply_translation(-origin)
        m.apply_scale(scale)
        m = _clean(m)
        components = (trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces)))
                      if len(m.faces) else [])
        islands = m.submesh(components, only_watertight=False, repair=False) if len(components) else []
        closed = [s for s in islands if s.is_watertight]
        counts = np.bincount(m.edges_unique_inverse) if len(m.faces) else np.array([])
        out = {
            "group": idx,
            "faces": len(imported.faces),
            "faces_after_cleanup": len(m.faces),
            "islands": len(islands),
            "watertight_islands": len(closed),
            "open_edges": int(np.count_nonzero(counts == 1)),
            "edges_with_over_two_faces": int(np.count_nonzero(counts > 2)),
            "extent_mm": m.extents.tolist() if len(m.faces) else None,
            "watertight_surface_area_fraction": (
                float(sum(s.area for s in closed) / m.area) if len(m.faces) and m.area else 0.
            ),
            "volume_method": "no_nondegenerate_faces",
        }
        if len(m.faces) >= 4:
            piece, method = _prepared(m, cfg)
            out["volume_method"] = method
            if piece is not None:
                source, face_ids = _sample(m, 1200, 1216)
                candidate, candidate_faces = _sample(piece, 1200, 4637)
                source_distances = _measured_distances(piece, source)
                candidate_distances = _measured_distances(m, candidate)
                out.update(
                    source_to_candidate_p95_mm=float(np.quantile(source_distances, .95)) if source_distances is not None else None,
                    candidate_to_source_p95_mm=float(np.quantile(candidate_distances, .95)) if candidate_distances is not None else None,
                    candidate_volume_mm3=float(piece.volume),
                    source_deviation=None,
                    candidate_deviation=(
                        _reverse_deviation(
                            candidate, candidate_faces, candidate_distances, cfg.max_shape_error_mm,
                            visibility_mesh=piece if check_visible_deviation else None,
                        )
                        if candidate_distances is not None else None
                    ),
                )
                if source_distances is not None:
                    out["source_deviation"] = _source_deviation(
                        m, components, source, face_ids, source_distances, cfg.max_shape_error_mm,
                        check_visibility=check_visible_deviation,
                    )
                if check_deviation_surface and out["source_deviation"] is not None:
                    islands_with_deviation = out["source_deviation"]["islands"]
                    if islands_with_deviation:
                        budget = min(4096, _MAX_SURFACE_FACE_SAMPLES // (
                            len(piece.faces) * len(islands_with_deviation)
                        ))
                        faces_by_anchor = {int(component.min()): component for component in components}
                        for island in islands_with_deviation:
                            faces = faces_by_anchor[island["first_clean_face"]]
                            island["surface_area_fractions"] = _bound_deviation_surface(
                                piece, m.triangles[faces], cfg.max_shape_error_mm, budget=budget,
                            )
                if check_deviation_surface and out["candidate_deviation"] is not None:
                    budget = min(16384, _MAX_SURFACE_FACE_SAMPLES // len(m.faces))
                    out["candidate_deviation"]["surface_area_fractions"] = _bound_reverse_area(
                        m, piece.triangles, cfg.max_shape_error_mm, budget=budget,
                    )
                candidates[idx] = piece
                if check_assembly or (joint_pair is not None and idx in joint_pair):
                    sources[idx] = m
        results.append(out)
    # Positional overlap only; this deliberately does not claim an insertion path.
    overlaps = []
    joint_overlap = None
    for a, first in candidates.items():
        for b, second in candidates.items():
            if b <= a:
                continue
            try:
                volume = _intersect(first, second)
            except (ValueError, RuntimeError):
                volume = None
            reported_volume = volume if volume is not None and np.isfinite(volume) else None
            overlaps.append({"groups":[a,b],"intersection_mm3":reported_volume})
            if (a, b) == joint_pair:
                joint_overlap = volume
    report = {
        "status": "diagnostic_only", "target_mm": target_mm, "repair_pitch_mm":repair_pitch_mm,
        "color_checked": False, "assembly_checked": False, "print_files_exported": False,
        "source_groups": results, "candidate_pair_intersections": overlaps, "warnings": warnings,
    }

    unavailable = {
        row["group"]: f'{row["group"]} ({row["volume_method"]})'
        for row in results if row["group"] not in candidates
    }
    if check_assembly:
        from .assembly_audit import audit_assembly
        if unavailable:
            report["assembly_diagnostic_warning"] = (
                "No single solid candidate for source groups: " + ", ".join(unavailable.values()) + "."
            )
        else:
            try:
                trial = audit_assembly(list(candidates.values()), sources=list(sources.values()))
                report["assembly_trial"] = trial
                report["assembly_checked"] = bool(trial.get("tested_directions"))
            except (ValueError,RuntimeError) as e:
                report["assembly_diagnostic_warning"] = str(e)
    if joint is not None:
        missing = [unavailable[group] for group in joint if group in unavailable]
        if missing:
            raise ValueError("No single solid candidate for joint source groups: " + ", ".join(missing) + ".")
        directions = fit_pocket_directions(
            candidates[base], candidates[insert], gap=joint_gap, bands=joint_bands,
            direction=joint_direction, original_overlap_mm3=joint_overlap,
            sources=(sources[base], sources[insert]),
        )
        report["pocket_trial"] = {
            "host_group": base, "insert_group": insert, "other_groups_checked": False,
            "surface_fidelity_checked": any("host_shape_deviation" in trial for trial in directions),
            "physically_printed": False, "directions": directions,
        }
    return report
