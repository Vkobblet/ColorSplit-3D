"""Conservative one-cut geometry pipeline; derived from the night-study axial solver.

A watertight mesh alone is not evidence that separate pieces can be assembled.
This solver restricts itself to geometry bounded by one cutting plane, with
coaxial, straight cylindrical joints and a verified approach along that normal.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from itertools import combinations
import time

import numpy as np
from scipy import ndimage
import trimesh as tr

from .color_regions import audit_regions

ENGINE = "manifold"
OVERLAP_TOL_MM3 = 1e-4


@dataclass(frozen=True)
class Config:
    gap_mm: float = 0.25
    nozzle_mm: float = 0.4
    target_mm: float = 65
    max_colors: int = 2
    min_agreement: float = 0.95
    repair: bool = False
    samples: int = 4000
    repair_pitch_mm: float = 0.85
    cut_step_mm: float = 0.85
    max_shape_error_mm: float = 1.50
    max_cut_attempts: int = 32


@dataclass
class Part:
    mesh: tr.Trimesh
    color: tuple[int, int, int]
    name: str


@dataclass
class Result:
    report: dict
    source: tr.Trimesh
    parts: list[Part] = field(default_factory=list)
    axis: int | None = None
    region_witnesses: tuple[np.ndarray, np.ndarray] | None = None


def _validate(c: Config) -> None:
    if not (0.10 <= c.gap_mm <= 0.40 and c.nozzle_mm in (0.2, 0.4)):
        raise ValueError("Choose a gap from 0.10–0.40 mm and a 0.2 or 0.4 mm nozzle.")
    if not (15 <= c.target_mm <= 250 and 2 <= c.max_colors <= 15 and 0 <= c.min_agreement <= 1):
        raise ValueError("Unsupported size, palette limit, or agreement threshold.")
    if not (512 <= c.samples <= 20000 and 0.40 <= c.repair_pitch_mm <= 2 and
            0.30 <= c.cut_step_mm <= 3 and 0.2 <= c.max_shape_error_mm <= 5 and 1 <= c.max_cut_attempts <= 80):
        raise ValueError("Unsupported geometric sampling configuration.")


def _positive(m) -> bool:
    return isinstance(m, tr.Trimesh) and len(m.faces) > 3 and bool(m.is_volume)


def _one(m) -> bool:
    return _positive(m) and len(m.split(only_watertight=False)) == 1


def _sphere_cylinder(radius, lo, hi, xy):
    m = tr.creation.cylinder(radius=radius, height=hi-lo, sections=48)
    return m.apply_translation([*xy, (lo+hi)/2])


def _bool(op, *meshes):
    return getattr(tr.boolean, op)(list(meshes), engine=ENGINE)


def _intersect(a, b) -> float:
    if np.any(np.minimum(a.bounds[1], b.bounds[1])-np.maximum(a.bounds[0], b.bounds[0]) <= 1e-8):
        return 0.0
    return abs(float(_bool("intersection", a, b).volume))


def _normalize(mesh, size):
    m = mesh.copy()
    if not 3 < len(m.faces) <= 350000 or not np.isfinite(m.vertices).all():
        raise ValueError("Expected a finite mesh with 4–350,000 triangles.")
    limit = float(max(m.extents))
    if limit <= 0:
        raise ValueError("The model has zero spatial extent.")
    m.apply_translation(-np.array([*m.bounds.mean(axis=0)[:2], m.bounds[0, 2]]))
    return m.apply_scale(size/limit)


def _conform_boundary_edges(work, edges, face_ids, vertices):
    """Insert unmatched boundary vertices on a unique opposing edge."""
    starts, ends = work.vertices[edges].transpose(1, 0, 2)
    direction = ends - starts
    length_sq = np.sum(direction**2, axis=1)
    if np.any(length_sq == 0) or len(edges) + len(vertices) > 64:
        return None
    labels = tr.graph.connected_component_labels(work.face_adjacency, node_count=len(work.faces))
    edge_labels = labels[face_ids]
    vertex_labels = dict(zip(edges.ravel(), np.repeat(edge_labels, 2)))
    splits = {}
    for vertex in vertices:
        delta = work.vertices[vertex] - starts
        t = np.einsum("ij,ij->i", delta, direction) / length_sq
        offset = np.linalg.norm(delta - t[:, None] * direction, axis=1)
        candidates = np.flatnonzero((edge_labels != vertex_labels[vertex])
                                    & (t > 0) & (t < 1) & (offset <= 0.01))
        if len(candidates) != 1:
            return None
        edge = int(candidates[0])
        splits.setdefault(edge, []).append(float(t[edge]))

    vertices = work.vertices.tolist()
    chains = {}
    for edge, offsets in splits.items():
        chain = []
        for t in sorted(offsets):
            chain.append(len(vertices))
            vertices.append((starts[edge] + t * direction[edge]).tolist())
        chains[edge] = chain
    return _split_boundary_faces(work, vertices, edges, face_ids, chains)


def _split_boundary_faces(work, vertices, edges, face_ids, chains):
    faces = work.faces.tolist()
    pieces = {}
    for edge, interior in chains.items():
        start, end = edges[edge]
        subdivisions = pieces.setdefault(face_ids[edge], [face_ids[edge]])
        # Each untouched original side still belongs to exactly one triangle.
        face = next(i for i in subdivisions if start in faces[i] and end in faces[i])
        tip = next(index for index in faces[face] if index != start and index != end)
        chain = [start, *interior, end]
        fan = [(a, b, tip) for a, b in zip(chain, chain[1:])]
        faces[face] = fan[0]
        subdivisions.extend(range(len(faces), len(faces) + len(fan) - 1))
        faces.extend(fan[1:])
    return tr.Trimesh(vertices, faces, process=False)


def _repair_coincident_seams(work):
    """Conform coincident boundary edges, including mismatched subdivisions."""
    if len(work.faces) > 50_000:
        return None
    incidence = np.bincount(work.edges_unique_inverse)
    if np.any(incidence > 2):
        return None
    boundary = incidence[work.edges_unique_inverse] == 1
    edges = work.edges[boundary]
    if not 3 <= len(edges) <= 64:
        return None
    start_points, end_points = work.vertices[edges].transpose(1, 0, 2)
    directions = end_points - start_points
    lengths_sq = np.sum(directions**2, axis=1)
    if np.any(lengths_sq == 0):
        return None
    vertices, indices = np.unique(edges, return_inverse=True)
    starts, ends = indices.reshape(edges.shape).T
    points = work.vertices[vertices]
    delta = points[None] - start_points[:, None]
    positions = np.einsum("evj,ej->ev", delta, directions) / lengths_sq[:, None]
    rows = np.arange(len(edges))
    positions[rows, starts], positions[rows, ends] = 0., 1.
    near_line = np.linalg.norm(delta - positions[..., None] * directions[:, None], axis=2) <= 1e-8
    covers = near_line[:, starts] & near_line[:, ends]
    # Measure the shorter segment against the longer line. Extrapolating
    # the shorter segment can magnify offsets outside the shared span.
    collinear = np.where(lengths_sq[:, None] >= lengths_sq[None, :], covers, covers.T)
    chains = {}
    for edge, t in enumerate(positions):
        low, high = t[ends], t[starts]
        overlaps = np.flatnonzero(collinear[edge] & (low < high) & (low < 1) & (high > 0))
        if not len(overlaps):
            return None
        ordered = overlaps[np.argsort(low[overlaps], kind="stable")]
        if low[ordered[0]] > 0 or high[ordered[-1]] < 1:
            return None
        # Matching vertex indices require unique coverage without gaps or overlaps.
        if not np.array_equal(starts[ordered[:-1]], ends[ordered[1:]]):
            return None
        if len(ordered) > 1:
            chains[edge] = vertices[starts[ordered[:-1]]]
    if not chains:
        return None
    stitched = _split_boundary_faces(work, work.vertices, edges, work.edges_face[boundary], chains)
    return _validate_weld(stitched)


def _repair_weld_seams(work, *, conform=True):
    """Weld matching open edges across components within 0.01 mm."""
    if len(work.faces) > 50_000:
        return None
    incidence = np.bincount(work.edges_unique_inverse)
    if np.any(incidence > 2):
        return None
    boundary = incidence[work.edges_unique_inverse] == 1
    edges = work.edges[boundary]
    if not 6 <= len(edges) <= 64:
        return None
    vertices, degrees = np.unique(edges, return_counts=True)
    if np.any(degrees != 2):
        return None

    positions = work.vertices[vertices]
    distances = np.linalg.norm(positions[:, None] - positions, axis=2)
    np.fill_diagonal(distances, np.inf)
    nearby = distances <= 0.01
    counts = nearby.sum(axis=1)
    if np.any(counts > 1):
        return None
    if np.any(counts == 0):
        if not conform:
            return None
        subdivided = _conform_boundary_edges(work, edges, work.edges_face[boundary], vertices[counts == 0])
        return None if subdivided is None else _repair_weld_seams(subdivided, conform=False)
    mates = np.arange(len(work.vertices))
    partner_indices = nearby.argmax(axis=1)
    mates[vertices] = vertices[partner_indices]
    labels = tr.graph.connected_component_labels(work.face_adjacency, node_count=len(work.faces))
    by_edge = {tuple(edge): label for edge, label in zip(edges, labels[work.edges_face[boundary]])}
    for (start, end), label in by_edge.items():
        opposing = by_edge.get((mates[end], mates[start]))
        if opposing is None or opposing == label:
            return None

    stitched = work.copy()
    stitched.vertices[vertices] = (positions + positions[partner_indices]) * 0.5
    stitched.faces = np.minimum(np.arange(len(work.vertices)), mates)[work.faces]
    stitched.remove_unreferenced_vertices()
    return _validate_weld(stitched)


def _validate_weld(stitched):
    if not np.all(stitched.nondegenerate_faces() & stitched.unique_faces()) or not _one(stitched):
        return None
    try:
        validated = _bool("union", stitched, stitched)
    except (ValueError, RuntimeError):
        return None
    return validated if _one(validated) else None


def _local_planar_cap(work, max_span):
    """Close bounded convex gaps in an otherwise coplanar surface."""
    incidence = np.bincount(work.edges_unique_inverse, minlength=len(work.edges_unique))
    if np.any(incidence > 2):
        return None
    boundary = incidence[work.edges_unique_inverse] == 1
    edges = work.edges[boundary]
    if not 3 <= len(edges) <= 64:
        return None
    starts, ends = edges.T
    edge_at = {int(vertex): index for index, vertex in enumerate(starts)}
    if len(edge_at) != len(edges) or set(starts) != set(ends):
        return None
    face_ids = work.edges_face[boundary]
    remaining = set(edge_at)
    caps = []
    while remaining:
        vertex = min(remaining)
        loop = []
        while vertex in remaining:
            remaining.remove(vertex)
            edge = edge_at[vertex]
            loop.append(edge)
            vertex = int(ends[edge])
        if len(loop) < 3:
            return None
        a, b = work.vertices[edges[loop]].transpose(1, 0, 2)
        side = b - a
        if np.linalg.norm(a[:, None] - a, axis=2).max() > max_span:
            return None
        area = np.cross(a - a[0], b - a[0]).sum(axis=0)
        length = np.linalg.norm(area)
        if length < 1e-10:
            return None
        normal = area / length
        following = np.roll(side, -1, axis=0)
        turns = np.cross(side, following) @ normal
        straight = np.abs(turns) <= 1e-10
        neighbors = work.triangles[face_ids[loop]]
        if (np.any(turns < -1e-10)
                or np.any(straight & (np.einsum("ij,ij->i", side, following) <= 0))
                or np.any(np.abs((neighbors - a[:, None]) @ normal) > 1e-5)
                or np.any((np.cross(side[:, None], neighbors - a[:, None]) @ normal).min(axis=1) >= -1e-10)):
            return None
        if len(loop) > 4 or np.any(straight):
            rim = starts[loop][::-1]
            triangles = _planar_cap_triangles(work.vertices[rim])
            if triangles is None:
                return None
            caps.extend(rim[triangles])
    repaired = work.copy()
    if caps:
        repaired.faces = np.vstack((repaired.faces, caps))
    if tr.repair.fill_holes(repaired) and _one(repaired):
        return repaired
    return None


def _planar_cap_triangles(vertices):
    """Triangulate a simple planar loop in its supplied winding."""
    from manifold3d import triangulate

    points = vertices - vertices[0]
    following = np.roll(points, -1, axis=0)
    normal = np.cross(points, following).sum(axis=0)
    magnitude = np.linalg.norm(normal)
    if magnitude < 1e-10:
        return None
    normal /= magnitude
    if np.any(np.abs(points @ normal) > 1e-5):
        return None
    first_edge_length = np.linalg.norm(points[1])
    if first_edge_length <= 1e-10:
        return None
    u = points[1] / first_edge_length
    xy = points @ np.column_stack((u, np.cross(normal, u)))

    def cross(a, b):
        return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]

    # Manifold's triangulator expects a simple polygon. Reject any contact
    # between nonadjacent edges in the projected contour before calling it.
    end = np.roll(xy, -1, axis=0)
    i, j = np.triu_indices(len(xy), k=2)
    nonadjacent = (i != 0) | (j != len(xy) - 1)
    a, b, c, d = xy[i[nonadjacent]], end[i[nonadjacent]], xy[j[nonadjacent]], end[j[nonadjacent]]
    bounds_overlap = np.all(np.maximum(np.minimum(a, b), np.minimum(c, d))
                            <= np.minimum(np.maximum(a, b), np.maximum(c, d)), axis=1)
    if np.any(bounds_overlap & (cross(b-a, c-a) * cross(b-a, d-a) <= 0)
              & (cross(d-c, a-c) * cross(d-c, b-c) <= 0)):
        return None
    try:
        faces = triangulate([xy])
    except (ValueError, RuntimeError):
        return None
    if len(faces) != len(xy) - 2:
        return None
    p, q, r = xy[faces].transpose(1, 0, 2)
    areas = cross(q-p, r-p)
    if np.any(areas <= 1e-10) or not np.isclose(areas.sum(), cross(xy, end).sum()):
        return None
    return faces


def _rim_sweep_distance(rim, normal, containers, limit):
    """Intersect the allowed sweep interval with each host's supporting planes."""
    shorter = None
    margin = 1e-5
    for _, normals, offsets in containers:
        gaps = offsets - rim @ normals.T
        host_limit = limit
        if not np.any(np.all(gaps < -margin, axis=0)):
            # A numerical inset can seat a rim that grazes the host within
            # its plane tolerance. The cap still needs full interior clearance.
            if not (np.all(gaps >= -margin) and np.any(gaps <= margin)):
                continue
            host_limit = min(limit, 10 * margin)
        speed = normals @ normal
        clearance = gaps.min(axis=0) - margin
        if np.all(host_limit * speed < clearance):
            return host_limit
        if shorter is not None or np.any(clearance[speed == 0] <= 0):
            continue
        entering = speed < 0
        leaving = speed > 0
        with np.errstate(over="ignore"):
            low = np.max(clearance[entering] / speed[entering], initial=0.0)
            high = np.min(clearance[leaving] / speed[leaving], initial=host_limit)
        if low < high:
            distance = (low + high) * 0.5
            if np.all((rim + distance * normal) @ normals.T < offsets - margin):
                shorter = distance
    return shorter


