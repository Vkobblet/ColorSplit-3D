"""Verify a proposed disassembly sequence with continuous axial clearance."""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import trimesh as tr

from colorsplit.clearance_pocket import DIRECTIONS, _frame
from colorsplit.engine import OVERLAP_TOL_MM3, _one
from colorsplit.export import _positive_face_areas
from colorsplit.face_sweep import boolean64, face_envelope


def _overlap(first, second):
    extent = np.minimum(first.bounds[1], second.bounds[1]) - np.maximum(first.bounds[0], second.bounds[0])
    if np.any(extent <= 0):
        return 0.
    volume = abs(float(boolean64("intersection", first, second).volume))
    if not np.isfinite(volume):
        raise ValueError("Non-finite overlap between staged parts.")
    return volume


def staged_clearance(parts, steps, *, gap_profile="box"):
    """Return the proved prefix of explicit (name, direction, gap in mm) steps."""
    if not parts or any(not _one(mesh) or not _positive_face_areas(mesh) for mesh in parts.values()):
        raise ValueError("Expected one closed solid with positive face areas per part.")
    names = [name for name, _, _ in steps]
    if len(names) != len(set(names)) or any(name not in parts for name in names):
        raise ValueError("Each extraction must name a distinct seated part.")
    if any(direction not in DIRECTIONS or not np.isfinite(gap) or not .10 <= gap <= .50
           for _, direction, gap in steps):
        raise ValueError("Expected an axial direction and a gap from 0.10 to 0.50 mm for every step.")

    remaining = dict(parts)
    seated = [
        {"parts": [first, second], "volume_mm3": volume}
        for first, second in combinations(remaining, 2)
        if (volume := _overlap(remaining[first], remaining[second])) > OVERLAP_TOL_MM3
    ]
    report = {"seated_overlaps": seated, "steps": [], "remaining": list(remaining)}
    if seated:
        return report

    for name, direction, gap in steps:
        moving = remaining[name]
        axes = _frame(direction)
        top = max(float((mesh.vertices @ axes)[:, 2].max()) for mesh in remaining.values()) + 2.
        result = {"part": name, "direction": direction, "gap_mm": gap, "passed": False}
        try:
            envelope = face_envelope(moving, axes, top, gap, gap_profile=gap_profile)
            overlaps = {other: _overlap(envelope, mesh) for other, mesh in remaining.items() if other != name}
        except ValueError as error:
            result.update(status="geometry_unavailable", reason=str(error))
        else:
            verified = all(volume <= OVERLAP_TOL_MM3 for volume in overlaps.values())
            result.update(passed=verified, status="clear" if verified else "envelope_intersection",
                          swept_mm3=overlaps)
        report["steps"].append(result)
        if not result["passed"]:
            break
        del remaining[name]
    report["remaining"] = list(remaining)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON with part mesh paths and explicit removal steps")
    parser.add_argument("--gap-profile", choices=("box", "rounded"), default="box")
    args = parser.parse_args()
    try:
        with args.plan.open(encoding="utf-8") as stream:
            plan = json.load(stream)
        parts = {name: tr.load_mesh(args.plan.parent / path) for name, path in plan["parts"].items()}
        report = staged_clearance(parts, plan["steps"], gap_profile=args.gap_profile)
    except (KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
