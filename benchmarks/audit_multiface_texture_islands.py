"""QA comparison of common and per-part extraction axes on a two-face GLB."""

import argparse
import csv
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image
import trimesh

from audit_aligned_texture_islands import panel_frame, sweep
from colorsplit import auto_inlays, engine
from colorsplit.io import load_model
from colorsplit.visible_color import analyze


def generate(path, tilt, *, shear_deg=0., spin_deg=0., paint_side=True, edge_texels=None):
    if edge_texels is not None and (type(edge_texels) is not int or not 0 <= edge_texels <= 5):
        raise ValueError("use an edge setback of 0–5 texture texels")
    if not np.isfinite(shear_deg) or abs(shear_deg) > 45:
        raise ValueError("use finite shear within 45 degrees")
    box = trimesh.creation.box(extents=[48., 36., 8.])
    xyz = box.vertices
    sheared = box.copy()
    if shear_deg:
        sheared.vertices[:, 1] += xyz[:, 2] * np.tan(np.deg2rad(shear_deg))
    rotated = sheared.apply_transform(trimesh.transformations.rotation_matrix(
        np.deg2rad(tilt), [1, 0, 0])).vertices
    if spin_deg:
        rotated = trimesh.transformations.transform_points(
            rotated, trimesh.transformations.rotation_matrix(np.deg2rad(spin_deg), [0, 0, 1]))
    vertices = rotated[:, [0, 2, 1]] / 1000
    vertices[:, 2] *= -1
    scene = trimesh.Scene()
    top = box.face_normals[:, 2] > .99
    side = box.face_normals[:, 1] > .99
    for name, mask, axes, dims, pixel_size in (
        ("top", top, [0, 1], [48, 36], [120, 90]),
        ("side", side, [0, 2], [48, 8], [120, 20]),
        ("host", ~(top | side), [0, 1], [48, 36], [120, 90]),
    ):
        w, h = pixel_size
        im = np.full((h, w, 3), [220, 32, 24], dtype=np.uint8)
        if name == "top" or (name == "side" and paint_side):
            x = 20 if name == "top" else 85
            y = h // 2 - 7
            if edge_texels is not None:
                x, y = 42, edge_texels
            im[y:y+15, x:x+15] = [24, 48, 220]
        mesh = trimesh.Trimesh(vertices, box.faces[mask], process=False)
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=xyz[:, axes] / dims + .5,
            material=trimesh.visual.material.PBRMaterial(baseColorTexture=Image.fromarray(im)))
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    path.write_bytes(scene.export(file_type="glb"))


def probe(path, grid, align):
    model = load_model(path, capture_uv=True)
    if align:
        mesh, inverse, normal = panel_frame(model.mesh)
    else:
        mesh, normal = model.mesh, np.array([0., 0., 1.])
        anchor = np.array([*mesh.bounds.mean(axis=0)[:2], mesh.bounds[0, 2]])
        scale = max(mesh.extents) / 48.
        inverse = trimesh.transformations.translation_matrix(anchor) @ np.diag([scale, scale, scale, 1])
    captured = []
    original = auto_inlays.choose_two

    def observe(*args, **kwargs):
        result = original(*args, **kwargs)
        captured.append(result[1])
        return result

    with patch.object(auto_inlays, "choose_two", observe):
        result = analyze(replace(model, mesh=mesh), size=48, pitch=grid, bins=2,
                         nozzle=.4, sample_uv=True, auto_inlays=True)
    trial = result["inlay_trial"]
    row = dict(reason=trial["reason"],
               views=" ".join(v["direction"] for v in result["views"] if v["candidate_count"]),
               directions="", common_mm3=None, common_sample_mm3=None,
               per_part_mm3=None, per_part_sample_mm3=None)
    if not trial["passed"]:
        return row
    if len(captured) != 1 or len(captured[0]) != 3:
        raise ValueError("unexpected part capture")
    names = trial["selected_patches"]
    axes = tuple(inverse[:3,:3] @ np.eye(3)["XYZ".index(s[1])] * (1 if s[0] == "+" else -1)
                 for s in names)
    axes = tuple(axis / np.linalg.norm(axis) for axis in axes)
    parts = [p.copy().apply_transform(inverse) for p in captured[0]]
    common = sweep(parts, normal)
    directed = sweep(parts, axes)
    row.update(directions=" ".join(names),
               common_mm3=max(r["envelope_max_mm3"] for r in common),
               common_sample_mm3=max(r["sampled_max_mm3"] for r in common),
               per_part_mm3=max(r["envelope_max_mm3"] for r in directed),
               per_part_sample_mm3=max(r["sampled_max_mm3"] for r in directed))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for tilt in (0, 15, 25, 45, 70):
        path = args.output / f"multiface-{tilt}.glb"
        generate(path, tilt)
        for grid in (.4, .25):
            for align in (False, True):
                row = dict(tilt=tilt, grid=grid, aligned=align, sha256=sha256(path.read_bytes()).hexdigest(),
                           **probe(path, grid, align))
                rows.append(row)
                print(row, flush=True)
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
