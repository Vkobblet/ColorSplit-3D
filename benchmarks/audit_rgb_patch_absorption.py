"""Absorb projected islands into compatible anchored color patches, without new RGB misses."""
from collections import Counter

import numpy as np

from audit_rgb_palette_patches import DEPTH_JUMP_MM, RADIUS, disk_core, main, patch_ids, patch_metrics


def absorb(labels, depth, distances, pitch):
    """Single simultaneous pass; an original patch with a core is never recolored."""
    ids = patch_ids(labels, depth)
    anchors = np.zeros(int(ids.max()) + 1, dtype=bool)
    anchors[ids[disk_core(ids, pitch, .8)]] = True
    pairs = []
    for a, b in ((np.s_[:, 1:], np.s_[:, :-1]), (np.s_[1:, :], np.s_[:-1, :])):
        i, j = ids[a], ids[b]
        okay = (i > 0) & (j > 0) & (anchors[i] != anchors[j])
        near = np.zeros_like(okay)
        near[okay] = abs(depth[a][okay] - depth[b][okay]) <= DEPTH_JUMP_MM
        src, dst = i[near], j[near]
        pairs.append(np.column_stack((np.where(anchors[src], dst, src),
                                      np.where(anchors[src], labels[a][near], labels[b][near]))))
    neighbors = np.unique(np.concatenate(pairs), axis=0)
    out = labels.copy()
    if not len(neighbors):
        return out, 0
    cells = ids.ravel()
    order = np.argsort(cells, kind="stable")
    offsets = np.r_[0, np.bincount(cells, minlength=len(anchors)).cumsum()]
    flat = distances.reshape(labels.size, -1)
    last = -1
    best, changed = {}, 0
    for donor, candidate in neighbors:
        if donor != last:
            members = order[offsets[donor]:offsets[donor+1]]
            last = donor
        distances_to_candidate = flat[members, candidate]
        if np.max(distances_to_candidate) <= RADIUS**2:
            score = int(distances_to_candidate.sum())
            if donor not in best or score < best[donor][0]:
                best[donor] = score, candidate
    for donor, (_, candidate) in best.items():
        members = order[offsets[donor]:offsets[donor+1]]
        out.flat[members] = candidate
        changed += len(members)
    return out, changed


def measure(views, palette, pitch):
    counts = Counter()
    for depth, sampled, rgb, first in views:
        counts["first_hits"] += first
        counts["uv_hits"] += len(rgb)
        if not len(rgb):
            continue
        delta = rgb[:, None].astype(np.int32) - palette[None].astype(np.int32)
        d = np.einsum("ijk,ijk->ij", delta, delta)
        closest = d.argmin(axis=1)
        nearest = d[np.arange(len(rgb)), closest]
        matched = nearest <= RADIUS**2
        labels = np.full(depth.shape, -1, dtype=int)
        labels[sampled] = np.where(matched, closest, -1)
        dense_dist = np.zeros((*depth.shape, len(palette)), dtype=np.int16)
        # Only threshold decisions and scores for in-tolerance hits are needed.
        dense_dist[sampled] = np.minimum(d, RADIUS**2 + 1)
        before = patch_metrics(labels, depth, pitch)
        out, changed = absorb(labels, depth, dense_dist, pitch)
        after = patch_metrics(out, depth, pitch)
        used = out[sampled][matched]
        selected = d[np.flatnonzero(matched), used]
        if (not np.array_equal(out >= 0, labels >= 0) or (selected > RADIUS**2).any()
                or after["no_core_80_hits"] > before["no_core_80_hits"] - changed):
            raise ValueError("absorption violated the matched vote or anchor invariant")
        counts.update(matched_hits=int(matched.sum()), recolored_hits=changed,
                      before_sq_rgb=int(nearest[matched].sum()), after_sq_rgb=int(selected.sum()))
        counts.update({"before_"+k:v for k,v in before.items()})
        counts.update({"after_"+k:v for k,v in after.items()})
    return dict(counts)


if __name__ == "__main__":
    main(measure)
