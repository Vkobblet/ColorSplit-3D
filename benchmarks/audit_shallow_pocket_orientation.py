"""Reslice unchanged shallow-inlay host meshes with alternative face orientations."""
import argparse
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import trimesh

from audit_shallow_inlay_slices import slice_part
from audit_shallow_pocket_paths import inspect as inspect_paths
from stage_shallow_inlay_slicer import bed_frame


def print_direction(host, pocket, orientation):
    """Express the desired upwards direction in the baseline host's bed frame."""
    pocket_to_host = np.linalg.solve(host, pocket)
    side = pocket_to_host[:3, 2]
    up = np.array([0., 0., 1.])
    if orientation == "side-up":
        return side
    if orientation == "bisector-up":
        halfway = side + up
        if np.linalg.norm(halfway) > 1e-8:
            return halfway / np.linalg.norm(halfway)
    raise ValueError(f"unsupported or singular orientation: {orientation}")


def orient_host(mesh, direction):
    """Transform and verify STL round-trip; measure planar face area on bed."""
    on_bed, new_to_old = bed_frame(mesh, direction)
    payload = trimesh.exchange.stl.export_stl(on_bed)
    reloaded = trimesh.load(BytesIO(payload), file_type="stl", force="mesh")
    restored = reloaded.copy().apply_transform(new_to_old)
    # Check mesh identity up to binary STL's float32 rounding.
    delta = max(cKDTree(mesh.vertices).query(restored.vertices)[0].max(),
                cKDTree(restored.vertices).query(mesh.vertices)[0].max())
    if (delta > 1e-5 or len(mesh.faces) != len(reloaded.faces)
            or not reloaded.is_volume or not np.all(reloaded.area_faces > 0)
            or not np.isclose(mesh.volume, reloaded.volume, rtol=1e-6, atol=1e-6)):
        raise ValueError("unverified reoriented STL")
    near_bed = np.all(np.abs(reloaded.triangles[:, :, 2]) <= 1e-5, axis=1)
    return payload, new_to_old, reloaded, float(reloaded.area_faces[near_bed].sum())


def stage(staged, output, case, orientation):
    meta = json.loads((staged / f"{case}.json").read_text())
    if meta["status"] != "qa_staged":
        raise ValueError("input QA case is not staged")
    host, _, side = meta["parts"]
    source = staged / case / "host.stl"
    content = source.read_bytes()
    if sha256(content).hexdigest() != host["sha256"]:
        raise ValueError("baseline host hash does not match staging manifest")
    mesh = trimesh.load(BytesIO(content), file_type="stl", force="mesh")
    direction = print_direction(host["bed_to_world"], side["bed_to_world"], orientation)
    payload, new_to_old, reloaded, contact = orient_host(mesh, direction)
    name = f"{case}-{orientation}"
    target = output / name / "host.stl"
    target.parent.mkdir(parents=True, exist_ok=False)
    target.write_bytes(payload)
    host.update(sha256=sha256(payload).hexdigest(),
                bed_to_world=(host["bed_to_world"] @ new_to_old).tolist(),
                dimensions_mm=reloaded.extents.tolist(), volume_mm3=float(reloaded.volume))
    meta.update(bed_contact_face_area_mm2=contact, up_in_original_host_frame=direction.tolist())
    (output / (name + ".json")).write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return name, target, contact, float(reloaded.extents[2])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("staged", "orca", "presets", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    staged, output = args.staged.resolve(), args.output.resolve()
    rows = []
    for case in ("both-shallow", "mixed"):
        for orientation in ("side-up", "bisector-up"):
            name, stl, contact, height = stage(staged, output / "staged", case, orientation)
            for nozzle in (.2, .4):
                for supports in (False, True):
                    sliced = output / "sliced"
                    target = sliced / f"{name}-host-{nozzle}-{supports}"
                    result = slice_part(args.orca.resolve(), args.presets.resolve(), stl, target,
                                        nozzle=nozzle, supports=supports)
                    fields = {k: result.get(k) for k in (
                        "status", "plate_warning", "error", "estimated_seconds", "estimated_filament_g", "support_g")}
                    fields.update(orientation=orientation, bed_contact_face_area_mm2=round(contact, 6),
                                  height_mm=round(height, 6))
                    if result["status"] != "refused":
                        for row in inspect_paths(output / "staged", sliced, name, nozzle, supports,
                                                 may_have_no_support=supports):
                            rows.append(dict(**row, **fields))
                    else:
                        rows.append(dict(case=name, nozzle_mm=nozzle, supports=supports, **fields))
                    print(name, nozzle, supports, fields, flush=True)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
