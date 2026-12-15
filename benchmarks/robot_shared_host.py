"""QA-only shared-host trim and conservative directional clearance screen."""

from itertools import product

import numpy as np

from audit_robot_clearance import validate_envelope
from colorsplit import engine
from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.face_sweep import boolean64, face_envelope
from robot_overlap_graph import evaluate
from robot_residual_provenance import assess, tagged_scene

LOSS_LIMIT_PCT = 10.


def shared_top_two(edges):
    first, second = sorted(edges, key=lambda e: (-e["overlap_mm3"], e["pair"]))[:2]
    common = set(first["pair"]) & set(second["pair"])
    if len(common) != 1:
        raise ValueError("Largest two distinct overlap edges do not share one host")
    host = common.pop()
    return host, sorted((set(first["pair"]) | set(second["pair"])) - {host})


def trim(host, cutters):
    # Assemble the union before subtracting so overlapping cutter volume is counted once.
    common = boolean64("union", *cutters)
    kept = boolean64("difference", host, common)
    if not engine._one(kept):
        return None, dict(status="invalid_or_disconnected")
    loss = 100. * (host.volume - kept.volume) / host.volume
    if not np.isfinite(loss) or loss < -1e-5:
        raise ValueError("Invalid host material loss for a subtraction")
    row = dict(status="over_loss_limit" if loss > LOSS_LIMIT_PCT else "connected",
               removed_pct=round(float(loss), 5))
    return (kept if row["status"] == "connected" else None), row


def directions(raw, shell, others, unresolved, gap):
    candidates = []
    for direction in DIRECTIONS:
        frame = _frame(direction)
        axis = frame[:, 2]
        top = float(np.max(raw.vertices @ axis) + np.ptp(shell.vertices @ axis) + 1.)
        cage = None
        try:
            cage = face_envelope(shell, frame, top, gap)
            evidence = validate_envelope(cage, others, unresolved)
            cutter = face_envelope(shell, frame, top, gap+.015) if evidence["status"] == "clear_in_model" else None
        except (ValueError, RuntimeError):
            evidence = dict(status="invalid_envelope")
            cutter = None
        candidates.append((dict(direction=direction, **evidence), cage, cutter))
    return candidates


def audit_shared_host(model, raw, shell_ids, parts, output_keys, groups, remaining,
                      properties, feet, unresolved, gap, *, screen_open=False):
    host, inserts = shared_top_two(remaining["edges"])
    members = {g["merged"]: g["shells"] for g in groups}
    before = tagged_scene(raw, shell_ids, parts, output_keys, members)
    removed_original = boolean64("intersection", parts[host],
                                 boolean64("union", *(parts[k] for k in inserts)))

    def compare(body, removal):
        after = dict(parts)
        after[host] = body
        preview = tagged_scene(raw, shell_ids, after, output_keys | {host}, members)
        return dict(appearance=assess(raw, before, preview, removal, [host, *inserts]),
                    remaining=evaluate(after, properties),
                    feet={key:validate_envelope(cage, {k:v for k,v in after.items() if k != key}, unresolved)
                          for key,cage in sorted(feet.items())})

    stationary, static_row = trim(parts[host], [parts[k] for k in inserts])
    if stationary is not None:
        static_row.update(compare(stationary, removed_original))

    screen = [directions(raw, parts[k], {n: b for n,b in parts.items() if n not in (k, host)},
                         unresolved, gap) for k in inserts]
    open_results = {}
    if screen_open:
        from robot_open_shell_screen import screen_shell
        for key, candidates in zip(inserts, screen, strict=True):
            open_results[key] = {row["direction"]: {
                blocker: screen_shell(cage, raw.triangles[shell_ids[blocker]])
                for blocker in row["unresolved_neighbors"]
            } for row, cage, _ in candidates if cage is not None and row["status"] == "unknown"}
    pose_results = {}
    if screen_open:
        from robot_open_shell_screen import screen_installed_pose
        for key in inserts:
            # -Y had the smallest confirmed open-shell obstacle set for both
            # inserts in the pinned input. Keep all other path states intact.
            for blocker, row in open_results[key].get("-Y", {}).items():
                if row["status"] == "triangle_sample_in_envelope":
                    pose_results.setdefault(key, {})[blocker] = screen_installed_pose(
                        parts[key], raw.triangles[shell_ids[blocker]], [0., -1., 0.], gap)
    buried_surfaces = {}
    if pose_results:
        from robot_buried_surfaces import audit_buried
        buried_surfaces = audit_buried(model, raw, shell_ids, parts, pose_results)
    owned_motion = None
    round_motion = None
    oblique_motion = None
    if buried_surfaces:
        from robot_owned_shell_motion import audit_owned_motion
        owned_motion = audit_owned_motion(raw, shell_ids, parts, output_keys, groups, properties,
                                          feet, unresolved, host, inserts, gap, buried_surfaces)
        round_motion = audit_owned_motion(raw, shell_ids, parts, output_keys, groups, properties,
                                          feet, unresolved, host, inserts, gap, buried_surfaces, buffer="round_outer")
        if gap == .10:
            from robot_oblique_scan import scan_oblique
            oblique_motion = scan_oblique(raw, shell_ids, parts, output_keys, groups, properties,
                                          feet, unresolved, host, inserts, gap, buried_surfaces, round_motion)
    direction_pairs = []
    for (a, ac, ab), (b, bc, bb) in product(*screen):
        if ab is None or bb is None:
            continue
        detail, row = trim(parts[host], [ab, bb])
        row["directions"] = [a["direction"], b["direction"]]
        if detail is not None:
            # Each independent path must clear the shared host with both cuts
            # while the other insert and all remaining shells are installed.
            row["host_checks"] = [validate_envelope(c, {host:detail}, {}) for c in (ac,bc)]
            if all(check["status"] == "clear_in_model" for check in row["host_checks"]):
                removal = boolean64("difference", parts[host], detail)
                row.update(compare(detail, removal))
        direction_pairs.append(row)
    return dict(host=host, inserts=inserts, gap_mm=gap, static_trim=static_row,
                six_axis_screen={k:[a for a,_,_ in values] for k, values in zip(inserts, screen, strict=True)},
                direction_pairs=direction_pairs, **(dict(open_shell_screen=open_results, installed_pose=pose_results, buried_surfaces=buried_surfaces, owned_motion=owned_motion, round_motion=round_motion, oblique_motion=oblique_motion) if screen_open else {}))
