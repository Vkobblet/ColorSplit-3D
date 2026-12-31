"""Conservative proof-of-geometry for axial figurine inserts; no export changes."""

import numpy as np
from scipy.spatial import ConvexHull, QhullError
import trimesh

from .assembly_audit import _shape_p95
from .engine import Config, _bool, _intersect, _one, _positive, _sample

DIRECTIONS = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")
_EPS_VOLUME = 1e-5
_CUT_MARGIN = .015
_DEFAULT_REMOVAL_BUDGET = .08
_OVERLAP_NOT_SUPPLIED = object()


def _frame(direction):
    i = "XYZ".index(direction[1])
    axes = np.eye(3)[:, [(i+1)%3, (i+2)%3, i]]
    if direction[0] == "-":
        axes[:,[0,2]] *= -1
    return axes


def _section(vertices, gap):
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


def _band_profiles(insert, vertices, bands):
    """Convex bounds for clipped slabs in projected vertex coordinates."""
    if bands == 1:
        xy = vertices[:, :2]
        return [(float(vertices[:, 2].min()), xy[ConvexHull(xy).vertices])]
    z = vertices[:,2]
    levels = np.linspace(z.min(),z.max(),bands+1)
    a,b = np.moveaxis(vertices[insert.edges_unique],1,0)
    az,bz = a[:,2],b[:,2]
    edge_min = np.minimum(az, bz)
    edge_max = np.maximum(az, bz)
    # No edge strictly crosses the mesh minimum or maximum. Boundary
    # vertices are included in the first and last bands below.
    empty_section = np.empty((0, 2), dtype=vertices.dtype)
    clipped = [empty_section]
    for level in levels[1:-1]:
        crossing = np.flatnonzero((edge_min < level) & (level < edge_max))
        start, end = a[crossing], b[crossing]
        fraction = (level - start[:, 2]) / (end[:, 2] - start[:, 2])
        clipped.append(start[:, :2] + fraction[:, None] * (end[:, :2] - start[:, :2]))
    clipped.append(empty_section)
    profiles = []
    for i,(lo,hi) in enumerate(zip(levels[:-1],levels[1:])):
        inside = vertices[(z>=lo)&(z<=hi),:2]
        projected = np.vstack((inside,clipped[i],clipped[i+1]))
        profiles.append((float(lo),projected[ConvexHull(projected).vertices]))
    return profiles


def _envelope(profiles, axes, top, gap):
    prisms = [_prism(_section(xy,gap),z-gap,top,axes) for z,xy in profiles]
    if len(prisms) == 1:
        return prisms[0]
    first_error = None
    try:
        envelope = _bool("union", *prisms)
    except (ValueError, RuntimeError) as error:
        first_error = error
    else:
        if _one(envelope):
            return envelope

    # Retry the same prisms without rounding their coordinates.
    from .face_sweep import boolean64

    try:
        return boolean64("union", *prisms)
    except (ValueError, RuntimeError) as retry_error:
        if first_error is not None:
            raise first_error from retry_error
        return envelope


def fit_pocket(base, insert, direction, *, gap=.25, removal_budget=_DEFAULT_REMOVAL_BUDGET,
               bands=1, nonconvex=False):
    """Return a diagnostic result and, on pass, a non-exported host candidate."""
    if direction not in DIRECTIONS:
        raise ValueError("Choose a signed principal axis and a gap in [0.1, 0.4] mm.")
    validate_joint_options(gap=gap, bands=bands)
    _validate_joint_solids(base, insert, removal_budget)
    overlap = _intersect(base, insert)
    return _fit_direction(base, insert, direction, overlap, gap, removal_budget, bands, nonconvex)


def fit_pocket_directions(base, insert, *, gap=.25, bands=1, direction=None,
                          original_overlap_mm3=_OVERLAP_NOT_SUPPLIED, sources=None):
    """Report axial trials and optionally gate pair clearance on source shape."""
    validate_joint_options(gap=gap, bands=bands, direction=direction)
    directions = DIRECTIONS if direction is None else (direction,)
    _validate_joint_solids(base, insert, _DEFAULT_REMOVAL_BUDGET)
    overlap = original_overlap_mm3
    if overlap is _OVERLAP_NOT_SUPPLIED:
        try:
            overlap = _intersect(base, insert)
        except (ValueError, RuntimeError):
            overlap = None
    trials = []
    host_samples = insert_deviation = None
    limit = Config().max_shape_error_mm
    for axis in directions:
        try:
            result, host = _fit_direction(base, insert, axis, overlap, gap, _DEFAULT_REMOVAL_BUDGET, bands, False)
        except (ValueError, RuntimeError) as error:
            reason = "pocket_hull_failed" if isinstance(error, QhullError) else "pocket_geometry_backend_failed"
            result = dict(direction=axis, envelope_mode="banded_convex", requested_gap_mm=gap,
                          envelope_bands=bands, passed=False, original_overlap_mm3=overlap,
                          reason=reason, host_removal_budget_fraction=_DEFAULT_REMOVAL_BUDGET)
        if sources is not None and result["passed"]:
            host_source, insert_source = sources
            if host_samples is None:
                host_samples = _sample(host_source, 1200, 1216)[0]
                insert_deviation = _pocket_deviation(insert_source, insert, _sample(insert_source, 1200, 1216)[0])
            host_deviation = _pocket_deviation(host_source, host, host_samples)
            distances = (*host_deviation.values(), *insert_deviation.values())
            result.update(pair_clearance_passed=True, shape_limit_mm=limit,
                          host_shape_deviation=host_deviation, insert_shape_deviation=insert_deviation)
            if any(value is None for value in distances):
                result.update(passed=False, reason="pocket_shape_measurement_unavailable")
            elif max(distances) > limit:
                result.update(passed=False, reason="pocket_shape_deviation_exceeded")
        trials.append(result)
    return trials


