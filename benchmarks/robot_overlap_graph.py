"""Find candidate same-color shell fusions without claiming a safe union."""

from itertools import combinations

import numpy as np

from audit_robot_clearance import volume_in
from audit_robot_pair_overlap import EPS_VOLUME
from audit_source_shell_colors import PHASES
from audit_visible_shells import visible_counts


def color_relation(a, b):
    if a is None or b is None:
        return "unknown"
    return "same_uniform_rgb" if a == b else "different_uniform_rgb"


def connected_groups(edges):
    adjacency = {}
    for a, b in edges:
        adjacency.setdefault(a, set()).add(b)
        adjacency.setdefault(b, set()).add(a)
    out = []
    remaining = set(adjacency)
    while remaining:
        group, pending = set(), [min(remaining)]
        while pending:
            node = pending.pop()
            if node in group:
                continue
            group.add(node)
            pending.extend(adjacency[node] - group)
        remaining -= group
        out.append(sorted(group))
    return sorted(out)


def uniform_color(model, ids):
    if model.face_rgb is None or any(
        np.any((ids >= span.start) & (ids < span.end)) for span in model.texture_spans
    ):
        return None
    counts = np.unique(model.face_rgb[ids], axis=0)
    return counts[0].tolist() if len(counts) == 1 else None


def source_properties(model, mesh, shell_ids, positive_keys):
    labeled = np.empty(len(mesh.faces), dtype=int)
    keys = sorted(shell_ids)
    for i, key in enumerate(keys):
        labeled[shell_ids[key]] = i
    counts = [visible_counts(mesh, labeled, len(keys), pitch=.4, phase=p)[0] for p in PHASES]
    return {key: dict(uniform_rgb=uniform_color(model, shell_ids[key]),
                      original_visible_hits=[int(c[i]) for c in counts])
            for i, key in enumerate(keys) if key in positive_keys}


def evaluate(solids, properties):
    if len(solids) > 40:
        raise ValueError("Overlap diagnostic exceeds pair budget")
    edges, unknown = [], []
    for a, b in combinations(sorted(solids), 2):
        try:
            v = volume_in(solids[a], solids[b])
        except (ValueError, RuntimeError):
            unknown.append([a, b])
            continue
        if v > EPS_VOLUME:
            edges.append(dict(pair=[a,b], overlap_mm3=round(v, 8),
                              relation=color_relation(properties[a]["uniform_rgb"], properties[b]["uniform_rgb"])))
    return dict(edges=edges, unresolved_pairs=unknown,
                overlap_components=connected_groups([e["pair"] for e in edges]),
                same_color_components=connected_groups(
                    [e["pair"] for e in edges if e["relation"] == "same_uniform_rgb"]))
