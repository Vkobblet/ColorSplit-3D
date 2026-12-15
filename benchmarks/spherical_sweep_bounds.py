"""Inscribed and circumscribed bounds on a round clearance for an axial sweep."""

import manifold3d as md
import numpy as np
import trimesh

from colorsplit.face_sweep import _mesh


def ball_bounds(radius):
    """The convex hulls of these two vertex lists bracket the radius ball."""
    if not np.isfinite(radius) or radius <= 0.:
        raise ValueError("Expected a finite positive radius")
    sphere = trimesh.creation.icosphere(subdivisions=1, radius=1.)
    circumradius = float(np.linalg.norm(sphere.vertices, axis=1).max())
    inradius = float(np.einsum("ij,ij->i", sphere.face_normals, sphere.triangles[:, 0]).min())
    if not sphere.is_convex or not 0. < inradius <= circumradius:
        raise ValueError("Expected a centered convex polyhedron")
    return (sphere.vertices * (radius / circumradius) * (1.-1e-9),
            sphere.vertices * (radius / inradius) * (1.+1e-9))


def poly_envelope(moving, frame, top, buffer):
    """Continuous sweep, dilated by a convex polyhedron in local coordinates."""
    if not moving.is_volume:
        raise ValueError("Expected a closed moving solid")
    v = moving.vertices @ frame
    if not np.isfinite(top) or top <= v[:, 2].max():
        raise ValueError("Sweep top must cover the moving solid")
    tris = v[moving.faces]
    signed = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])[:, 2]
    selected = tris[signed < 0.]
    if not 1 <= len(selected) <= 1200:
        raise ValueError("Sweep outside face budget")
    prisms = []
    for tri in selected:
        upper = tri.copy()
        upper[:, 2] = top
        base = np.vstack((tri, upper))
        expanded = (base[:, None, :] + buffer[None, :, :]).reshape(-1, 3) @ frame.T
        prism = md.Manifold.hull_points(expanded)
        if prism.status() != md.Error.NoError or prism.is_empty():
            raise ValueError("Invalid polyhedral sweep prism")
        prisms.append(prism)
    result = _mesh(md.Manifold.batch_boolean(prisms, md.OpType.Add))
    if not result.is_volume:
        raise ValueError("Invalid polyhedral envelope")
    return result


def compare_round(moving, frame, top, gap, neighbors, unresolved):
    from audit_robot_clearance import validate_envelope
    inner, outer = ball_bounds(gap)
    lower = validate_envelope(poly_envelope(moving, frame, top, inner), neighbors, {})
    upper = validate_envelope(poly_envelope(moving, frame, top, outer), neighbors, unresolved)
    if lower["status"] == "blocked" and upper["status"] == "clear_in_model":
        raise ValueError("Contradictory numerical envelope results")
    verdict = ("insufficient_clearance" if lower["status"] == "blocked" else
               "verified_to_tolerance" if upper["status"] == "clear_in_model" else
               "indeterminate")
    return dict(verdict=verdict, inscribed=lower, circumscribed=upper)


def pose_pieces(moving, buffer):
    """Cover the expanded solid by the solid and a buffer around each face.

    The buffer is convex and contains zero. For any point outside the moving
    solid in its Minkowski sum, the segment from its unbuffered preimage
    crosses the boundary. The remainder is still in the convex buffer.
    Avoid the convex hull of the entire part, which fills genuine cavities.
    """
    if not moving.is_volume or not 1 <= len(moving.faces) <= 1200:
        raise ValueError("Pose clearance expects a bounded closed solid")
    yield moving
    for tri in moving.triangles:
        expanded = (tri[:, None, :] + buffer[None, :, :]).reshape(-1, 3)
        piece = _mesh(md.Manifold.hull_points(expanded))
        if not piece.is_volume:
            raise ValueError("Invalid polyhedral face buffer")
        yield piece


def compare_pose(moving, radius, neighbors, unresolved):
    """First-pose clearance only; any tested path must include this pose."""
    from audit_robot_clearance import bounds_touch, volume_in
    from audit_robot_pair_overlap import EPS_VOLUME

    def audit(buffer, open_neighbors):
        broad = np.stack((moving.bounds[0] + buffer.min(axis=0),
                          moving.bounds[1] + buffer.max(axis=0)))
        closed = {k: m for k, m in sorted(neighbors.items()) if bounds_touch(broad, m.bounds)}
        uncertain = {k for k, b in open_neighbors.items() if bounds_touch(broad, b)}
        hits = {}
        # Individual-piece intersections are witnesses, not additive. Summing
        # would double-count and could falsely grow the reported overlap.
        for piece in pose_pieces(moving, buffer):
            for key, body in closed.items():
                try:
                    volume = volume_in(piece, body)
                except (ValueError, RuntimeError):
                    uncertain.add(key)
                    continue
                hits[key] = max(hits.get(key, 0.), volume)
        blockers = [dict(key=k, maximum_piece_mm3=round(vol, 8))
                    for k, vol in sorted(hits.items()) if vol > EPS_VOLUME]
        return dict(blockers=blockers, unresolved=sorted(uncertain))

    inner, outer = ball_bounds(radius)
    lower = audit(inner, {})
    upper = audit(outer, unresolved)
    if lower["blockers"] and not upper["blockers"] and not upper["unresolved"]:
        raise ValueError("Contradictory numerical pose bounds")
    checked_clear = (not upper["blockers"] and not upper["unresolved"])
    return dict(radius_mm=radius, inscribed=lower, circumscribed=upper,
                verdict=("insufficient_clearance" if lower["blockers"] else
                         "no_witness_at_pose" if checked_clear else "indeterminate"))