def _extend_planar_rim(part, loop, containers, concave_hosts, limit):
    rim = part.vertices[loop]
    cap = _planar_cap_triangles(rim)
    if cap is None:
        return False
    origin = rim[0]
    edges = rim - origin
    normal = np.cross(edges, np.roll(edges, -1, axis=0)).sum(axis=0)
    length = np.linalg.norm(normal)
    if length <= 1e-10:
        return False
    normal /= length
    if np.any(np.abs(edges @ normal) > 1e-5) or np.any((part.vertices - origin) @ normal > 1e-5):
        return False
    distance = _rim_sweep_distance(rim, normal, containers, limit)
    if distance is not None:
        moved = rim + distance * normal
    else:
        # A thin concave host may be crossed before the sweep endpoint.
        for step in (limit, limit * 0.5):
            moved = rim + step * normal
            if any(_swept_cap_inside_host(rim, moved, cap, host) for host in concave_hosts):
                break
        else:
            return False

    # A point on a side wall is displaced from its source edge by at most
    # the sweep distance. The cap lies entirely inside one validated body.
    end = np.arange(len(part.vertices), len(part.vertices) + len(loop))
    next_rim = np.roll(loop, -1)
    next_end = np.roll(end, -1)
    sides = np.vstack((np.column_stack((loop, next_rim, next_end)),
                       np.column_stack((loop, next_end, end))))
    part.vertices = np.vstack((part.vertices, moved))
    part.faces = np.vstack((part.faces, sides, end[cap]))
    return True


