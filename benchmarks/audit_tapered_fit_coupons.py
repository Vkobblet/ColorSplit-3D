"""Generate small QA fit coupons for the authored tapered carrier joint."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from audit_authored_color_slices import stage
from audit_tapered_carrier import EXT, GAP, PEG, cylinder
from colorsplit import engine


RADIAL_GAPS = (.10, .20, .25, .30, .40)
ROOFS = ("flat", "cone45")
PIN_BASE = 3.
END = EXT + GAP
HEIGHT = 8.
SECTIONS = (.25, 1.5, 2.75)


def block(height, bottom):
    return trimesh.creation.box(extents=[12., 12., height]).apply_translation(
        [0., 0., bottom + height / 2]
    )


def make_pin():
    return engine._bool("union", block(PIN_BASE, 0.), cylinder(PEG, PIN_BASE - .5, PIN_BASE + EXT))


def make_socket(gap, roof, *, depth=END):
    radius = PEG + gap
    if radius <= 0 or depth <= 0 or roof not in ROOFS:
        raise ValueError("invalid test socket")
    if roof == "flat":
        cut = cylinder(radius, -.25, depth)
    else:
        theta = np.arange(48) * 2 * np.pi / 48
        xy = radius * np.column_stack((np.cos(theta), np.sin(theta)))
        points = np.vstack((np.c_[xy, np.full(48, -.25)], np.c_[xy, np.full(48, depth)],
                            [0., 0., depth + radius]))
        cut = trimesh.convex.convex_hull(points)
    return engine._bool("difference", block(HEIGHT, 0.), cut)


def reimport(part, path):
    pose = stage(path, part)
    if not np.allclose(pose, np.eye(4)):
        raise ValueError("unexpected coupon staging transform")
    mesh = trimesh.load_mesh(path)
    if not engine._one(mesh):
        raise ValueError("coupon is not one positive closed solid")
    return mesh, sha256(path.read_bytes()).hexdigest()


def measure_bore(part):
    def span(z):
        plane = part.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
        if plane is None or len(plane.discrete) != 2:
            raise ValueError("expected separate bore and exterior outlines")
        return float(min(np.linalg.norm(loop[:, :2], axis=1).max() for loop in plane.discrete))
    nodes, _, _ = part.ray.intersects_location([[0., 0., -1.]], [[0., 0., 1.]])
    z = np.unique(nodes[:, 2].round(6))
    if len(z) != 2 or abs(z[1] - HEIGHT) > 1e-5:
        raise ValueError("expected intact blind socket")
    return [span(level) for level in SECTIONS], float(z[0])


def generate(output):
    output.mkdir(parents=True, exist_ok=False)
    pin, pin_sha = reimport(make_pin(), output / "pin.stl")
    top = float(pin.bounds[1, 2] - PIN_BASE)
    if abs(top - EXT) > 1e-5:
        raise ValueError("incorrect peg engagement length")
    staged = pin.copy().apply_translation([0., 0., -PIN_BASE])
    sleeve = cylinder(PEG, -.10, EXT)
    # This fixed swept volume covers every upward peg pose from just before
    # entrance to the seated pose. The 12 mm handle remains below z=0.
    if engine._intersect(staged, sleeve) + 1e-4 < cylinder(PEG, 0., EXT).volume:
        raise ValueError("sweep does not contain the engaged peg")
    rows = []
    for gap in RADIAL_GAPS:
        for roof in ROOFS:
            name = f"socket-{roof}-{gap:.2f}"
            part, digest = reimport(make_socket(gap, roof), output / f"{name}.stl")
            radii, crown = measure_bore(part)
            sides = max(abs(r - PEG - gap) for r in radii)
            want = END if roof == "flat" else END + PEG + gap
            seated = engine._intersect(part, staged)
            swept = engine._intersect(part, sleeve)
            if max(sides, abs(crown-want), seated, swept) > 1e-4:
                raise ValueError(f"{name}: mismatched section, roof or clearance")
            displaced = sleeve.copy().apply_translation([.2, 0., 0.])
            rows.append(dict(name=name, roof=roof, radial_gap_mm=gap,
                             min_wall_mm=round(6. - PEG - gap, 5),
                             cylinder_end_mm=END, center_roof_mm=crown,
                             center_roof_thickness_mm=round(HEIGHT-crown, 5),
                             roundtrip_radial_error_mm=round(sides, 8),
                             seated_overlap_mm3=round(seated, 8),
                             straight_sweep_overlap_mm3=round(swept, 8),
                             offset_020_sweep_overlap_mm3=round(engine._intersect(part, displaced), 8),
                             pin_sha256=pin_sha, socket_sha256=digest))
    # Do not export the interference controls as printing artifacts.
    tight = engine._intersect(make_socket(-.10, "flat"), sleeve)
    shallow = engine._intersect(make_socket(.25, "flat", depth=EXT-.10), sleeve)
    if min(tight, shallow) < 1:
        raise ValueError("negative fit controls did not interfere")
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (output / "manifest.json").write_text(json.dumps({
        "pin": {"sha256": pin_sha, "diameter_mm": 2*PEG, "length_mm": EXT},
        "negative_controls_mm3": {"tight_bore": round(tight, 6), "shallow_roof": round(shallow, 6)},
        "physical_fit_verified": False, "sockets": rows,
    }, indent=2) + "\n", encoding="utf-8")
    return rows, tight, shallow


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    generate(args.output)


if __name__ == "__main__":
    main()
