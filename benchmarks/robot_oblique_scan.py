"""Small fixed scan of paired pull directions with an unchanged round gap."""

import math

import numpy as np

from colorsplit.clearance_pocket import _frame
from robot_owned_shell_motion import audit_owned_motion


def tilted_frame(axis, degrees):
    if axis not in ("X","Z") or not math.isfinite(degrees) or abs(degrees)>(40 if axis == "X" else 20):
        raise ValueError("Invalid bounded withdrawal tilt")
    angle = math.radians(degrees)
    front = np.array([0.,-math.cos(angle),0.])
    front["XYZ".index(axis)] = math.sin(angle)
    old = _frame("-Y")[:,0]
    right = old - np.dot(old, front)*front
    right /= np.linalg.norm(right)
    up = np.cross(front, right)
    return np.column_stack((right,up,front))


def appearance_rank(row):
    phases = row.get("appearance",{}).get("0.4")
    if not phases or row["status"] not in ("visible_change_refused", "conditional_paths_only"):
        return None
    if any(v["status"]!="clear_in_model" for v in row["existing_feet"].values()):
        return None
    return (sum(p["silhouette_changes"] for p in phases),
            sum(p["absolute_depth_mm"]["over_point25"] for p in phases),
            max(p["absolute_depth_mm"]["max"] for p in phases),
            row["host_cut"]["removed_pct"])


def scan_specs():
    paired_coarse = [(axis,a) for axis in ("X","Z") for a in (-20,-10,10,20)]
    outward_followup = [("X",-a) for a in (25,30,35,40)]
    return paired_coarse + outward_followup


def scan_oblique(raw, shell_ids, parts, output_keys, groups, properties, feet, unresolved,
                 host, inserts, gap, buried, baseline):
    common = (raw,shell_ids,parts,output_keys,groups,properties,feet,unresolved,host,inserts,gap,buried)
    scans, frame_sets = {}, {}
    for axis, angle in scan_specs():
        label = f"{axis}{angle:+d}"
        angles = (angle,-angle) if axis == "X" else (angle,angle)
        frame_sets[label] = {key:tilted_frame(axis, a) for key,a in zip(inserts,angles,strict=True)}
        try:
            result = audit_owned_motion(*common, buffer="round_outer", frames=frame_sets[label], pitches=(.4,))
        except (RuntimeError, ValueError) as err:
            result = dict(status="geometry_refused", reason=str(err), ready_for_export=False)
        rank = appearance_rank(result)
        scans[label] = dict(angles=list(angles),rank=rank,evidence=result)
    scored = sorted((row["rank"],key) for key,row in scans.items() if row["rank"] is not None)
    best = scored[0][1] if scored else None
    confirmed = None
    if best is not None:
        confirmed = audit_owned_motion(*common, buffer="round_outer", frames=frame_sets[best])
    return dict(baseline_rank=appearance_rank(baseline), candidates=scans,
                best_oblique=best, best_oblique_full=confirmed)
