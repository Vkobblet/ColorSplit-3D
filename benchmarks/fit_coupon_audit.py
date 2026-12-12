"""Measure the two beta fit-coupon STL files without claiming physical fit."""
import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh

_CHECK_Z = (0.25, 1.5, 2.75)  # Height along the peg, relative to the mating faces.
_BASE_Z = 3.0
_PIN_LEN = 3.1
_LIMIT = 4 * 1024**2


def _coupon_mesh(archive, name):
    members = [entry for entry in archive.infolist() if entry.filename == name]
    if len(members) != 1 or not 84 <= members[0].file_size <= _LIMIT:
        raise ValueError(f"Missing, duplicate or invalid coupon: {name}")
    mesh = trimesh.load_mesh(BytesIO(archive.read(members[0])), file_type="stl")
    if (not mesh.is_volume or len(mesh.split(only_watertight=False)) != 1
            or not np.isfinite(mesh.vertices).all() or abs(mesh.bounds[0, 2]) > 1e-5):
        raise ValueError(f"Coupon is not a single bed-aligned positive solid: {name}")
    return mesh


def _radial_profile(mesh, z, *, is_socket):
    path = mesh.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
    loops = [] if path is None else path.discrete
    expected = 2 if is_socket else 1
    if len(loops) != expected or any(len(x) <= 3 for x in loops):
        raise ValueError("Unexpected section outline count")
    loop = min(loops, key=lambda x: np.max(np.linalg.norm(x[:, :2], axis=1)))[:, :2]
    starts, ends = loop[:-1], loop[1:]
    segment = ends - starts
    squared = np.einsum("ij,ij->i", segment, segment)
    useful = squared > 1e-16
    if not np.any(useful):
        raise ValueError("Empty coupon outline")
    starts, segment, squared = starts[useful], segment[useful], squared[useful]
    t = np.clip(-np.einsum("ij,ij->i", starts, segment) / squared, 0, 1)
    closest = starts + t[:, None] * segment
    return (float(np.linalg.norm(closest, axis=1).min()),
            float(np.linalg.norm(loop, axis=1).max()))


def audit(bundle):
    with ZipFile(bundle) as archive:
        reports = [entry for entry in archive.infolist() if entry.filename == "report.json"]
        if len(reports) != 1 or not 0 < reports[0].file_size <= _LIMIT:
            raise ValueError("Missing or invalid report")
        report = json.loads(archive.read(reports[0]))
        if report.get("status") != "accepted":
            raise ValueError("Expected an accepted export")
        joints = report["joints"]
        gap = float(joints["gap_mm_each_side"])
        if not .1 <= gap <= .4 or abs(float(joints["gap_mm_axial"]) - gap) > 1e-5:
            raise ValueError("Expected the beta coupon's nominal clearance range")
        pin = _coupon_mesh(archive, "fit-coupon/01.stl")
        socket = _coupon_mesh(archive, "fit-coupon/02.stl")
    sections = []
    for z in _CHECK_Z:
        pin_min, pin_max = _radial_profile(pin, _BASE_Z + z, is_socket=False)
        hole_min, hole_max = _radial_profile(socket, z, is_socket=True)
        sections.append(dict(z_mm=z, pin_diameter_mm=2 * pin_max,
                             socket_diameter_mm=2 * hole_max,
                             radial_vertex_gap_mm=hole_max - pin_max,
                             radial_face_gap_mm=hole_min - pin_min))
    pin_height = float(pin.bounds[1, 2] - _BASE_Z)
    hits, _, _ = socket.ray.intersects_location([[0, 0, -1]], [[0, 0, 1]])
    depths = np.unique(np.round(hits[:, 2], 6))
    if len(depths) != 2 or abs(depths[-1] - socket.bounds[1, 2]) > 1e-5:
        raise ValueError("Expected a blind pocket with an intact roof")
    axial_gap = float(depths[0] - pin_height)
    ok = (abs(pin_height - float(joints["length_mm"])) <= 1e-4
          and abs(pin_height - _PIN_LEN) <= 1e-4 and abs(axial_gap - gap) <= 1e-4
          and all(abs(s["pin_diameter_mm"] - float(joints["diameter_mm"])) <= 1e-4
                  and abs(s["radial_vertex_gap_mm"] - gap) <= 1e-4
                  and abs(s["radial_face_gap_mm"] - gap * np.cos(np.pi / 48)) <= 1e-4
                  for s in sections))
    return dict(status="nominal_match" if ok else "nominal_mismatch", nominal_gap_mm=gap,
                sections=sections, pin_height_mm=pin_height, pocket_depth_mm=float(depths[0]),
                axial_gap_mm=axial_gap, physical_fit_verified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    evidence = audit(args.bundle)
    print(json.dumps(evidence))
    return 0 if evidence["status"] == "nominal_match" else 1


if __name__ == "__main__":
    raise SystemExit(main())
