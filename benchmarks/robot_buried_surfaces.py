"""Bound containment of open source triangles without inferring their volume."""

import numpy as np
from trimesh.proximity import signed_distance

from robot_open_shell_screen import WITNESS_MM
from robot_same_color_fusion import colored_scene, compare_scenes

LEVELS = (6, 12, 24)
MAX_FACES = 128


def surface_bound(mover, triangles):
    """Signed distance is 1-Lipschitz; subtract the lattice cover radius.

    A uniform edge subdivision into n segments gives small triangles with
    diameter <= longest edge / n, bounding distance to a sampled vertex.
    A positive lower bound certifies that face's whole continuous surface
    is in the positive-volume mover, up to numerical tolerance.
    """
    t = np.asarray(triangles, dtype=float)
    if not mover.is_volume or t.ndim != 3 or t.shape[1:] != (3,3) or not np.isfinite(t).all():
        raise ValueError("Expected finite triangles and a positive closed mover")
    if not 1 <= len(t) <= MAX_FACES:
        raise ValueError("Outside bounded audit face budget")
    edges = np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max(axis=1)
    pending = np.arange(len(t))
    evidence = []
    margins = np.full(len(t), -np.inf)
    for n in LEVELS:
        uv = np.asarray([(i,j,n-i-j) for i in range(n+1) for j in range(n+1-i)]) / n
        points = np.einsum("pi,tij->tpj", uv, t[pending]).reshape(-1,3)
        distances = np.concatenate([
            signed_distance(mover, points[i:i+2000]) for i in range(0,len(points),2000)
        ])
        if not np.isfinite(distances).all():
            raise ValueError("Nonfinite point distance")
        d = distances.reshape(len(pending),len(uv))
        lower = d.min(axis=1) - edges[pending] / n
        margins[pending] = np.maximum(margins[pending], lower)
        evidence.append(dict(divisions=n, attempted_faces=len(pending),
                             minimum_sample_distance_mm=round(float(d.min()),8),
                             maximum_cover_radius_mm=round(float((edges[pending]/n).max()),8),
                             outside_sample_points=int(np.count_nonzero(d < -WITNESS_MM))))
        pending = pending[margins[pending] <= WITNESS_MM]
        if not len(pending) or evidence[-1]["outside_sample_points"]:
            break
    return dict(triangles=len(t), certified_inside_faces=int((margins>WITNESS_MM).sum()),
                all_surfaces_inside=not len(pending), lower_margin_mm=round(float(margins.min()),8),
                evidence=evidence)


def audit_buried(model, raw, shell_ids, parts, pose_results):
    pairs = [(mover, blocker) for mover, pool in sorted(pose_results.items()) for blocker in sorted(pool)]
    bound = {blocker:dict(mover=mover, **surface_bound(parts[mover], raw.triangles[shell_ids[blocker]]))
             for mover,blocker in pairs}
    # Compare the original renderer and raw face indexing. Excluding faces in
    # a counterfactual preview never alters the imported or exported geometry.
    base = colored_scene(raw, {}, [])
    keys = sorted(bound)
    variants = []
    for group in [[key] for key in keys]+([keys] if len(keys)>1 else []):
        preview = colored_scene(raw, {key:shell_ids[key] for key in group}, [])
        variants.append(dict(excluded_shells=group, phases=compare_scenes(model, raw, base, preview)))
    return dict(surface_bounds=bound, source_preview_omission=variants)
