"""Private/local geometry diagnostic; never emits printable parts."""

import numpy as np
import trimesh

from .engine import Config, _closest, _intersect, _prepared, _sample
from .io import load_geometry_groups


def _clean(mesh):
    m = mesh.copy()
    m.merge_vertices(merge_tex=True, merge_norm=True)
    m.update_faces(m.unique_faces() & m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    return m


def audit(path, *, target_mm=65., repair_pitch_mm=None, check_assembly=False, joint=None, joint_gap=.25, joint_bands=1):
    if not np.isfinite(target_mm) or not 1 <= target_mm <= 400:
        raise ValueError("Audit size must be in [1, 400] mm.")
    if repair_pitch_mm is not None and (not np.isfinite(repair_pitch_mm) or not .25 <= repair_pitch_mm <= 2):
        raise ValueError("Audit repair pitch must be in [0.25, 2] mm.")
    groups, warnings = load_geometry_groups(path)
    if len(groups) > 24 or sum(len(m.faces) for m in groups) > 100_000:
        raise ValueError("Audit limit is 24 groups and 100,000 triangles.")
    bounds = np.concatenate([m.bounds for m in groups])
    extent = np.ptp(bounds, axis=0)
    if max(extent) <= 0:
        raise ValueError("Audit input has zero spatial extent.")
    scale = target_mm / max(extent)
    origin = np.array([*((bounds.min(axis=0) + bounds.max(axis=0)) / 2)[:2], bounds[:, 2].min()])
    cfg = Config(repair=repair_pitch_mm is not None, repair_pitch_mm=repair_pitch_mm or .85)
    results, candidates = [], {}
    for idx, imported in enumerate(groups, 1):
        m = imported.copy()
        m.apply_translation(-origin)
        m.apply_scale(scale)
        m = _clean(m)
        islands = m.split(only_watertight=False, repair=False) if len(m.faces) else []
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
                source, _ = _sample(m, 1200, 1216)
                candidate, _ = _sample(piece, 1200, 4637)
                p95 = lambda target, points: float(np.quantile(_closest(target, points)[0], .95))
                out.update(source_to_candidate_p95_mm=p95(piece, source),
                           candidate_to_source_p95_mm=p95(m, candidate),
                           candidate_volume_mm3=float(piece.volume))
                candidates[idx] = piece
        results.append(out)
    # Positional overlap only; this deliberately does not claim an insertion path.
    overlaps = []
    for a, first in candidates.items():
        for b, second in candidates.items():
            if b <= a:
                continue
            try:
                volume = _intersect(first, second)
            except (ValueError, RuntimeError):
                volume = None
            overlaps.append({"groups":[a,b],"intersection_mm3":volume})
    report = {
        "status": "diagnostic_only", "target_mm": target_mm, "repair_pitch_mm":repair_pitch_mm,
        "color_checked": False, "assembly_checked": False, "print_files_exported": False,
        "source_groups": results, "candidate_pair_intersections": overlaps, "warnings": warnings,
    }

    if check_assembly:
        from .assembly_audit import audit_assembly
        if len(candidates) != len(groups):
            report["assembly_diagnostic_warning"] = "At least one source group has no single solid candidate."
        else:
            try:
                report["assembly_trial"] = audit_assembly(list(candidates.values()))
            except (ValueError,RuntimeError) as e:
                report["assembly_diagnostic_warning"] = str(e)
    if joint is not None:
        from .clearance_pocket import DIRECTIONS, fit_pocket
        base, insert = joint
        if base == insert or base not in candidates or insert not in candidates:
            raise ValueError("Pocket trial requires two different reconstructed source-group IDs.")
        report["pocket_trial"] = {
            "host_group":base, "insert_group":insert, "other_groups_checked":False,
            "surface_fidelity_checked":False, "physically_printed":False,
            "directions":[fit_pocket(candidates[base],candidates[insert],direction,gap=joint_gap,bands=joint_bands)[0]
                          for direction in DIRECTIONS],
        }
    return report
