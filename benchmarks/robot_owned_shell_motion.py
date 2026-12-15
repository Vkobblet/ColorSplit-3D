"""Conditional withdrawal with verified buried surfaces attached to their inserts."""

import numpy as np

from audit_robot_clearance import validate_envelope
from colorsplit.clearance_pocket import _frame
from colorsplit.face_sweep import boolean64, face_envelope
from robot_open_shell_screen import screen_shell
from robot_overlap_graph import evaluate
from robot_residual_provenance import assess, tagged_scene
from robot_shared_host import trim


def eligible_owners(buried, inserts):
    surface = buried["surface_bounds"]
    rows = buried["source_preview_omission"]
    combined = [r for r in rows if set(r["excluded_shells"]) == set(surface)]
    if not combined or any(r[k] for r in combined[0]["phases"]
                           for k in ("silhouette_changes", "depth_changes", "rgb_changes")):
        return {}
    return {key: row["mover"] for key, row in surface.items()
            if row["all_surfaces_inside"] and row["mover"] in inserts}


def conditional_neighbors(cage, neighbors, unresolved, owners, raw, shell_ids):
    row = validate_envelope(cage, neighbors, unresolved)
    contained, separated, uncertain = {}, [], []
    for key in row["unresolved_neighbors"]:
        if key in owners:
            contained[key] = owners[key]
        elif key in neighbors or screen_shell(cage, raw.triangles[shell_ids[key]])["status"] != "separate_from_padded_hull":
            uncertain.append(key)
        else:
            separated.append(key)
    status = ("blocked" if row["blocking_neighbors"] else
              "unknown" if uncertain else "conditionally_clear")
    return dict(status=status, blocking_neighbors=row["blocking_neighbors"],
                contained_surfaces=contained, separated_padded_hulls=separated,
                unresolved_neighbors=uncertain)


def motion_envelope(mover, frame, top, radius, mode):
    if mode == "cube":
        return face_envelope(mover, frame, top, radius)
    if mode == "round_outer":
        from spherical_sweep_bounds import ball_bounds, poly_envelope
        _, outer = ball_bounds(radius)
        return poly_envelope(mover, frame, top, outer)
    raise ValueError("Unsupported clearance buffer")


def audit_owned_motion(raw, shell_ids, parts, output_keys, groups, properties, feet, unresolved,
                       host, inserts, gap, buried, *, buffer="cube", frames=None, pitches=(.4,.2)):
    owners = eligible_owners(buried, inserts)
    frames = frames if frames is not None else {key:_frame("-Y") for key in inserts}
    report = dict(owners=owners, gap_mm=gap,
                  withdrawal={key:frames[key][:,2].round(9).tolist() for key in inserts},
                  buffer=buffer, ready_for_export=False)
    if set(owners.values()) != set(inserts) or len(owners) != len(inserts):
        return dict(report, status="containment_gate_refused")
    member = {g["merged"]: g["shells"] for g in groups}
    before = tagged_scene(raw, shell_ids, parts, output_keys, member)
    cages, tops = {}, {}
    for key in inserts:
        frame = frames[key]
        axis = frame[:, 2]
        tops[key] = float(np.max(raw.vertices @ axis)+np.ptp(parts[key].vertices @ axis)+1.)
        cages[key] = motion_envelope(parts[key], frame, tops[key], gap, buffer)
    precheck = {key:conditional_neighbors(cage, {k:b for k,b in parts.items() if k not in (key,host)},
                                          unresolved, owners, raw, shell_ids) for key,cage in cages.items()}
    report["non_host_checks"] = precheck
    if any(r["status"] != "conditionally_clear" for r in precheck.values()):
        return dict(report, status="non_host_checks_refused")
    cutters = [motion_envelope(parts[k], frames[k], tops[k], gap+.015, buffer) for k in inserts]
    body, result = trim(parts[host], cutters)
    report["host_cut"] = result
    if body is None:
        return dict(report, status="host_cut_refused")
    after = {**parts, host:body}
    preview = tagged_scene(raw, shell_ids, after, output_keys | {host}, member)
    removal = boolean64("difference", parts[host], body)
    report["host_checks"] = {key:validate_envelope(cage,{host:body},{}) for key,cage in cages.items()}
    report["remaining"] = evaluate(after, properties)
    report["existing_feet"] = {k:validate_envelope(c, {n:b for n,b in after.items() if n != k}, unresolved)
                               for k,c in sorted(feet.items())}
    report["appearance"] = {str(pitch):assess(raw, before, preview, removal, [host,*inserts], pitch=pitch, depth_summary=True)
                            for pitch in pitches}
    unchanged = not any(r[k] for phases in report["appearance"].values() for r in phases
                        for k in ("silhouette_changes", "depth_changes", "same_depth_owner_changes"))
    passed = all(r["status"] == "clear_in_model" for r in report["host_checks"].values())
    status = ("host_clearance_refused" if not passed else
              "visible_change_refused" if not unchanged else "conditional_paths_only")
    return dict(report, status=status)
