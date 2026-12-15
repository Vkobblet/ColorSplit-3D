"""Conservative local relief and full-scene silhouette measurements for QA."""

from itertools import combinations

import numpy as np
import trimesh

from audit_repair_projection import projected_delta
from audit_robot_clearance import volume_in
from audit_robot_pair_overlap import EPS_VOLUME
from audit_source_shell_colors import PHASES
from colorsplit import engine
from colorsplit.face_sweep import boolean64


def relief_cut(body, cutter, *, budget=.05):
    if not 0. < budget < 1. or not engine._one(body):
        raise ValueError("Invalid secondary relief input or budget")
    cut = boolean64("difference", body, cutter)
    if not engine._one(cut):
        raise ValueError("Secondary relief disconnected or invalidated a shell")
    loss = float(body.volume - cut.volume)
    if loss < -EPS_VOLUME or loss > body.volume * budget:
        raise ValueError("Secondary relief exceeded the material removal budget")
    return cut, dict(removed_mm3=round(loss, 8), removed_percent=round(100.*loss/body.volume, 6))


def scene_replacement(raw, indices, bodies):
    """Replace only modified shells, keeping all other raw faces, including open ones."""
    kept = np.ones(len(raw.faces), dtype=bool)
    for ids in indices.values():
        kept[ids] = False
    unchanged = trimesh.Trimesh(raw.vertices, raw.faces[kept], process=False)
    return trimesh.util.concatenate([unchanged, *(bodies[k] for k in sorted(bodies))])


def scene_projection(raw, candidate):
    rows = []
    for phase in PHASES:
        row = projected_delta(raw, candidate, pitch=.2, phase=phase, depth_limit=.1)
        rows.append(dict(phase=phase, hits=row["source"], missing=row["missing"], added=row["extra"],
                         depth_change_over_01mm=row["common"]-row["near"],
                         largest_view_missing=max(v["missing"] for v in row["views"])))
    return rows


def overlap_deltas(before, after, altered):
    rows = []
    for a, b in combinations(sorted(before), 2):
        if a not in altered and b not in altered:
            continue
        v0, v1 = volume_in(before[a], before[b]), volume_in(after[a], after[b])
        if max(v0, v1) > EPS_VOLUME:
            rows.append(dict(pair=[a,b], before_mm3=round(v0, 8), after_mm3=round(v1, 8)))
    return rows