def _pocket_deviation(source, candidate, source_samples):
    return {
        "source_to_candidate_p95_mm": _shape_p95(candidate, source_samples),
        "candidate_to_source_p95_mm": _shape_p95(source, _sample(candidate, 1200, 4637)[0]),
    }


def validate_joint_options(*, gap, bands, direction=None):
    if direction is not None and direction not in DIRECTIONS:
        raise ValueError("Choose a signed principal axis for --joint-direction.")
    if not np.isfinite(gap) or not .1 <= gap <= .4:
        raise ValueError("Choose a signed principal axis and a gap in [0.1, 0.4] mm.")
    if type(bands) is not int or not 1 <= bands <= 8:
        raise ValueError("Choose 1–8 envelope bands.")


def _validate_joint_solids(base, insert, removal_budget):
    if not np.isfinite(removal_budget) or not 0 < removal_budget <= .20:
        raise ValueError("Removal budget must be positive and at most 20%.")
    if len(base.faces)+len(insert.faces)>160_000 or not _one(base) or not _one(insert):
        raise ValueError("A pocket trial needs two independent solids and at most 160,000 faces.")


def _fit_direction(base, insert, direction, overlap, gap, removal_budget, bands, nonconvex):
    info = dict(direction=direction, envelope_mode="face_prism" if nonconvex else "banded_convex",
                requested_gap_mm=gap, envelope_bands=bands, passed=False,
                host_removal_budget_fraction=removal_budget)
    if overlap is None:
        return dict(info, reason="original_overlap_unavailable", original_overlap_mm3=None), None
    if not np.isfinite(overlap):
        return dict(info, reason="nonfinite_overlap_measurement", original_overlap_mm3=None), None
    info["original_overlap_mm3"] = overlap
    if overlap <= _EPS_VOLUME:
        return dict(info,reason="no_original_joint_overlap"),None
    axes = _frame(direction)
    v = insert.vertices@axes
    host_depth = base.vertices[:, "XYZ".index(direction[1])]
    base_top = float(host_depth.max() if direction[0] == "+" else -host_depth.min())
    depth = float(v[:,2].min())
    travel = float(max(0.,base_top-depth)+1.+gap)
    top = float(max(base_top, v[:,2].max()) + travel + 1.)
    boolean=_bool
    if nonconvex:
        from .face_sweep import face_envelope,boolean64
        boolean=boolean64
        render=lambda g:face_envelope(insert,axes,top,g)
    else:
        profiles = _band_profiles(insert, v, bands)
        render=lambda g:_envelope(profiles,axes,top,g)
    cut = render(gap+_CUT_MARGIN)
    if not _one(cut):
        return dict(info,reason="invalid_cut_envelope"),None
    host = boolean("difference",base,cut)
    components = host.split(only_watertight=False, repair=False)
    if len(components) != 1 or not _positive(host):
        volumes = [float(component.volume) for component in components if component.is_volume]
        smallest = None
        if volumes and len(volumes) == len(components) and np.isfinite(volumes).all():
            smallest = min(volumes)
        return dict(info, reason="host_not_single_solid_after_cut",
                    host_smallest_component_mm3=smallest,
                    host_components_after_cut=len(components),
                    host_watertight_after_cut=bool(host.is_watertight)), None
    base_volume = float(base.volume)
    removed = base_volume - float(host.volume)
    ratio = removed / base_volume
    if not (np.isfinite(removed) and np.isfinite(ratio)):
        return dict(info, reason="nonfinite_host_removal",
                    removed_host_mm3=None, removed_host_fraction=None, extraction_travel_mm=travel), None
    info.update(removed_host_mm3=removed, removed_host_fraction=ratio, extraction_travel_mm=travel)
    if not 0 < ratio <= removal_budget:
        return dict(info,reason="host_removal_budget_exceeded"),None
    check = render(gap)
    if not _one(check):
        return dict(info,reason="invalid_verification_envelope"),None
    # Certify the sweep at every position, not merely endpoints or samples.
    if nonconvex:
        hit=abs(float(boolean("intersection",host,check).volume))
        final=abs(float(boolean("intersection",host,insert).volume))
    else:
        hit = _intersect(host,check)
        final = _intersect(host,insert)
    swept_finite, seated_finite = np.isfinite(hit), np.isfinite(final)
    info.update(swept_gap_envelope_intersection_mm3=hit if swept_finite else None,
                assembled_overlap_mm3=final if seated_finite else None)
    if not (swept_finite and seated_finite):
        return dict(info, reason="nonfinite_overlap_measurement"), None
    if max(hit,final)>_EPS_VOLUME:
        return dict(info,reason="clearance_envelope_collision"),None
    return dict(info,reason="digital_pair_only",passed=True),host
