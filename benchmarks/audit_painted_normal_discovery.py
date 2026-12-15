"""QA-only blind normal proposals from visible minority texture pixels."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh

from audit_multiface_texture_islands import generate
from audit_skew_texture_islands import normal_views
from colorsplit import engine
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import DIRECTIONS, _frame, _raster


def angular_error(a, b):
    return float(np.rad2deg(np.arccos(np.clip(a @ b, -1, 1))))


def discover(model, pitch, *, sample_uv=True):
    """Vote by projected visible area; not a per-patch plan or clearance test."""
    if len(model.mesh.faces) > 20000 or not .25 <= pitch <= 1.:
        raise ValueError("QA limits: at most 20,000 faces and 0.25–1 mm raster pitch")
    mesh = engine._normalize(model.mesh, 48)
    samples, per_view = [], []
    cache = {}
    for direction in DIRECTIONS:
        axes = _frame(direction)
        rendered = _raster(mesh, axes, pitch, corner_weights=sample_uv)
        valid = rendered[0] >= 0
        faces = rendered[0][valid]
        colors = gather(model, faces, rendered[3][valid], cache) if sample_uv else model.face_rgb[faces]
        samples.append(colors)
        per_view.append((faces, axes[:, 2]))
    if sum(map(len, samples)) == 0:
        return []
    _, labels = engine._cluster(np.concatenate(samples), 2)
    dominant = np.bincount(labels).argmax()
    cursor = 0
    votes = np.zeros((len(DIRECTIONS), len(mesh.faces)), dtype=int)
    normals = mesh.face_normals
    for i, (faces, outward) in enumerate(per_view):
        minor = labels[cursor:cursor + len(faces)] != dominant
        cursor += len(faces)
        # Exclude grazing and back-facing first hits.
        selected = faces[minor]
        selected = selected[normals[selected] @ outward >= .25]
        votes[i] = np.bincount(selected, minlength=len(mesh.faces))
    hits = votes.max(axis=0)
    remaining = np.flatnonzero(hits).tolist()
    remaining.sort(key=lambda i: (-hits[i], i))
    result = []
    limit = np.cos(np.deg2rad(5))
    for _ in range(64):
        if not remaining or len(result) >= 8:
            break
        seed = remaining[0]
        same = normals[remaining] @ normals[seed] >= limit
        group = np.asarray(remaining)[same]
        remaining = np.asarray(remaining)[~same].tolist()
        area = float(votes[:, group].sum(axis=1).max() * pitch**2)
        if area < 4:
            continue
        axis = np.average(normals[group], axis=0, weights=hits[group])
        result.append((axis / np.linalg.norm(axis), area))
    return result


def compare(model, pitch, expected, sample_uv):
    axes = discover(model, pitch, sample_uv=sample_uv)
    errs = [min((angular_error(axis, ref) for axis, _ in axes), default=None) for ref in expected]
    return dict(proposals=len(axes), matched=sum(e is not None and e < .1 for e in errs),
                worst_error_deg=None if None in errs else max(errs),
                extra=sum(all(angular_error(axis, ref) >= .1 for ref in expected) for axis, _ in axes),
                minimum_area_mm2=min((area for _, area in axes), default=None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    tilts = (0, 30, 55)
    for shear in (0, 25, 45):
        for tilt, spin in zip(tilts, (0, 31, 63)):
            for paint_side in (False, True):
                path = args.output / f"shear-{shear}-tilt-{tilt}-spin-{spin}-side-{paint_side}.glb"
                generate(path, tilt, shear_deg=shear, spin_deg=spin, paint_side=paint_side)
                model = load_model(path, capture_uv=True)
                rotation = trimesh.transformations.rotation_matrix(np.deg2rad(spin), [0, 0, 1])[:3, :3]
                expected = [rotation @ n for n in list(normal_views(shear, tilt).values())[:1 + paint_side]]
                for pitch in (.4, .25):
                    for mode in ("centroid", "uv"):
                        row = dict(shear_deg=shear, tilt_deg=tilt, spin_deg=spin, side_painted=paint_side,
                                   grid_mm=pitch, mode=mode, sha256=sha256(path.read_bytes()).hexdigest(),
                                   **compare(model, pitch, expected, sample_uv=mode == "uv"))
                        print(row, flush=True)
                        rows.append(row)
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
