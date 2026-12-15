"""QA-only Boolean fusion and appearance audit for strictly uniform RGB shells."""

import numpy as np
import trimesh

from audit_source_shell_colors import PHASES
from audit_source_uv_variation import _phase_grid
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.face_sweep import boolean64
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster


def fuse_group(parts, properties, group):
    """Refuse mixed or unknown colors and invalid or disconnected unions."""
    colors = [properties[k]["uniform_rgb"] for k in group]
    if len(group) < 2 or colors[0] is None or any(c != colors[0] for c in colors):
        raise ValueError("Fusion requires a verified uniform shared RGB")
    candidate = boolean64("union", *(parts[k] for k in group))
    if not engine._one(candidate):
        raise ValueError("Fusion did not return one connected positive solid")
    return candidate, colors[0]


def colored_scene(raw, remove_ids, added):
    kept = np.ones(len(raw.faces), dtype=bool)
    for indices in remove_ids.values():
        kept[indices] = False
    unchanged = trimesh.Trimesh(raw.vertices, raw.faces[kept], process=False)
    meshes = [b for b, _ in added]
    raw_indices = np.flatnonzero(kept)
    # Only the moved/rebuilt faces receive a new constant RGB; all remaining
    # raw faces retain the original face indices and corner weights.
    palette = (np.concatenate([np.tile(c, (len(b.faces), 1)) for b, c in added]).astype(np.uint8)
               if added else np.empty((0, 3), dtype=np.uint8))
    return trimesh.util.concatenate([unchanged, *meshes]), raw_indices, palette


def sample_scene_color(model, scene, ids, bary, cache):
    _, raw_indices, palette = scene
    raw = ids < len(raw_indices)
    out = np.empty((len(ids), 3), dtype=np.uint8)
    if raw.any():
        out[raw] = gather(model, raw_indices[ids[raw]], bary[raw], cache)
    out[~raw] = palette[ids[~raw] - len(raw_indices)]
    return out


def compare_scenes(model, raw, before, after):
    cache = {}
    rows = []
    for phase in PHASES:
        totals = dict(source_hits=0, silhouette_changes=0, depth_changes=0, rgb_changes=0)
        for direction in DIRECTIONS:
            frame = _frame(direction)
            grid = _phase_grid(raw, frame, .2, phase)
            a, za, _, wa = _raster(before[0], frame, .2, grid=grid, corner_weights=True)
            b, zb, _, wb = _raster(after[0], frame, .2, grid=grid, corner_weights=True)
            common = (a >= 0) & (b >= 0)
            ca = sample_scene_color(model, before, a[common], wa[common], cache)
            cb = sample_scene_color(model, after, b[common], wb[common], cache)
            totals["source_hits"] += int((a >= 0).sum())
            totals["silhouette_changes"] += int(np.count_nonzero((a >= 0) != (b >= 0)))
            totals["depth_changes"] += int(np.count_nonzero(np.abs(za[common]-zb[common]) > .00001))
            totals["rgb_changes"] += int(np.count_nonzero(np.any(ca != cb, axis=1)))
        rows.append(dict(phase=phase, **totals))
    return rows


def audit_fusion(model, raw, trial, props, graph, shell_ids, altered, movers, envelopes, unresolved, *, residual_audit=False, shared_host=False,
                 open_shell_screen=False):
    from audit_robot_clearance import validate_envelope
    from robot_overlap_graph import evaluate

    after = dict(trial)
    new_props = dict(props)
    groups = []
    before_replacement = set(altered)
    for group in graph["same_color_components"]:
        if set(group) & movers:
            raise ValueError("Scoped fusion must not change either moving foot")
        merged, color = fuse_group(trial, props, group)
        before_replacement.update(group)
        key = "+".join(group)
        for k in group:
            del after[k]
            del new_props[k]
        after[key] = merged
        new_props[key] = dict(uniform_rgb=color)
        groups.append(dict(shells=group, merged=key, volume_mm3=round(float(merged.volume), 8)))
    def label(parts, props, keys):
        result = []
        for k in sorted(keys):
            rgb = props[k]["uniform_rgb"]
            if rgb is None:
                raise ValueError("Appearance audit cannot infer painted colors for rebuilt faces")
            result.append((parts[k], rgb))
        return result

    # Use the same raw face order in both previews, retaining texture mapping.
    removed = {key: shell_ids[key] for key in before_replacement}
    base = colored_scene(raw, removed, label(trial, props, before_replacement))
    output_keys = (before_replacement & set(after)) | {g["merged"] for g in groups}
    fused = colored_scene(raw, removed, label(after, new_props, output_keys))
    remaining = evaluate(after, new_props)
    result = dict(groups=groups, appearance=compare_scenes(model, raw, base, fused),
                shells_before=len(trial), shells_after=len(after),
                feet={moving: validate_envelope(envelopes[moving], {k: v for k,v in after.items()
                                                                  if k != moving}, unresolved)
                      for moving in sorted(movers)},
                remaining=remaining)
    if residual_audit:
        from robot_residual_provenance import audit_residuals
        result["residual_audit"] = audit_residuals(raw, shell_ids, after, output_keys, groups, remaining)
    if shared_host:
        from robot_shared_host import audit_shared_host
        result["shared_host"] = audit_shared_host(model, raw, shell_ids, after, output_keys, groups,
                                                  remaining, new_props, envelopes, unresolved, graph["gap_mm"],
                                                  screen_open=open_shell_screen)
    return result
