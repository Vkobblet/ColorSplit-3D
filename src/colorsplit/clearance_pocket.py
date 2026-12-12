"""Conservative proof-of-geometry for axial figurine inserts; no export changes."""

import numpy as np
from scipy.spatial import ConvexHull
import trimesh

from .engine import _bool, _intersect, _one

DIRECTIONS = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")
_EPS_VOLUME = 1e-5
_CUT_MARGIN = .015


def _frame(direction):
    i = "XYZ".index(direction[1])
    axes = np.eye(3)[:, [(i+1)%3, (i+2)%3, i]]
    if direction[0] == "-":
        axes[:,[0,2]] *= -1
    return axes


def _section(xy, gap):
    vertices = xy[ConvexHull(xy).vertices]
    # Minkowski sum with a square. The square contains the radius-gap disc,
    # including at convex corners, so every path point keeps the full gap.
    corners = gap * np.array([[-1,-1],[-1,1],[1,-1],[1,1]])
    expanded = (vertices[:,None,:]+corners[None,:,:]).reshape((-1,2))
    return expanded[ConvexHull(expanded).vertices]


def _prism(section, z0, z1, axes):
    n = len(section)
    local = np.vstack((np.c_[section,np.full(n,z0)],np.c_[section,np.full(n,z1)]))
    faces = []
    for i in range(1,n-1):
        faces.extend(((0,i+1,i),(n,n+i,n+i+1)))
    for i in range(n):
        j = (i+1)%n
        faces.extend(((i,j,j+n),(i,j+n,i+n)))
    return trimesh.Trimesh(vertices=local@axes.T,faces=faces,process=False)


def fit_pocket(base, insert, direction, *, gap=.25, removal_budget=.08):
    """Return a diagnostic result and, on pass, a non-exported host candidate."""
    if direction not in DIRECTIONS or not np.isfinite(gap) or not .1 <= gap <= .4:
        raise ValueError("Choose a signed principal axis and a gap in [0.1, 0.4] mm.")
    if not np.isfinite(removal_budget) or not 0 < removal_budget <= .20:
        raise ValueError("Removal budget must be positive and at most 20%.")
    if len(base.faces)+len(insert.faces)>160_000 or not _one(base) or not _one(insert):
        raise ValueError("A pocket trial needs two independent solids and at most 160,000 faces.")
    info = {"direction": direction,"requested_gap_mm":gap,"passed":False}
    overlap = _intersect(base,insert)
    info["original_overlap_mm3"] = overlap
    if overlap <= _EPS_VOLUME:
        return dict(info,reason="no_original_joint_overlap"),None
    axes = _frame(direction)
    v = insert.vertices@axes
    base_top = float((base.vertices@axes)[:,2].max())
    depth = float(v[:,2].min())
    travel = float(max(0.,base_top-depth)+1.+gap)
    top = float(max(base_top, v[:,2].max()) + travel + 1.)
    xy = v[:,:2]
    cut = _prism(_section(xy,gap+_CUT_MARGIN),depth-gap-_CUT_MARGIN,top,axes)
    host = _bool("difference",base,cut)
    if not _one(host):
        return dict(info,reason="host_not_single_solid_after_cut"),None
    removed = float(base.volume-host.volume)
    ratio = removed / base.volume
    info.update(removed_host_mm3=removed,removed_host_fraction=ratio,extraction_travel_mm=travel)
    if not np.isfinite(ratio) or not 0 < ratio <= removal_budget:
        return dict(info,reason="host_removal_budget_exceeded"),None
    check = _prism(_section(xy,gap),depth-gap,top,axes)
    if not (_one(check) and _one(cut)):
        return dict(info,reason="invalid_verification_envelope"),None
    # Certify the sweep at every position, not merely endpoints or samples.
    hit = _intersect(host,check)
    final = _intersect(host,insert)
    info.update(swept_gap_envelope_intersection_mm3=hit,assembled_overlap_mm3=final)
    if max(hit,final)>_EPS_VOLUME:
        return dict(info,reason="clearance_envelope_collision"),None
    return dict(info,reason="digital_pair_only",passed=True),host
