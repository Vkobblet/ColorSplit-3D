"""Audit exposed first hits and ownership changes without inventing post-cut colors."""

import numpy as np
import trimesh

from audit_source_shell_colors import PHASES
from audit_source_uv_variation import _phase_grid
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.face_sweep import boolean64
from colorsplit.visible_color import _raster


def tagged_scene(raw, shell_ids, parts, replacements, group_members):
    keep = np.ones(len(raw.faces), dtype=bool)
    ordered = sorted(replacements)
    original_owner = np.empty(len(raw.faces), dtype="<U64")
    for key, ids in shell_ids.items():
        original_owner[ids] = key
    for key in ordered:
        for member in group_members.get(key, (key,)):
            keep[shell_ids[member]] = False
    kept = trimesh.Trimesh(raw.vertices, raw.faces[keep], process=False)
    # Keep variable length group fingerprints intact across both scene
    # renders, rather than truncating unions to 64 characters.
    labels = original_owner[keep].astype(object).tolist()
    meshes = [kept]
    for key in ordered:
        meshes.append(parts[key])
        labels.extend([key] * len(parts[key].faces))
    return trimesh.util.concatenate(meshes), np.asarray(labels, dtype=object)


def assess(raw, original, changed, overlap, pair, *, pitch=.4, depth_summary=False):
    a_mesh, a_tags = original
    b_mesh, b_tags = changed
    rows = []
    eps = 1e-5
    for phase in PHASES:
        totals = dict(source_hits=0, endpoint_hits=[0] * len(pair), exterior_overlap_hits=0,
                      silhouette_changes=0, depth_changes=0, same_depth_owner_changes=0)
        depth_delta = []
        for direction in DIRECTIONS:
            frame = _frame(direction)
            grid = _phase_grid(raw, frame, pitch, phase)
            a, za, _ = _raster(a_mesh, frame, pitch, grid=grid)
            b, zb, _ = _raster(b_mesh, frame, pitch, grid=grid)
            o, zo, _ = _raster(overlap, frame, pitch, grid=grid)
            occupied = a >= 0
            both = occupied & (b >= 0)
            delta = np.abs(za[both]-zb[both])
            matched = delta <= eps
            if depth_summary:
                depth_delta.append(delta[~matched])
            exposed = occupied & (o >= 0)
            totals["exterior_overlap_hits"] += int(np.count_nonzero(
                np.abs(za[exposed]-zo[exposed]) <= eps))
            totals["source_hits"] += int(occupied.sum())
            for i, key in enumerate(pair):
                totals["endpoint_hits"][i] += int(np.count_nonzero(a_tags[a[occupied]] == key))
            totals["silhouette_changes"] += int(np.count_nonzero(occupied != (b >= 0)))
            totals["depth_changes"] += int(np.count_nonzero(~matched))
            totals["same_depth_owner_changes"] += int(np.count_nonzero(
                matched & (a_tags[a[both]] != b_tags[b[both]])))
        if depth_summary:
            d = np.concatenate(depth_delta)
            totals["absolute_depth_mm"] = dict(
                max=round(float(d.max()),8) if len(d) else 0.,
                p95_changed=round(float(np.percentile(d,95)),8) if len(d) else 0.,
                over_point10=int(np.count_nonzero(d>.10)),
                over_point25=int(np.count_nonzero(d>.25)))
        rows.append(dict(phase=phase, **totals))
    return rows


def audit_residuals(raw, shell_ids, parts, output_keys, groups, remaining):
    from audit_robot_clearance import volume_in

    members = {g["merged"]: g["shells"] for g in groups}
    before = tagged_scene(raw, shell_ids, parts, output_keys, members)
    rows = []
    for edge in sorted(remaining["edges"], key=lambda e: (-e["overlap_mm3"], e["pair"]))[:2]:
        pair = edge["pair"]
        volumes = [float(parts[k].volume) for k in pair]
        overlap = boolean64("intersection", *(parts[k] for k in pair))
        variants = []
        for j in range(2):
            cut, keep = pair[j], pair[1-j]
            body = boolean64("difference", parts[cut], parts[keep])
            if not engine._one(body):
                variants.append(dict(trimmed=cut, status="disconnected_or_invalid"))
                continue
            after = dict(parts)
            after[cut] = body
            preview = tagged_scene(raw, shell_ids, after, output_keys | {cut}, members)
            variants.append(dict(trimmed=cut, status="diagnostic_only",
                                 residual_overlap_mm3=round(volume_in(body, parts[keep]),8),
                                 removed_pct=round(100.*(volumes[j]-body.volume)/volumes[j], 5),
                                 appearance=assess(raw, before, preview, overlap, pair)))
        rows.append(dict(**edge, original_volumes_mm3=[round(v,8) for v in volumes],
                         variants=variants))
    return rows
