"""Measure axial patch screening on skewed two-face texture controls."""

import argparse
import csv
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh

from audit_multiface_texture_islands import generate
from colorsplit import engine
from colorsplit.io import load_model
from colorsplit.visible_color import analyze


def normal_views(shear_deg, tilt_deg):
    """Use known fixture normals as an oracle, not inferred production axes."""
    a, b = np.deg2rad([shear_deg, tilt_deg])
    rotation = trimesh.transformations.rotation_matrix(b, [1, 0, 0])[:3, :3]
    return {"top": rotation @ [0., 0., 1.],
            "side": rotation @ [0., np.cos(a), -np.sin(a)]}


def face_rotation(normal):
    axis = np.cross(normal, [0., 0., 1.])
    length = np.linalg.norm(axis)
    dot = float(normal[2])
    if length <= 1e-10 and dot < 0:
        matrix = trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    elif length <= 1e-10:
        matrix = np.eye(4)
    else:
        matrix = trimesh.transformations.rotation_matrix(np.arctan2(length, dot), axis)
    return matrix


def face_frame(mesh, normal):
    return mesh.copy().apply_transform(face_rotation(normal))


def measure(path, shear_deg, tilt_deg, pitch):
    model = load_model(path, capture_uv=True)
    host, method = engine._prepared(model.mesh, engine.Config())
    if method != "weld_manifold" or host is None or abs(host.volume - 13824) > .005:
        raise ValueError("expected the original closed host and unchanged volume")
    normals = normal_views(shear_deg, tilt_deg)
    for view, n in {"world": None, **normals}.items():
        mesh = model.mesh if n is None else face_frame(model.mesh, n)
        report = analyze(replace(model, mesh=mesh), size=48, pitch=pitch, bins=2, nozzle=.4,
                         sample_uv=True, auto_inlays=True)
        directions = report["views"]
        forward = next(v for v in directions if v["direction"] == "+Z")
        trial = report["inlay_trial"]
        yield dict(shear_deg=shear_deg, tilt_deg=tilt_deg, grid_mm=pitch, frame=view,
                   sha256=sha256(path.read_bytes()).hexdigest(),
                   reason=trial["reason"], candidate_directions=" ".join(
                       v["direction"] for v in directions if v["candidate_count"]),
                   candidates=sum(v["candidate_count"] for v in directions),
                   forward_candidates=forward["candidate_count"],
                   forward_candidate_mm2=forward["candidate_pixels"] * pitch**2,
                   relief_rejections=sum(v["rejected_by_first_reason"].get("deep_surface_relief", 0)
                                         for v in directions))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for shear in (0, 5, 15, 25, 35, 45):
        for tilt in (0, 30):
            path = args.output / f"shear-{shear}-tilt-{tilt}.glb"
            generate(path, tilt, shear_deg=shear)
            for pitch in (.4, .25):
                for row in measure(path, shear, tilt, pitch):
                    rows.append(row)
                    print(row, flush=True)
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