def _swept_cap_inside_host(rim, moved, cap, host):
    if not (np.all(moved > host.bounds[0]) and np.all(moved < host.bounds[1])):
        return False
    try:
        if host.contains(rim).any():
            return False
    except (ValueError, RuntimeError):
        return False
    return all(_cap_inside_concave_host(triangle, host) for triangle in moved[cap])


def _cap_inside_concave_host(cap, host):
    """Certify the full cap using interior balls clear of the host surface."""
    pending = cap[None]
    max_depth = 5
    for depth in range(max_depth + 1):
        centers = pending.mean(axis=1)
        try:
            if not host.contains(centers).all():
                return False
            distances, _ = _closest(host, centers)
        except (ValueError, RuntimeError):
            return False
        if not np.isfinite(distances).all():
            return False
        radius = np.linalg.norm(pending - centers[:, None], axis=2).max(axis=1)
        uncertain = ~(distances > radius + 1e-5)
        pending = pending[uncertain]
        if not len(pending):
            return True
        # Spend one extra subdivision on a small unresolved patch only.
        # Four remaining triangles cost at most 16 more clearance checks.
        if depth == max_depth or (depth == max_depth - 1 and len(pending) > 4):
            break
        # Split only triangles whose enclosing balls lack boundary clearance.
        a, b, c = pending.transpose(1, 0, 2)
        ab, bc, ca = (a+b)*.5, (b+c)*.5, (c+a)*.5
        pending = np.concatenate([np.stack(corners, axis=1) for corners in (
            (a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca),
        )])
    return False


