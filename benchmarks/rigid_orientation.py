"""Probe whether the beta accepts the same planar two-color model after rotation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.spatial.transform import Rotation
import trimesh

from format_parity_control import COLORS, geometry
from verify_exports import audit


def planar_boundary_frame(vertices, faces, labels, tolerance_mm=1e-6):
    """Align the shared, planar material boundary to Z; refuse warped boundaries."""
    vertices, faces, labels = map(np.asarray, (vertices, faces, labels))
    mesh = trimesh.Trimesh(vertices, faces, process=False)
    adj = mesh.face_adjacency
    changes = labels[adj[:, 0]] != labels[adj[:, 1]]
    seam = vertices[np.unique(mesh.face_adjacency_edges[changes])]
    if len(seam) < 3 or len(np.unique(labels)) != 2:
        raise ValueError("need a shared two-color boundary")
    center = seam.mean(axis=0)
    _, singular, axes = np.linalg.svd(seam - center, full_matrices=False)
    if singular[1] <= tolerance_mm:
        raise ValueError("color boundary does not span a plane")
    normal = axes[-1]
    if np.max(np.abs((seam - center) @ normal)) > tolerance_mm:
        raise ValueError("color boundary is not planar")
    offsets = (vertices[faces].mean(axis=1) - center) @ normal
    first = labels == np.min(labels)
    if np.median(offsets[first]) > np.median(offsets[~first]):
        normal = -normal
        offsets = -offsets
    if np.any(offsets[first] > tolerance_mm) or np.any(offsets[~first] < -tolerance_mm):
        raise ValueError("colors are not separated by the plane")
    z = np.array([0., 0., 1.])
    cross = np.cross(normal, z)
    norm = np.linalg.norm(cross)
    dot = float(normal @ z)
    if norm <= 1e-12:
        return np.eye(3) if dot >= 0 else np.diag([1., -1., -1.])
    return Rotation.from_rotvec(cross / norm * np.arctan2(norm, dot)).as_matrix()


def write_glb(path, vertices, groups):
    scene = trimesh.Scene()
    gltf = vertices[:, [0, 2, 1]] / 1000.
    gltf[:, 2] *= -1
    for name, faces, rgb in zip(("red", "blue"), groups, COLORS, strict=True):
        mesh = trimesh.Trimesh(gltf, faces, process=False)
        material = trimesh.visual.material.PBRMaterial(baseColorFactor=[*rgb, 255])
        mesh.visual = trimesh.visual.TextureVisuals(material=material)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    path.write_bytes(scene.export(file_type="glb"))


def run(checkout, directory):
    directory.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": str(checkout / "src"),
           "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2"}
    vertices, low, high = geometry()
    faces = low + high
    labels = [0] * len(low) + [1] * len(high)
    baseline = trimesh.Trimesh(vertices, faces, process=False)
    results = []
    for angle in (0, 15, 30, 45, 90, 180):
        rotated = Rotation.from_euler("x", angle, degrees=True).apply(vertices)
        matrix = planar_boundary_frame(rotated, faces, labels)
        for tag, coords in (("as_is", rotated), ("aligned", rotated @ matrix.T)):
            m = trimesh.Trimesh(coords, faces, process=False)
            if not m.is_volume or not np.isclose(m.volume, baseline.volume, atol=1e-8):
                raise ValueError("rotation altered fixture volume")
            name = f"x{angle:03d}-{tag}"
            source, bundle = directory / f"{name}.glb", directory / f"{name}.zip"
            if bundle.exists():
                raise FileExistsError(bundle)
            write_glb(source, coords, (low, high))
            p = subprocess.run(
                [sys.executable, "-m", "colorsplit", "split", str(source),
                 "--size", "48", "--nozzle", "0.4", "--output", str(bundle)],
                env=env, text=True, capture_output=True, timeout=60, check=False,
            )
            (directory / f"{name}.stderr").write_text(p.stderr, encoding="utf-8")
            if p.returncode not in (0, 2):
                raise RuntimeError(f"{name}: ColorSplit exited with code {p.returncode}")
            report = json.loads(p.stdout)
            accepted = report["status"] == "accepted"
            if report["status"] not in ("accepted", "refused") or (p.returncode == 0) != accepted:
                raise ValueError(f"{name}: result and exit code do not agree")
            if bundle.is_file() != accepted:
                raise ValueError(f"{name}: result and bundle do not agree")
            (directory / f"{name}.json").write_text(p.stdout, encoding="utf-8")
            evidence = audit(bundle) if accepted else None
            if evidence and not evidence["verified"]:
                raise ValueError(f"{name}: round-trip verification failed")
            row = {
                "angle_deg": angle, "mode": tag,
                "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "input_max_extent_mm": float(max(m.extents)),
                "normalization_factor": 48 / float(max(m.extents)),
                "input_volume_mm3": float(m.volume),
                "status": report["status"], "reason": report.get("reason"),
                "axis": report.get("insert_axis"), "cut_mm": report.get("cut_mm"),
                "best_raw_score": report.get("best_raw_score"),
                "score": report.get("score"),
                "trajectory": report.get("trajectory"),
                "roundtrip": evidence, "actual_slicing_performed": False,
                "physical_printed": False,
            }
            results.append(row)
    (directory / "orientation-evidence.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8",
    )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    for r in run(args.checkout.resolve(), args.output_dir.resolve()):
        print(*(r[k] for k in ("angle_deg", "mode", "status", "axis", "best_raw_score")))


if __name__ == "__main__":
    main()
