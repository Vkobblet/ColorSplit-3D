"""Generate six rigid STL poses for a controlled slicer comparison."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

POSES = (
    ("upright", (1, 0, 0), 0),
    ("flip", (1, 0, 0), 180),
    ("xplus", (1, 0, 0), 90),
    ("xminus", (1, 0, 0), -90),
    ("yplus", (0, 1, 0), 90),
    ("yminus", (0, 1, 0), -90),
)


def orient(mesh, axis, degrees):
    rotation = trimesh.transformations.rotation_matrix(np.deg2rad(degrees), axis)
    out = mesh.copy().apply_transform(rotation)
    out.apply_translation(-np.r_[out.bounds.mean(axis=0)[:2], out.bounds[0, 2]])
    return out


def generate(source, directory):
    if source.suffix.lower() != ".stl":
        raise ValueError("the control must be a local STL")
    original = trimesh.load_mesh(source, file_type="stl")
    if not original.is_volume or len(original.split()) != 1:
        raise ValueError("expected one closed positive solid")
    paths = [directory / f"{source.stem}-{name}.stl" for name, _, _ in POSES]
    if any(p.exists() for p in paths):
        raise FileExistsError("refusing to overwrite an existing pose")
    report = []
    directory.mkdir(parents=True, exist_ok=True)
    for path, (name, axis, degrees) in zip(paths, POSES):
        m = orient(original, axis, degrees)
        m.export(path)
        written = trimesh.load_mesh(path, file_type="stl")
        if not written.is_volume or not np.isclose(written.volume, original.volume, rtol=1e-6):
            raise ValueError(f"{name}: STL failed the rigid-pose re-import check")
        near_bed = (written.triangles[:, :, 2] <= .05).all(axis=1)
        report.append({
            "pose": name, "axis": axis, "degrees": degrees, "extents_mm": written.extents.tolist(),
            "triangles_in_bed_band_area_mm2": float(written.area_faces[near_bed].sum()),
            "stl_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(generate(args.source, args.output), indent=2))


if __name__ == "__main__":
    main()