def _cap_triangle_is_buried(cap, containers, concave_hosts):
    return any(
        np.all(cap > bounds[0]) and np.all(cap < bounds[1])
        and np.all(cap @ normals.T < offsets - 1e-5)
        for bounds, normals, offsets in containers
    ) or any(
        np.all(cap > host.bounds[0]) and np.all(cap < host.bounds[1])
        and _cap_inside_concave_host(cap, host)
        for host in concave_hosts
    )


def _buried_interface_union(work, max_extension=0.0):
    """Join covered attachments, then retry once against the resulting solids."""
    if work.is_watertight or len(work.faces) > 50_000:
        return None
    components = work.split(only_watertight=False, repair=False)
    if len(components) > 16:
        return None

    for _ in range(2):
        batch = _buried_interface_batch(components, max_extension)
        if batch is None:
            return None
        joined, opened = batch
        if not opened:
            return joined if _one(joined) else None
        if len(joined.faces) + sum(len(part.faces) for part in opened) > 50_000:
            return None
        supports = joined.split(only_watertight=False, repair=False)
        if len(supports) + len(opened) > 16:
            return None
        components = [*supports, *opened]
    return None


def _buried_interface_batch(components, max_extension):
    """Join one batch against the same set of validated supporting bodies."""
    closed = [part for part in components if part.is_watertight]
    opened = [part for part in components if not part.is_watertight]
    if not opened or not closed or not all(_positive(part) for part in closed):
        return None
    containers = []
    concave_hosts = []
    for part in closed:
        if part.is_convex:
            normals = part.face_normals
            offsets = np.einsum("ij,ij->i", part.triangles[:, 0], normals)
            containers.append((part.bounds, normals, offsets))
        else:
            try:
                host = _bool("union", part, part)
            except (ValueError, RuntimeError):
                continue
            if _one(host):
                concave_hosts.append(host)
    if not containers and not concave_hosts:
        return None

    remaining_edges = 64
    pending = []
    for part in opened:
        incidence = np.bincount(part.edges_unique_inverse)
        boundary = part.edges[incidence[part.edges_unique_inverse] == 1]
        remaining_edges -= len(boundary)
        if (not len(boundary) or remaining_edges < 0 or np.any(incidence > 2)
                or np.any(np.unique(boundary, return_counts=True)[1] != 2)):
            return None
        successors = dict(boundary)
        if len(successors) != len(boundary) or set(successors) != set(successors.values()):
            return None
        remaining = set(successors)
        caps, unsupported = [], []
        while remaining:
            vertex = min(remaining)
            loop = []
            while vertex in remaining:
                remaining.remove(vertex)
                loop.append(vertex)
                vertex = successors[vertex]
            indices = np.asarray(loop[::-1])
            if len(indices) <= 4:
                triangles = tr.repair.triangulate_quads([indices], use_fan=False)
            else:
                faces = _planar_cap_triangles(part.vertices[indices])
                if faces is None:
                    return None
                triangles = indices[faces]
            if all(_cap_triangle_is_buried(cap, containers, concave_hosts) for cap in part.vertices[triangles]):
                caps.extend(triangles)
            else:
                unsupported.append(indices)
        if unsupported:
            bridge = len(unsupported) == 2 and not caps
            if max_extension <= 0 or (len(unsupported) != 1 and not bridge):
                pending.append(part)
                continue
            # A failed second extension must leave the original bridge
            # available for the next batch against the new supports.
            trial = part.copy() if bridge else part
            if not all(_extend_planar_rim(trial, rim, containers, concave_hosts, max_extension)
                       for rim in unsupported):
                pending.append(part)
                continue
            if bridge:
                part.vertices, part.faces = trial.vertices, trial.faces
        if caps:
            part.faces = np.vstack((part.faces, caps))
        part.fix_normals()
        if not _positive(part):
            return None

    if len(pending) == len(opened):
        # A rim can straddle a valid junction between closed supports.
        if 2 <= len(closed) <= 4:
            host = _overlapping_shell_union(tr.util.concatenate(closed))
            if host is not None:
                return _buried_interface_batch([host, *opened], max_extension)
        return None
    pending_ids = {id(part) for part in pending}
    try:
        joined = _bool("union", *(part for part in components if id(part) not in pending_ids))
    except (ValueError, RuntimeError):
        return None
    return (joined, pending) if _positive(joined) else None


