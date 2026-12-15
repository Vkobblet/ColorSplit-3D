"""Audit projected damage on synthetic rib STL roundtrips at three raster pitches."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh as tr

from audit_repair_projection import report_projection
from measure_isolevel_rib import DISTAL_X


PITCHES = (.40, .20, .10)


def compare(source, candidate, pitches=PITCHES):
    """Report each pitch and phase separately: connected areas cannot be pooled."""
    rows = []
    for pitch in pitches:
        report = report_projection(source, candidate, pitch=pitch, phases=True)
        rows.append(dict(raster_pitch_mm=pitch, phases=[
            dict(offset_pitch=p["offset_pitch"], source_depth_match=p["source_depth_match"],
                 silhouette_iou=p["silhouette_iou"],
                 largest_missing_mm2=p["max_patch_by_class"]["silhouette_missing"]["largest_area_mm2"])
            for p in report["raster_phase_samples"]]))
    return rows


def load_control(path):
    mesh = tr.load_mesh(path)
    section = mesh.section(plane_origin=[DISTAL_X, 0, 10.], plane_normal=[1., 0, 0])
    if not mesh.is_volume or section is None or len(mesh.split()) != 1:
        raise ValueError(f"{path.name} is not a single solid rib control")
    with path.open("rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    return mesh, dict(stl=path.name, stl_sha256=sha,
                      distal_width_mm=round(float(np.ptp(section.vertices[:, 1])), 6))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stl_dir", type=Path, help="directory made by measure_isolevel_rib.py")
    args = parser.parse_args()
    rows = []
    for width in (1, 2, 3):
        source, src = load_control(args.stl_dir / f"r{width}-50.stl")
        for occupancy in (.65, .80, .90):
            candidate, dst = load_control(args.stl_dir / f"r{width}-{round(100*occupancy)}.stl")
            rows.append(dict(rib_occupied_voxels=width, occupancy=occupancy,
                             source=src, candidate=dst, resolutions=compare(source, candidate)))
    print(json.dumps(dict(scope="synthetic projected geometry only",
                          depth_limit_mm=.50, print_files_exported=False, sliced=False,
                          physically_printed=False, results=rows), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
