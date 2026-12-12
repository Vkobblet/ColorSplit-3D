"""Count support extrusion centerlines in a known socket cylinder on one G-code plate.

The center must be in the actual arranged plate coordinate system.
This is a geometry probe, not a physical fit or clearance check.
"""

import argparse
import json
import math
from pathlib import Path
import re

_WORD = re.compile(r"([XYZE])([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
_ROLE = re.compile(r"^;\s*(?:TYPE|FEATURE):\s*(.*)$", re.I)


def enters_cylinder(a, b, x, y, radius, low, high):
    lo, hi = 0., 1.
    dz = b[2] - a[2]
    if dz:
        t = sorted(((low - a[2]) / dz, (high - a[2]) / dz))
        lo, hi = max(lo, t[0]), min(hi, t[1])
    elif not low <= a[2] <= high:
        return False
    if lo > hi:
        return False
    dx, dy = b[0] - a[0], b[1] - a[1]
    distance = dx * dx + dy * dy
    t = ((x - a[0]) * dx + (y - a[1]) * dy) / distance if distance else lo
    t = max(lo, min(hi, t))
    return math.hypot(a[0] + t * dx - x, a[1] + t * dy - y) <= radius


def audit(lines, *, x, y, radius, low, high):
    if not all(map(math.isfinite, (x, y, radius, low, high))) or not (radius > 0 and high >= low):
        raise ValueError("invalid socket coordinates or dimensions")
    p = [0., 0., 0.]
    e, absolute, relative_e = 0., True, False
    support = False
    inspected = hits = unsupported_arcs = 0
    machine_mode = None
    for line in lines:
        if role := _ROLE.match(line):
            support = role[1].lower().startswith("support")
            continue
        command, _, _ = line.partition(";")
        if not (words := command.upper().split()):
            continue
        op = words[0]
        if op == "G20":
            machine_mode = "inch mode"
        if op in ("G90", "G91"):
            absolute = op == "G90"
        if op in ("M82", "M83"):
            relative_e = op == "M83"
        values = {key: float(val) for key, val in _WORD.findall(command.upper())}
        if op == "G92":
            if set(values).intersection("XYZ"):
                machine_mode = "coordinate reset"
            e = values.get("E", e)
        if op not in ("G0", "G1", "G2", "G3"):
            continue
        q = [values.get(k, v) if absolute else v + values.get(k, 0.) for k, v in zip("XYZ", p)]
        enew = e + values.get("E", 0.) if relative_e else values.get("E", e)
        # A pure extrusion/prime without XY movement isn't a support centerline.
        if support and enew > e and (q[:2] != p[:2] or op in ("G2", "G3")):
            if op in ("G2", "G3"):
                unsupported_arcs += 1
            else:
                inspected += 1
                hits += enters_cylinder(p, q, x, y, radius, low, high)
        p, e = q, enew
    return dict(status="incomplete" if unsupported_arcs or machine_mode else "centerline_probe",
                support_linear_moves=inspected, socket_linear_hits=hits,
                unsupported_support_arcs=unsupported_arcs, unsupported_machine_mode=machine_mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gcode", type=Path)
    for name in ("x", "y", "radius", "low", "high"):
        parser.add_argument(f"--{name}", type=float, required=True)
    args = parser.parse_args()
    with args.gcode.open(encoding="utf-8") as file:
        print(json.dumps(audit(file, x=args.x, y=args.y, radius=args.radius,
                               low=args.low, high=args.high)))


if __name__ == "__main__":
    main()