def _overlapping_shell_union(work):
    """Unite up to four closed shells with connected volume overlap."""
    if not work.is_watertight or len(work.faces) > 50_000:
        return None
    components = work.split(only_watertight=False, repair=False)
    count = len(components)
    if not 2 <= count <= 4 or not all(_positive(part) for part in components):
        return None
    try:
        links = []
        for i, j in combinations(range(count), 2):
            a, b = components[i], components[j]
            overlap = _intersect(a, b)
            if overlap >= min(a.volume, b.volume) - OVERLAP_TOL_MM3:
                return None
            if overlap > OVERLAP_TOL_MM3:
                links.append((i, j))
        if len(links) < count - 1 or len(tr.graph.connected_components(links, nodes=np.arange(count))) != 1:
            return None
        if count > 2:
            for index, part in enumerate(components):
                others = components[:index] + components[index + 1:]
                exterior = _bool("difference", part, *others)
                if not _positive(exterior) or exterior.volume <= OVERLAP_TOL_MM3:
                    return None
        joined = _bool("union", *components)
    except (ValueError, RuntimeError):
        return None
    return joined if _one(joined) else None


def _voxel_volume(filled, pitch, origin):
    if np.count_nonzero(filled) < 2:
        return None
    repaired = tr.voxel.ops.matrix_to_marching_cubes(filled, pitch=pitch)
    repaired.apply_translation(origin)
    repaired.fix_normals(multibody=True)
    if _one(repaired):
        try:
            validated = _bool("union", repaired, repaired)
            if _one(validated):
                return validated
        except (ValueError, RuntimeError):
            pass
    return None


def _voxel_fill_is_closer(source, direct, closed):
    # Screen both directions with a fixed sample budget. The selected
    # surface still goes through the normal full shape and color checks.
    reverse, _ = _sample(source, 1024, 289)
    scores = []
    for candidate in (direct, closed):
        forward, _ = _sample(candidate, 1024, 288)
        try:
            distances, _ = _closest(source, forward)
            back, _ = _closest(candidate, reverse)
        except (ValueError, RuntimeError):
            return False
        if not np.isfinite(distances).all() or not np.isfinite(back).all():
            return False
        scores.append(np.round([np.percentile(distances, 95), np.percentile(back, 95)], 4))
    filled, reference = scores
    return np.all(filled <= reference) and np.any(filled < reference)


def _prepared(source, c):
    work = source.copy()
    work.merge_vertices(merge_tex=True, merge_norm=True)
    work.update_faces(work.unique_faces() & work.nondegenerate_faces())
    work.remove_unreferenced_vertices()
    work.fix_normals(multibody=True)
    if _one(work):
        # Validate with the same backend used in subsequent cuts.
        try:
            check = _bool("union", work, work)
            if _one(check):
                return check, "weld_manifold"
        except (ValueError, RuntimeError):
            pass
    if not c.repair:
        return None, "single_volume_required"
    joined = _overlapping_shell_union(work)
    if joined is not None:
        return joined, "overlapping_shell_union"
    stitched = _repair_weld_seams(work)
    if stitched is not None:
        return stitched, "paired_seam_weld"
    stitched = _repair_coincident_seams(work)
    if stitched is not None:
        return stitched, "coincident_seam_weld"
    pitch = c.repair_pitch_mm
    capped = _local_planar_cap(work, 2 * pitch)
    if capped is not None:
        try:
            validated = _bool("union", capped, capped)
            if _one(validated):
                return validated, "local_planar_cap"
        except (ValueError, RuntimeError):
            pass
    joined = _buried_interface_union(work)
    if joined is not None:
        return joined, "buried_interface_union"
    joined = _buried_interface_union(work, max_extension=min(1.0, c.max_shape_error_mm))
    if joined is not None:
        return joined, "bounded_interface_extension"
    if int(np.prod(np.ceil(work.extents/pitch)+7)) > 1_600_000:
        return None, "repair_grid_limit"
    grid = work.voxelized(pitch=pitch)
    shell = np.pad(grid.matrix, 2)
    mask = ndimage.binary_closing(shell, iterations=1)
    filled = ndimage.binary_fill_holes(mask)
    if int(filled.sum()) < 2:
        return None, "repair_empty"
    # Marching cubes is a deliberately bounded, opt-in fallback. Measure its distortion.
    origin = grid.transform[:3, 3] - 2*pitch
    closed = _voxel_volume(filled, pitch, origin)
    direct_fill = ndimage.binary_fill_holes(shell)
    if np.any(direct_fill & ~shell) and not np.array_equal(direct_fill, filled):
        direct = _voxel_volume(direct_fill, pitch, origin)
        if direct is not None and (closed is None or _voxel_fill_is_closer(source, direct, closed)):
            return direct, "voxel_fill"
    if closed is None:
        return None, "repair_not_single_solid"
    return closed, "voxel_close_fill"


def _sample(m, count, seed):
    return tr.sample.sample_surface(m, count, seed=seed)


def _closest(m, points):
    out = [tr.proximity.closest_point(m, points[i:i+192]) for i in range(0, len(points), 192)]
    return np.concatenate([r[1] for r in out]), np.concatenate([r[2] for r in out])


