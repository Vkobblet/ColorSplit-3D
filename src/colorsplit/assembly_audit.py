"""Experimental, geometry-only straight extraction checks. Never exports models."""

from functools import lru_cache
from itertools import chain, permutations

import numpy as np

from .engine import Config, _bool, _closest, _intersect, _one, _sample

_VOLUME_EPS = 1e-5  # mm³ numerical tolerance; not mechanical clearance
_DILATION_PAD = .002  # mm: only sweep robustness, not a print-fit allowance
_SWEEP_FACE_LIMIT = 400


def _measured_overlap(first, second):
    volume = _intersect(first, second)
    if not np.isfinite(volume):
        raise ValueError("Assembly audit encountered a nonfinite overlap measurement.")
    return volume


def trim_overlaps(meshes):
    """Keep earlier solids; remove only occupied volume from later solids."""
    result = []
    for position, mesh in enumerate(meshes, 1):
        if not _one(mesh):
            raise ValueError("Overlap allocation requires independent single solids.")
        blockers = [part for part in result if _measured_overlap(mesh, part) > _VOLUME_EPS]
        if blockers:
            mesh = _bool("difference", mesh, *blockers)
            if not _one(mesh):
                raise ValueError(f"Overlap allocation removed or disconnected solid at priority position {position}.")
        result.append(mesh)
    pairs = [dict(groups=[i+1,j+1],intersection_mm3=_measured_overlap(a,b))
             for i,a in enumerate(result) for j,b in enumerate(result) if i<j]
    if any(p["intersection_mm3"] > _VOLUME_EPS for p in pairs):
        raise ValueError("Overlap allocation left a positive-volume collision.")
    return result, pairs


def _separate(bounds_a, bounds_b):
    return bool(np.any((bounds_a[1] < bounds_b[0] - _DILATION_PAD) |
                       (bounds_b[1] < bounds_a[0] - _DILATION_PAD)))


def _swept_bounds(bounds, displacement):
    end = bounds + displacement
    return np.array([np.minimum(end[0], bounds[0]), np.maximum(end[1], bounds[1])])


def _as_manifold(mesh):
    import manifold3d as md

    return md.Manifold(md.Mesh(vert_properties=np.asarray(mesh.vertices, dtype=np.float32),
                               tri_verts=np.asarray(mesh.faces, dtype=np.uint32)))


def _path_test(moving, fixed, axis, distance, envelope_at, *,
               seated_collision=None, sample_at=None, fixed_at=None):
    displacement = axis * distance
    if _separate(_swept_bounds(moving.bounds, displacement), fixed.bounds):
        return "clear_swept_bounds"
    if seated_collision is None:
        seated_collision = _measured_overlap(moving, fixed) > _VOLUME_EPS
    if seated_collision:
        return "sample_collision"
    # Check witnessed positive intersections before asking the conservative certificate.
    for fraction in (.04,.15,.35,.60,.85,1.):
        offset = displacement * fraction
        if _separate(moving.bounds + offset, fixed.bounds):
            continue
        moved = moving.copy().apply_translation(offset) if sample_at is None else sample_at(fraction)
        if _measured_overlap(moved,fixed) > _VOLUME_EPS:
            return "sample_collision"
    envelope = envelope_at()
    if envelope is not None:
        import manifold3d as md
        sf = _as_manifold(fixed) if fixed_at is None else fixed_at()
        if sf.status() == md.Error.NoError and not sf.is_empty():
            overlap = envelope ^ sf
            if overlap.status() == md.Error.NoError and overlap.is_empty():
                return "clear_swept_envelope"
            # The envelope strictly contains the true sweep. Extra envelope
            # contact does NOT prove the true translation was blocked.
            return "not_certified_envelope_contact"
    return "not_certified_complexity"


def _envelope(moving, axis, distance):
    # The Minkowski sum with a box that contains the complete translation
    # segment is a superset of every intermediate placement.
    if len(moving.faces) > _SWEEP_FACE_LIMIT:
        return None
    import manifold3d as md
    if not hasattr(md.Manifold,"minkowski_sum"):
        return None
    mm = _as_manifold(moving)
    if mm.status() != md.Error.NoError or mm.is_empty():
        return None
    vector = axis * distance
    lo = np.minimum(vector,0) - _DILATION_PAD
    hi = np.maximum(vector,0) + _DILATION_PAD
    expanded = mm.minkowski_sum(md.Manifold.cube(tuple(hi-lo)).translate(tuple(lo)))
    if expanded.status() == md.Error.NoError and not expanded.is_empty():
        return expanded
    return None


def _shape_p95(mesh, points):
    try:
        distances, _ = _closest(mesh, points)
    except (ValueError, RuntimeError):
        return None
    return float(np.quantile(distances, .95)) if np.isfinite(distances).all() else None


