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