def _cluster(rgb, count):
    """Deterministic palette, weighted by empirically sampled exterior area."""
    u, inv, weights = np.unique(rgb.astype(np.float64), axis=0, return_inverse=True, return_counts=True)
    centers = [u[weights.argmax()]]
    for _ in range(min(count, len(u)) - 1):
        d = np.min(np.sum((u[:, None, :] - centers)**2, axis=2), axis=1)
        centers.append(u[np.argmax(d*np.sqrt(weights))])
    centers = np.asarray(centers)
    for _ in range(12):
        y = np.argmin(np.sum((u[:, None, :] - centers)**2, axis=2), axis=1)
        moved = np.array([np.average(u[y == j], weights=weights[y == j], axis=0) if np.any(y == j) else x
                          for j, x in enumerate(centers)])
        if np.max(np.abs(moved-centers)) < 0.1:
            break
        centers = moved
    pal = np.clip(np.round(centers), 0, 255).astype(np.uint8)
    y = np.argmin(np.sum((rgb.astype(float)[:, None, :] - pal)**2, axis=2), axis=1)
    return pal, y


def _box_cut(m, z, lower):
    lo, hi = m.bounds
    h0, h1 = (lo[2]-1, z) if lower else (z, hi[2]+1)
    box = tr.creation.box(extents=[*(m.extents[:2]+2), h1-h0])
    box.apply_translation([*m.bounds.mean(axis=0)[:2], (h0+h1)/2])
    return _bool("intersection", m, box)


def _anchor_candidates(m, z):
    s = m.section(plane_normal=[0,0,1], plane_origin=[0,0,z])
    if s is None:
        return []
    p = s.vertices[:, :2]
    center = p.mean(axis=0)
    lo, hi = p.min(axis=0), p.max(axis=0)
    xy = [(x,y) for x in np.linspace(lo[0],hi[0],9)[1:-1] for y in np.linspace(lo[1],hi[1],9)[1:-1]]
    return sorted([tuple(center),*xy], key=lambda q: float(np.linalg.norm(q-center)))[:50]


def _verify_insertion(base, lid, z, radius, length, xy, gap):
    """Prove rejection or bounded straight-in path; also sample actual CSG models.

    Below/above planar bases cannot intersect during opening. Only the cylindrical
    peg projects across the plane. The peg and the socket use aligned polygonal
    cylinders with the same angular grid and a positive radial gap. Verify the
    peg occupied interval as an empty cylinder in the receiver at full insertion,
    separately from the discrete checks, so a gap between samples is not a pass.
    """
    if lid.bounds[0,2] < z-1e-5:
        return None
    envelope = _sphere_cylinder(radius+gap*0.5, z, z+length, xy)
    swept_at_full = _intersect(envelope, lid)
    if swept_at_full > OVERLAP_TOL_MM3:
        return None
    offsets = np.unique(np.r_[np.linspace(0,length+gap+0.25,25), base.extents[2]+lid.extents[2]+length])
    overlap = max(_intersect(base, lid.copy().apply_translation([0,0,float(dz)])) for dz in offsets)
    if overlap > OVERLAP_TOL_MM3:
        return None
    return {"sampled_poses":int(len(offsets)), "max_overlap_mm3":round(overlap,8),
            "swept_envelope_residual_mm3":round(swept_at_full,8),
            "certification":"coaxial cylinder, plane separation, Manifold boolean and sampled trajectory",
            "approach_start_mm":round(float(offsets[-1]),4)}


def _color_boundary_planes(source, face_rgb):
    """Find a bounded set of axial planes along shared color boundaries."""
    vertices, remap = np.unique(source.vertices, axis=0, return_inverse=True)
    indexed = tr.Trimesh(vertices, remap[source.faces], process=False)
    adjacency = indexed.face_adjacency
    color_changes = np.any(face_rgb[adjacency[:,0]]!=face_rgb[adjacency[:,1]], axis=1)
    edges = vertices[indexed.face_adjacency_edges[color_changes]]
    lengths = np.linalg.norm(edges[:,1]-edges[:,0], axis=1)
    for axis in (0,1,2):
        axial = (lengths>0) & (np.abs(edges[:,1,axis]-edges[:,0,axis])<=1e-6)
        coordinates = edges[axial,:,axis].mean(axis=1)
        if not len(coordinates):
            yield []
            continue
        _, groups = np.unique(np.round(coordinates,6), return_inverse=True)
        weights = lengths[axial]
        support = np.bincount(groups, weights=weights)
        centers = np.bincount(groups, weights=weights*coordinates)/support
        ranked = np.argsort(-support, kind="stable")[:4]
        yield centers[ranked]