def _allocate(meshes, *, sources=None):
    sources = meshes if sources is None else sources
    if len(sources) != len(meshes):
        raise ValueError("Assembly allocation requires one source per solid.")
    limit = Config().max_shape_error_mm

    @lru_cache(maxsize=len(meshes))
    def source_samples(index):
        return _sample(sources[index], 1200, 1216)[0]

    indices = tuple(range(len(meshes)))
    # Bound trials; two arbitrary shapes can demand a designed joint, not
    # endless permutations of destructive subtractions.
    preferred = (
        indices,
        indices[::-1],
        tuple(sorted(indices, key=lambda i: meshes[i].volume)),
        tuple(sorted(indices, key=lambda i: -meshes[i].volume)),
    )
    tried = set()
    failures = []
    for order in chain(preferred, permutations(indices)):
        if order in tried:
            continue
        if len(tried) == 8:
            break
        tried.add(order)
        try:
            pieces, pairs = trim_overlaps([meshes[i] for i in order])
        except (ValueError,RuntimeError) as e:
            failures.append({"priority_order":[i+1 for i in order],"reason":str(e)})
            continue
        ordered = [pieces[order.index(i)] for i in indices]
        shape = []
        blocked = False
        for i, (source, piece) in enumerate(zip(sources, ordered)):
            if piece is source:
                forward = backward = 0.0
            else:
                forward = _shape_p95(piece, source_samples(i))
                backward = _shape_p95(source, _sample(piece, 1200, 4637)[0])
            shape.append({
                "group": i + 1,
                "source_to_trimmed_p95_mm": forward,
                "trimmed_to_source_p95_mm": backward,
            })
            if any(value is None or value > limit for value in (forward, backward)):
                blocked = True
        if blocked:
            failures.append({
                "priority_order": [i + 1 for i in order],
                "reason": "Post-allocation shape deviation exceeds the limit or could not be measured.",
                "shape_deviation": shape,
            })
            continue
        for pair in pairs:
            pair["groups"] = sorted(order[position - 1] + 1 for position in pair["groups"])
        pairs.sort(key=lambda pair: pair["groups"])
        return ordered, pairs, order, failures, shape
    return None, [], (), failures, []


def audit_assembly(meshes, *, sources=None):
    """Try six axial directions and look for a sequence in reverse assembly order."""
    if not 2 <= len(meshes) <= 6 or sum(len(s.faces) for s in meshes) > 160_000:
        raise ValueError("Assembly audit supports 2–6 solid candidates and at most 160,000 faces.")
    original = sum(float(m.volume) for m in meshes)
    pieces, pairs, order, failures, shape = _allocate(meshes, sources=sources)
    if pieces is None:
        return dict(allocation_failures=failures, shape_limit_mm=Config().max_shape_error_mm, certified_digital_extraction_order=None,
                    sampled_extraction_order_not_certified=None,
                    mounting_clearance_verified=False, physical_fit_verified=False)
    lo = np.min([m.bounds[0] for m in pieces],axis=0)
    hi = np.max([m.bounds[1] for m in pieces],axis=0)
    attempts = []
    checks = {}

    @lru_cache(maxsize=6)
    def fixed_manifold(index):
        return _as_manifold(pieces[index])

    for i,m in enumerate(pieces):
        for d,(label,vector) in enumerate(zip(("+X","-X","+Y","-Y","+Z","-Z"),np.repeat(np.eye(3),2,axis=0)*np.tile([[1],[-1]],(3,1)))):
            distance = float((hi-lo) @ np.abs(vector) + 1.)
            swept = _swept_bounds(m.bounds, vector * distance)
            separated = {j for j, fixed in enumerate(pieces) if j != i and _separate(swept, fixed.bounds)}

            # Only blockers without a witnessed collision need certification.
            @lru_cache(maxsize=1)
            def envelope_at():
                return _envelope(m, vector, distance)

            # The sampled placements are shared only within this direction.
            @lru_cache(maxsize=6)
            def sample_at(fraction):
                return m.copy().apply_translation((vector * distance) * fraction)

            # Allocation already verified seated overlap for every pair.
            statuses = {}
            for j, fixed in enumerate(pieces):
                if j == i:
                    continue
                if j in separated:
                    statuses[str(j + 1)] = "clear_swept_bounds"
                    continue
                try:
                    status = _path_test(
                        m, fixed, vector, distance, envelope_at,
                        seated_collision=False, sample_at=sample_at,
                        fixed_at=lambda: fixed_manifold(j),
                    )
                except (ValueError, RuntimeError):
                    status = "path_measurement_unavailable"
                statuses[str(j + 1)] = status
            evidence = dict(group=i+1,direction=label,distance_mm=distance,blockers=statuses)
            checks[i,d]=evidence
            attempts.append(evidence)

    @lru_cache(maxsize=128)  # Two checks for each subset of up to six groups.
    def plan(remaining, sampled):
        if not remaining:
            return ()
        allowed_prefixes = ("clear_", "not_certified_") if sampled else ("clear_",)
        for i in remaining:
            others = tuple(j for j in remaining if j!=i)
            for d in range(6):
                entry = checks[i,d]
                statuses = [entry["blockers"][str(j+1)] for j in others]
                if all(status.startswith(allowed_prefixes) for status in statuses):
                    continuation = plan(others,sampled)
                    if continuation is not None:
                        return ({"group":i+1,"direction":entry["direction"] if others else None},*continuation)
        return None

    certified = plan(tuple(range(len(pieces))),False)
    sampled = plan(tuple(range(len(pieces))),True)
    return dict(trimmed_pair_intersections=pairs, trimmed_volume_mm3=original-sum(p.volume for p in pieces),
                priority_order=[i+1 for i in order], allocation_failures=failures,
                shape_deviation=shape, shape_limit_mm=Config().max_shape_error_mm,
                tested_directions=attempts, certified_digital_extraction_order=certified,
                sampled_extraction_order_not_certified=sampled if certified is None else None,
                mounting_clearance_verified=False, physical_fit_verified=False)
