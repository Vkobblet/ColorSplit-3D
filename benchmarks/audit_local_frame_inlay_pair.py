"""QA-only assembly of two independently carved local-frame pockets."""

import argparse
import csv
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import numpy as np
import trimesh

from audit_aligned_texture_islands import sweep
from audit_multiface_texture_islands import generate
from audit_skew_texture_islands import face_rotation, normal_views
from colorsplit import auto_inlays, engine
from colorsplit.io import load_model
from colorsplit.local_inlays import carve_patch
from colorsplit.visible_color import analyze


def raster_frame(mesh, normal, twist_deg=0.):
    if not np.isfinite(twist_deg) or abs(twist_deg) > 360:
        raise ValueError("use a finite local raster twist within 360 degrees")
    matrix = face_rotation(normal)
    turned = mesh.copy().apply_transform(matrix)
    scale = max(turned.extents) / 48.
    if twist_deg:
        twist = trimesh.transformations.rotation_matrix(np.deg2rad(twist_deg), [0, 0, 1])
        turned.apply_transform(twist)
        matrix = twist @ matrix
    anchor = np.array([*turned.bounds.mean(axis=0)[:2], turned.bounds[0, 2]])
    restore = (np.linalg.inv(matrix) @ trimesh.transformations.translation_matrix(anchor)
               @ np.diag([scale, scale, scale, 1]))
    # Preserve the physical scale of the zero-twist frame despite new AABB extents.
    return turned, 48. if not twist_deg else max(turned.extents) / scale, restore


def local_cut(model, normal, pitch, *, twist_deg=0., cut_depth=.7):
    mesh, size, restore = raster_frame(model.mesh, normal, twist_deg)
    captured = []

    def observe(host, candidates, **kwargs):
        captured.append((host, [c.patch for c in candidates if c.name.startswith("+Z:")]))
        return dict(passed=False, reason="qa_single_view_capture"), (), ()

    with patch.object(auto_inlays, "choose_two", observe):
        analyze(replace(model, mesh=mesh), size=size, pitch=pitch, bins=2, nozzle=.4,
                sample_uv=True, auto_inlays=True)
    if len(captured) != 1 or len(captured[0][1]) != 1:
        raise ValueError("fixture must expose exactly one forward patch in each frame")
    host, patches = captured[0]
    info, base, insert, floor = carve_patch(host, host, patches[0], cut_depth=cut_depth, min_insert_core=.45)
    if not info["passed"]:
        raise ValueError(info["reason"])
    return tuple(m.copy().apply_transform(restore) for m in (base, insert, floor))


def combine(first, second, normals):
    """Intersection of cut bodies is the original solid minus both pockets."""
    base = engine._bool("intersection", first[0], second[0])
    parts = (base, first[1], second[1])
    if not all(engine._one(p) for p in parts):
        return dict(reason="invalid_solid")
    overlap = max(engine._intersect(parts[i], parts[j]) for i, j in ((0, 1), (0, 2), (1, 2)))
    floor_loss = max(max(0., cut[2].volume - engine._intersect(base, cut[2]))
                     for cut in (first, second))
    row = dict(reason="static_overlap", overlap_mm3=overlap, floor_loss_mm3=float(floor_loss))
    if overlap > 1e-5:
        return row
    if floor_loss > 1e-4:
        return dict(row, reason="core_floor_loss")
    motions = sweep(parts, normals)
    sample, bound = (max(m[k] for m in motions) for k in ("sampled_max_mm3", "envelope_max_mm3"))
    return dict(row, reason="nominal_only" if max(sample, bound) <= 1e-5 else "path_not_certified",
                sampled_mm3=sample, bound_mm3=bound, motions=len(motions))


def probe(path, shear_deg, tilt_deg, pitch):
    model = load_model(path, capture_uv=True)
    axes = tuple(normal_views(shear_deg, tilt_deg).values())
    cuts = tuple(local_cut(model, n, pitch) for n in axes)
    actual = combine(*cuts, axes)
    negative = combine(cuts[0], cuts[0], (axes[0], axes[0]))
    return dict(actual, duplicate_reason=negative["reason"], duplicate_overlap_mm3=negative["overlap_mm3"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for shear in (25, 35, 45):
        for tilt in (0, 30):
            path = args.output / f"shear-{shear}-tilt-{tilt}.glb"
            generate(path, tilt, shear_deg=shear)
            for pitch in (.4, .25):
                row = dict(shear_deg=shear, tilt_deg=tilt, grid_mm=pitch,
                           sha256=sha256(path.read_bytes()).hexdigest(),
                           **probe(path, shear, tilt, pitch))
                print(row, flush=True)
                rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
