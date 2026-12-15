"""Measure thin ribs after surface extraction; optional synthetic STL controls."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from audit_voxel_isolevel import surface

PITCH = .6
DISTAL_X = 19.3 * PITCH


def control(rib_voxels, occupancy):
    mask = np.zeros((26, 21, 42), dtype=bool)
    mask[2:13, 2:19, 2:38] = True
    mask[12:24, 10:10+rib_voxels, 2:38] = True
    origin = [0, -(10 + (rib_voxels-1)/2)*PITCH, 0]
    mesh = surface(mask, PITCH, origin, occupancy)
    mesh.apply_translation([0, 0, -mesh.bounds[0, 2]])
    return mesh


def measure(rib_voxels, occupancy, stl_dir=None):
    mesh = control(rib_voxels, occupancy)
    plane = mesh.section(plane_origin=[DISTAL_X, 0, 10.],
                         plane_normal=[1., 0, 0])
    if plane is None or not mesh.is_volume or len(mesh.split()) != 1:
        raise ValueError("the synthetic rib requires one positive solid and a distal section")
    width = float(np.ptp(plane.vertices[:, 1]))
    row = dict(rib_occupied_voxels=rib_voxels, occupancy=occupancy,
               cross_section_width_mm=round(width, 6), positive_single_solid=True)
    if stl_dir is not None:
        data = mesh.export(file_type="stl")
        path = stl_dir / f"r{rib_voxels}-{round(occupancy*100)}.stl"
        path.write_bytes(data)
        row.update(stl=path.name, stl_sha256=hashlib.sha256(data).hexdigest())
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stl-dir", type=Path)
    args = parser.parse_args()
    if args.stl_dir:
        args.stl_dir.mkdir(parents=True, exist_ok=True)
    print(json.dumps(dict(pitch_mm=PITCH, distal_slice_x_mm=DISTAL_X, physical_printed=False,
                          results=[measure(w, level, args.stl_dir) for w in (1, 2, 3)
                                   for level in (.50, .65, .80, .90)]), indent=2))


if __name__ == "__main__":
    main()
