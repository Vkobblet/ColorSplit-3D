"""Refine unresolved AABB overlaps without treating open surfaces as solids."""

from itertools import product

import manifold3d as md
import numpy as np
from trimesh.proximity import signed_distance

from audit_robot_clearance import bounds_touch, volume_in
from colorsplit.face_sweep import _mesh

PAD_MM = .01
WITNESS_MM = .00001
MAX_UNIQUE_VERTICES = 5000
UV = np.asarray([(i/6, j/6, (6-i-j)/6) for i in range(7) for j in range(7-i)])
CORNERS = PAD_MM * np.asarray(list(product((-1., 1.), repeat=3)))


def screen_shell(cage, triangles):
    """Separate point witnesses, enclosure separation and unresolved cases.

    A padded hull contains source triangles and any repair constrained to the
    unpadded hull; disjoint volume is evidence about that enclosure only.
    A sampled point belongs to an actual source triangle, but the cage is a
    conservative motion envelope, so its presence does not prove a collision.
    """
    tri = np.asarray(triangles, dtype=float)
    if tri.ndim != 3 or tri.shape[1:] != (3,3) or not len(tri) or not np.isfinite(tri).all():
        raise ValueError("Expected finite nonempty shell triangles")
    vertices = np.unique(tri.reshape(-1,3), axis=0)
    if len(vertices) > MAX_UNIQUE_VERTICES:
        return dict(status="budget_exceeded", triangles=len(tri))
    padded = _mesh(md.Manifold.hull_points((vertices[:,None,:]+CORNERS).reshape(-1,3)))
    if not padded.is_volume:
        raise ValueError("Padded enclosure could not be made positive")
    overlap = volume_in(cage, padded)
    candidates = np.asarray([t for t in tri if bounds_touch(cage.bounds, np.vstack((t.min(0), t.max(0))))])
    n, deepest = 0, None
    if len(candidates):
        samples = np.unique(np.einsum("pi,tij->tpj", UV, candidates).reshape(-1,3), axis=0)
        distances = np.concatenate([signed_distance(cage, samples[i:i+2000])
                                    for i in range(0,len(samples),2000)])
        if not np.isfinite(distances).all():
            raise ValueError("Nonfinite point distance")
        n = int(np.count_nonzero(distances > WITNESS_MM))
        deepest = round(float(distances.max()), 8)
    status = ("triangle_sample_in_envelope" if n else
              "separate_from_padded_hull" if overlap == 0 else
              "unresolved_hull_overlap")
    return dict(status=status, triangles=len(tri), candidate_triangles=len(candidates),
                padded_hull_overlap_mm3=round(overlap,8), witness_points=n, deepest_signed_distance_mm=deepest)


def screen_installed_pose(mover, triangles, direction, gap):
    """Check original surface samples against the unexpanded mover.

    Positive distance witnesses overlap already at a pose. Negative distance
    within the gap witnesses insufficient separation at that sample. No
    counts can prove an unsampled open surface or a continuous path clear.
    """
    if not mover.is_volume or gap <= WITNESS_MM:
        raise ValueError("Expected a positive closed mover and nonzero gap")
    axis = np.asarray(direction, dtype=float)
    if axis.shape != (3,) or not np.isclose(np.linalg.norm(axis), 1.):
        raise ValueError("Expected a unit withdrawal direction")
    points = np.unique(np.einsum("pi,tij->tpj", UV, triangles).reshape(-1,3), axis=0)
    if not len(points) or len(points) > 40000 or not np.isfinite(points).all():
        raise ValueError("Invalid or oversized source sample set")

    def traits(position):
        local = points - position * axis
        distances = np.concatenate([
            signed_distance(mover, local[i:i+2000]) for i in range(0,len(local),2000)
        ])
        if not np.isfinite(distances).all():
            raise ValueError("Nonfinite point distance")
        return dict(displacement_mm=position,
                    penetrations=int(np.count_nonzero(distances > WITNESS_MM)),
                    contact_band=int(np.count_nonzero(np.abs(distances) <= WITNESS_MM)),
                    outside_within_gap=int(np.count_nonzero(
                        (distances < -WITNESS_MM) & (distances > -gap+WITNESS_MM))),
                    max_signed_distance_mm=round(float(distances.max()), 8))

    # These stations are diagnostic, not a continuous clearance certificate.
    stations = [traits(d) for d in (0., .1, .25, .5, 1., 2., 4.)]
    return dict(sample_count=len(points), gap_mm=gap, direction=list(axis), stations=stations)