def _fit(work, pts, rgb, labels, pal, c, report, boundary_planes):
    candidates = []
    min_edge = 5.2
    for axis, seams in enumerate(boundary_planes):
        low, high = work.bounds[0,axis]+min_edge,work.bounds[1,axis]-min_edge
        seams = {float(z) for z in seams if low<=z<high}
        grid = set(np.arange(low,high,c.cut_step_mm))
        for z in sorted(grid | seams):
            top = pts[:,axis]>=z
            if min(top.sum(), (~top).sum()) < 0.07*len(top):
                continue
            votes = [np.bincount(labels[sel],minlength=len(pal)) for sel in (~top,top)]
            colors = tuple(int(v.argmax()) for v in votes)
            if colors[0] == colors[1]:
                continue
            vals = pal[np.where(top, colors[1], colors[0])]
            # Exact cluster agreement and absolute RGB accuracy are separate.
            agreement = float(np.mean(labels==np.where(top, colors[1], colors[0])))
            rgb_dist = np.linalg.norm(rgb.astype(float)-vals.astype(float),axis=1)
            close = float(np.mean(rgb_dist<=24))
            candidates.append((min(agreement,close), agreement, close, z in seams, axis, float(z), colors))
    candidates.sort(reverse=True)
    report["cut_candidates"] = len(candidates)
    report["best_raw_score"] = round(candidates[0][0],5) if candidates else None
    if not candidates or candidates[0][0] < c.min_agreement:
        return None,"color_threshold"
    radius, length = 1.35, 3.10
    # Envelope clearance includes a minimum wall of two nominal extrusion widths.
    for score, agreement, rgb_close, on_source_seam, axis, z, colors in candidates[:c.max_cut_attempts]:
        if score < c.min_agreement:
            break
        report["attempted_cuts"] += 1
        order = [(axis+1)%3,(axis+2)%3,axis]
        mat = np.eye(4); mat[:3,:3] = np.eye(3)[order]
        m = work.copy().apply_transform(mat)
        try:
            low,high = _box_cut(m,z,True),_box_cut(m,z,False)
            if not all(_one(p) and p.volume>16 for p in (low,high)):
                continue
            rim = radius+c.gap_mm+2*c.nozzle_mm
            for xy in _anchor_candidates(m,z):
                t1 = _sphere_cylinder(rim,z-.95,z-.01,xy)
                t2 = _sphere_cylinder(rim,z+.01,z+length+c.gap_mm+.25,xy)
                if min(_intersect(low,t1)/t1.volume,_intersect(high,t2)/t2.volume) < .999:
                    continue
                peg = _sphere_cylinder(radius,z-.75,z+length,xy)
                cavity = _sphere_cylinder(radius+c.gap_mm,z-.08,z+length+c.gap_mm,xy)
                base = _bool("union",low,peg)
                lid = _bool("difference",high,cavity)
                if not (_one(base) and _one(lid)):
                    continue
                if abs(base.volume+lid.volume-work.volume)/work.volume > .01:
                    continue
                proof = _verify_insertion(base,lid,z,radius,length,xy,c.gap_mm)
                if proof is None:
                    continue
                parts = [Part(t.copy().apply_transform(mat.T),tuple(int(x) for x in pal[col]),name)
                         for t,col,name in zip((base,lid),colors,("01-base","02-upper"))]
                report.update(agreement=round(agreement,5), rgb_within24=round(rgb_close,5), score=round(score,5),
                              insert_axis="XYZ"[axis], cut_mm=round(z,4), cut_coordinate_mm=z, cut_source="color_boundary" if on_source_seam else "grid",
                              seam="one visible planar seam; not a measured physical rating",
                              joints={"diameter_mm":2*radius,"length_mm":length,"xy_in_local_cut_frame_mm":[float(x) for x in xy],
                                      "gap_mm_each_side":c.gap_mm,"gap_mm_axial":c.gap_mm,"wall_target_mm":2*c.nozzle_mm},
                              trajectory=proof, volume_delta_percent=round(100*(base.volume+lid.volume-work.volume)/work.volume,4))
                return (parts,axis),None
        except (ValueError,RuntimeError) as e:
            report["geometry_backend_rejections"] += 1
    return None,"no_assemblable_cut"


