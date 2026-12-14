"""Audit support/model toolpath segments against the mating insert volume.

Use aligned STL meshes from stage_uv_island_trial.py. All checks are digital;
a path centerline tested against the nominal insert is not a bead-fit model.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from audit_shallow_inlay_slices import slice_part
from audit_shallow_pocket_orientation import orient_host
from audit_shallow_pocket_paths import lines_by_role
from audit_thin_tab import placed_points


def solid_witness(moves, insert, margin=.02):
    """Count segments showing an interior interval midpoint deeper than margin."""
    lines = np.asarray(moves, dtype=float).reshape(-1, 2, 3)
    low, high = insert.bounds
    lines = lines[np.all((lines.max(axis=1) >= low) & (lines.min(axis=1) <= high), axis=1)]
    if not len(lines):
        return 0
    a, b = lines[:, 0], lines[:, 1]
    delta = b - a
    length = np.linalg.norm(delta, axis=1)
    if np.any(length <= 0):
        raise ValueError("unexpected zero-length extrusion")
    unit = delta / length[:, None]
    points, ray, _ = insert.ray.intersects_location(a, unit, multiple_hits=True)
    along = np.einsum("ij,ij->i", np.asarray(points).reshape(-1, 3) - a[ray], unit[ray])
    breaks = [[0., end] for end in length]
    for index, distance in zip(ray, along, strict=True):
        if 1e-8 < distance < length[index] - 1e-8:
            breaks[index].append(distance)
    samples, parent = [], []
    for index, distances in enumerate(breaks):
        cuts = np.unique(distances)
        mids = (cuts[:-1] + cuts[1:]) * .5
        samples.extend(a[index] + mids[:, None] * unit[index])
        parent.extend([index] * len(mids))
    samples, parent = np.asarray(samples), np.asarray(parent)
    covered = insert.contains(samples)
    if not np.any(covered):
        return 0
    _, surface_distance, _ = trimesh.proximity.closest_point(insert, samples[covered])
    return int(len(np.unique(parent[covered][surface_distance > margin])))


def from_sliced(target, stl, restore, *, archive_name="a1.gcode.3mf", arc_sink=None):
    """Verify arranged mesh and recover the toolpaths in assembly coordinates."""
    from zipfile import ZipFile

    archive = target / archive_name
    gcode = (target / "plate_1.gcode").read_bytes()
    with ZipFile(archive) as project:
        if project.read("Metadata/plate_1.gcode") != gcode:
            raise ValueError("sliced and sidecar toolpaths differ")
    origin, *axes = placed_points(archive, trimesh.load_mesh(stl),
                                  np.vstack((np.zeros(3), np.eye(3))))
    rotation = (np.asarray(axes) - origin).T
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-6):
        raise ValueError("nonrigid plate arrangement")
    host_to_plate = np.eye(4)
    host_to_plate[:3, :3], host_to_plate[:3, 3] = rotation, origin
    transform = restore @ np.linalg.inv(host_to_plate)
    segments = lines_by_role(gcode.decode("utf-8"), arc_sink=arc_sink)

    def registered(lines):
        return trimesh.transform_points(np.asarray(lines).reshape(-1, 3),
                                         transform).reshape(-1, 2, 3)

    if arc_sink is not None:
        for role, groups in arc_sink.items():
            arc_sink[role] = [registered(group) for group in groups]
    return {role: registered(lines) for role, lines in segments.items()}


def load_fixture(root, name):
    manifest = json.loads((root / (name + ".json")).read_text())
    if manifest["status"] != "qa_staged":
        raise ValueError("fixture has not passed staging")
    meshes = []
    for part in manifest["parts"]:
        path = root / name / (part["name"] + ".stl")
        if sha256(path.read_bytes()).hexdigest() != part["sha256"]:
            raise ValueError("fixture hash differs from manifest")
        meshes.append(trimesh.load_mesh(path))
    return meshes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cases", "orca", "presets", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for name in ("crown-stage-4-.4", "crown-stage-5.8-.25"):
        host, *inserts = load_fixture(args.cases, name)
        for orientation, z in (("upright", 1.), ("inverted", -1.)):
            payload, restore, bed, contact = orient_host(host, [0., 0., z])
            stl = output / f"{name}-{orientation}.stl"
            stl.write_bytes(payload)
            for nozzle in (.2, .4):
                for supports in (False, True):
                    target = output / f"{name}-{orientation}-{nozzle}-{supports}"
                    result = slice_part(args.orca.resolve(), args.presets.resolve(), stl, target,
                                        nozzle=nozzle, supports=supports)
                    row = dict(case=name, orientation=orientation, nozzle_mm=nozzle, supports=supports,
                               planar_contact_mm2=round(contact, 6), **result)
                    if result["status"] == "refused":
                        rows.append(row)
                    else:
                        paths = from_sliced(target, stl, restore)
                        for pos, part in zip(("insert-a", "insert-b"), inserts, strict=True):
                            rows.append(dict(**row, part=pos, **{
                                f"{role}_positive_segments": solid_witness(moves, part)
                                for role, moves in paths.items()}))
                    print(name, orientation, nozzle, supports, rows[-1], flush=True)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
