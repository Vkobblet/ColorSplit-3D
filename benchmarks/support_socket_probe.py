"""Count linear and XY-arc support extrusion centerlines in a known socket cylinder on one G-code plate.

The center must be in the actual arranged plate coordinate system.
The optional XY margin flags support centerlines close enough for a nominal
bead to reach the socket. It is not a physical fit or clearance check.
"""

import argparse
import json
import math
from pathlib import Path
import re

_WORD = re.compile(r"([XYZEIJRPK])([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
_ROLE = re.compile(r"^;\s*(?:TYPE|FEATURE):\s*(.*)$", re.I)


def segment_distance(a, b, x, y, low, high):
    lo, hi = 0., 1.
    dz = b[2] - a[2]
    if dz:
        t = sorted(((low - a[2]) / dz, (high - a[2]) / dz))
        lo, hi = max(lo, t[0]), min(hi, t[1])
    elif not low <= a[2] <= high:
        return math.inf
    if lo > hi:
        return math.inf
    dx, dy = b[0] - a[0], b[1] - a[1]
    distance = dx * dx + dy * dy
    t = ((x - a[0]) * dx + (y - a[1]) * dy) / distance if distance else lo
    t = max(lo, min(hi, t))
    return math.hypot(a[0] + t * dx - x, a[1] + t * dy - y)


def enters_cylinder(a, b, x, y, radius, low, high):
    return segment_distance(a, b, x, y, low, high) <= radius


def arc_distance(a, b, values, clockwise, x, y, low, high):
    """Conservative XY distance for a G17 arc, or None for unsupported forms."""
    if ("I" not in values and "J" not in values) or any(k in values for k in ("R", "P", "K")):
        return None
    i, j = values.get("I", 0.), values.get("J", 0.)
    r = math.hypot(i, j)
    center = (a[0] + i, a[1] + j)
    end = (b[0] - center[0], b[1] - center[1])
    radial_error = abs(math.hypot(*end) - r)
    if r < 1e-8 or radial_error > .005:
        return None
    start = math.atan2(-j, -i)
    finish = math.atan2(end[1], end[0])
    direction = -1 if clockwise else 1
    sweep = (direction * (finish - start)) % math.tau
    if a[:2] == b[:2]:
        sweep = math.tau
    if sweep <= 1e-12:
        return None
    lo, hi = 0., 1.
    dz = b[2] - a[2]
    if dz:
        t = sorted(((low - a[2]) / dz, (high - a[2]) / dz))
        lo, hi = max(lo, t[0]), min(hi, t[1])
    elif not low <= a[2] <= high:
        return math.inf
    if lo > hi:
        return math.inf
    # The closest XY point is at a clipped endpoint or along the center-to-target ray.
    ox, oy = x - center[0], y - center[1]
    near = (direction * (math.atan2(oy, ox) - start)) % math.tau
    candidates = [sweep * lo, sweep * hi]
    if candidates[0] <= near <= candidates[1]:
        candidates.append(near)
    distance = min(math.hypot(r * math.cos(start + direction * u) - ox,
                              r * math.sin(start + direction * u) - oy) for u in candidates)
    return distance - radial_error


def audit(lines, *, x, y, radius, low, high, xy_margin=0.):
    if (not all(map(math.isfinite, (x, y, radius, low, high, xy_margin, radius + xy_margin)))
            or not (radius > 0 and high >= low and xy_margin >= 0)):
        raise ValueError("invalid socket coordinates, dimensions or margin")
    p = [0., 0., 0.]
    e, absolute, relative_e = 0., True, False
    support = False
    saw_role = False
    near_linear = near_arcs = 0
    inspected = hits = arc_moves = arc_hits = unsupported_arcs = 0
    plane, relative_center = "G17", True
    machine_mode = None
    for line in lines:
        if role := _ROLE.match(line):
            saw_role = True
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
        if op in ("G17", "G18", "G19"):
            plane = op
        if op in ("G90.1", "G91.1"):
            relative_center = op == "G91.1"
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
                distance = (arc_distance(p, q, values, op == "G2", x, y, low, high)
                            if plane == "G17" and relative_center else None)
                if distance is None:
                    unsupported_arcs += 1
                else:
                    arc_moves += 1
                    arc_hits += distance <= radius
                    near_arcs += radius < distance <= radius + xy_margin
            else:
                inspected += 1
                distance = segment_distance(p, q, x, y, low, high)
                hits += distance <= radius
                near_linear += radius < distance <= radius + xy_margin
        p, e = q, enew
    return dict(status="incomplete" if unsupported_arcs or machine_mode or not saw_role else "centerline_probe",
                support_linear_moves=inspected, socket_linear_hits=hits,
                support_arc_moves=arc_moves, socket_arc_hits=arc_hits,
                unsupported_support_arcs=unsupported_arcs, unsupported_machine_mode=machine_mode,
                role_annotations_seen=saw_role, xy_margin_mm=xy_margin,
                socket_margin_only_linear_hits=near_linear, socket_margin_only_arc_hits=near_arcs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gcode", type=Path)
    for name in ("x", "y", "radius", "low", "high"):
        parser.add_argument(f"--{name}", type=float, required=True)
    parser.add_argument("--xy-margin", type=float, default=0.,
                        help="additional XY reach in mm; for a bead proxy, enter half its nominal width")
    args = parser.parse_args()
    with args.gcode.open(encoding="utf-8") as file:
        print(json.dumps(audit(file, x=args.x, y=args.y, radius=args.radius,
                               low=args.low, high=args.high, xy_margin=args.xy_margin)))


if __name__ == "__main__":
    main()