def split(model, config: Config = Config()) -> Result:
    _validate(config)
    t = time.perf_counter()
    c = config
    orig = _normalize(model.mesh,c.target_mm)
    report = {"schema":1,"status":"refused","physical_printed":False,"actual_slicing_performed":False,
              "attempted_cuts":0,"geometry_backend_rejections":0,"strategy":"axial-two-piece",
              "threshold":c.min_agreement,"nozzle_mm":c.nozzle_mm,"target_mm":c.target_mm,
              "input_faces":len(orig.faces),"warnings":list(getattr(model,"warnings",[]) or [])}
    def finish(source, reason=None, parts=None, axis=None):
        report.update(status="refused" if reason else "accepted",reason=reason,
                      seconds_compute=round(time.perf_counter()-t,4),parts=len(parts or []))
        return Result(report,source,parts or [],axis)
    base_color_filter = getattr(model, "base_color_filter", None)
    if base_color_filter is not None:
        report["base_color_filter"] = base_color_filter
    if base_color_filter == "unsupported":
        return finish(orig,"texture_sampling_unavailable")
    if model.face_rgb is None:
        return finish(orig,"no_source_colors")
    face_rgb = np.asarray(model.face_rgb,dtype=np.uint8)
    if face_rgb.shape!=(len(orig.faces),3):
        raise ValueError("Color/face indexing mismatch.")
    work, method = _prepared(orig,c)
    fine_pitch = max(0.4, c.repair_pitch_mm * 2 / 3)
    can_refine = c.repair and fine_pitch < c.repair_pitch_mm
    topology_refinement = None
    if work is None and method == "repair_not_single_solid" and can_refine:
        finer, finer_method = _prepared(orig, replace(c, repair_pitch_mm=fine_pitch))
        topology_refinement = {
            "pitch_mm": round(fine_pitch, 6),
            "initial_method": method,
            "method": finer_method,
            "used": finer is not None,
        }
        report["voxel_refinement"] = topology_refinement
        if finer is not None:
            work, method = finer, finer_method
    report["normalization_method"] = method
    if work is None:
        return finish(orig,method)
    reverse, _ = _sample(orig, max(1024, c.samples // 2), 289)

    def measure_shape(candidate):
        points, _ = _sample(candidate, c.samples, 288)
        try:
            forward, face_ids = _closest(orig, points)
            backward, _ = _closest(candidate, reverse)
        except (ValueError, RuntimeError):
            return None
        if (not np.isfinite(forward).all() or not np.isfinite(backward).all()
                or np.any((face_ids < 0) | (face_ids >= len(orig.faces)))):
            return None
        errors = np.array([np.percentile(forward, 95), np.percentile(backward, 95)])
        return points, face_ids, forward, backward, errors

    measured = measure_shape(work)
    if measured is None:
        return finish(work, "shape_measurement_unavailable")
    pts, ix, dist, back, errors = measured
    if topology_refinement is not None:
        topology_refinement["shape_p95_mm"] = round(float(errors.max()), 4)
    elif (can_refine and method in ("voxel_close_fill", "voxel_fill")
            and errors.max() > c.max_shape_error_mm):
        finer, finer_method = _prepared(orig, replace(c, repair_pitch_mm=fine_pitch))
        refinement = {"pitch_mm": round(fine_pitch, 6), "initial_shape_p95_mm": round(float(errors.max()), 4),
                      "method": finer_method, "used": False}
        report["voxel_refinement"] = refinement
        if finer is not None:
            measured = measure_shape(finer)
            if measured is None:
                refinement["reason"] = "shape_measurement_unavailable"
            else:
                finer_errors = measured[-1]
                finer_p95 = float(finer_errors.max())
                refinement["shape_p95_mm"] = round(finer_p95, 4)
                if (finer_p95 <= c.max_shape_error_mm
                        or (np.all(finer_errors <= errors) and np.any(finer_errors < errors))):
                    work, method = finer, finer_method
                    pts, ix, dist, back, errors = measured
                    report["normalization_method"] = method
                    refinement["used"] = True
    shape_directions = {}
    shape_p95 = float(errors.max())
    for direction, distances, p95 in zip(("prepared_to_source", "source_to_prepared"), (dist, back), errors):
        shape_directions[direction] = {
            "sample_count": len(distances),
            "p95_mm": round(float(p95), 4),
            "max_mm": round(float(distances.max()), 4),
            "samples_above_limit": int(np.count_nonzero(distances > c.max_shape_error_mm)),
        }
    report.update(shape_p95_mm=round(shape_p95,4),shape_sample_max_mm=round(float(max(dist.max(),back.max())),4),
                  shape_sample_count=len(dist)+len(back),shape_limit_mm=c.max_shape_error_mm,
                  shape_directions=shape_directions,
                  volume_check="positive watertight oriented volume; not exhaustive self-intersection enumeration")
    if shape_p95 > c.max_shape_error_mm:
        return finish(work,"shape_error_threshold")
    if method in ("voxel_close_fill", "voxel_fill"):
        report["warnings"].append("Voxel repair may stair-step the surface and change small features. Check the preview.")
    rgb = face_rgb[ix]
    spans = getattr(model, "texture_spans", ())
    if spans:
        from .texture_samples import gather
        triangles = orig.triangles[ix]
        projected = tr.triangles.closest_point(triangles, pts)
        barycentric = tr.triangles.points_to_barycentric(triangles, projected)
        rgb = gather(model, ix, barycentric, {})
    pal,labels = _cluster(rgb,c.max_colors)
    report.update(palette=pal.tolist(),color_samples=len(labels),one_color_baseline=round(float(np.bincount(labels).max()/len(labels)),5),
                  color_metric="min(cluster area agreement, sampled RGB distance <=24); only two output colors",
                  sample_palette_area_fractions=(np.bincount(labels,minlength=len(pal))/len(labels)).round(5).tolist())
    if len(np.unique(labels))<2:
        return finish(work,"monochrome_source")
    if len(pal)>2:
        report["warnings"].append("This strategy emits at most two colors.")
    planes = list(_color_boundary_planes(orig, face_rgb))
    footprints = None
    if spans:
        from .texture_samples import TextureFootprints, texture_boundary_planes
        footprints = TextureFootprints(model, orig)
        texture_planes = texture_boundary_planes(model, orig, pal, footprints=footprints)
        planes = [list(face) + tex for face, tex in zip(planes, texture_planes)]
        report["texture_boundary_candidates"] = texture_planes
    fit,reason = _fit(work,pts,rgb,labels,pal,c,report,planes)
    if fit is None:
        return finish(work,reason)
    parts,axis = fit
    if getattr(model, "unchecked_texture", False):
        return finish(work,"texture_sampling_unavailable")
    if footprints is not None:
        from .texture_samples import audit_print_texture
        probe = audit_print_texture(model, orig, axis, report["cut_coordinate_mm"],
                                    np.array([p.color for p in parts]), footprints=footprints.replay())
        report["texture_probe"] = probe
        if "unavailable" in probe:
            return finish(work,"texture_sampling_unavailable")
        if "source_rgb" in probe:
            return finish(work,"source_texture_color_lost")
    texture_faces = np.zeros(len(orig.faces), dtype=bool)
    for span in spans:
        texture_faces[span.start:span.end] = True
    regions, witnesses = audit_regions(orig, face_rgb, axis, report["cut_coordinate_mm"],
                            [p.color for p in parts], c, texture_faces)
    report["source_region_coverage"] = regions
    if "lost" in regions:
        report["lost_color_region"] = regions["lost"]
        return finish(work,"source_region_color_lost")
    if report["score"] < .95:
        report["warnings"].append("Lossy output explicitly allowed; compare the source and preview before printing.")
    report["warnings"].append("Part printability is geometric only. Inspect slice and supports; test physical fit with the coupon.")
    result = finish(work,parts=parts,axis=axis)
    result.region_witnesses = witnesses
    return result
