"""Audit whether already modeled color components remain separable after import."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import zipfile
from types import SimpleNamespace

import numpy as np
import trimesh

from colorsplit import body_audit, engine
from colorsplit.export import assembly_3mf
from colorsplit.io import load_model

CASES = {"open_025": (.25, False), "open_010": (.10, False),
         "tangent": (0., False), "interfering": (-.10, False),
         "enclosed_vented": (.25, True)}
COLORS = ((32, 132, 218), (235, 87, 52))
DIRECTIONS = {f"{sign}{axis}": np.eye(3)[i] * factor
              for i, axis in enumerate("XYZ") for sign, factor in (("+", 1), ("-", -1))}
EPS = 1e-5


def box(lo, hi):
    lo, hi = np.asarray(lo), np.asarray(hi)
    return trimesh.creation.box(extents=hi-lo).apply_translation((lo+hi)/2)


def fixture(name):
    gap, trapped = CASES[name]
    q = 2 + gap
    blank = box((-8, -8, 0), (8, 8, 12))
    cavity = box((-q, -q, 3), (q, q, 9 if trapped else 13))
    cutters = [cavity]
    if trapped:
        cutters.append(box((1, -.3, 5), (9, .3, 5.6)))
    host = engine._bool("difference", blank, *cutters)
    insert = box((-2, -2, 3.35), (2, 2, 7.35))
    if not all(engine._one(m) for m in (host, insert)):
        raise ValueError(f"{name}: fixture must have two standalone solids")
    return host, insert


def author(path, parts):
    if path.suffix == ".3mf":
        raw = assembly_3mf([
            SimpleNamespace(mesh=m, color=c, name=f"original-{i}") for i,(m,c) in enumerate(zip(parts, COLORS))
        ])
        # Pin package metadata so the geometry fixture SHA is reproducible.
        with zipfile.ZipFile(io.BytesIO(raw)) as source, zipfile.ZipFile(path, "w") as out:
            for name in source.namelist():
                out.writestr(zipfile.ZipInfo(name), source.read(name))
        return
    scene = trimesh.Scene()
    for i, (part, color) in enumerate(zip(parts, COLORS)):
        mesh = part.copy()
        mesh.visual.vertex_colors = np.tile([*color, 255], (len(mesh.vertices), 1))
        v = mesh.vertices.copy()
        mesh.vertices = v[:, [0, 2, 1]] / [1000, 1000, -1000]
        scene.add_geometry(mesh, node_name=f"component-{i}", geom_name=f"original-{i}")
    path.write_bytes(scene.export(file_type="glb"))


def separate_flat_colors(model):
    items = []
    for color in np.unique(model.face_rgb, axis=0):
        mesh = model.mesh.submesh([(model.face_rgb == color).all(axis=1)], append=True, repair=False)
        mesh.merge_vertices(merge_tex=True, merge_norm=True)
        if not engine._one(mesh):
            raise ValueError("fixture color no longer identifies one exact solid")
        items.append(mesh)
    if len(items) != 2:
        raise ValueError("fixture must still have distinct RGB assignments")
    return tuple(sorted(items, key=lambda p: p.volume, reverse=True))


def exact_box_paths(host, insert):
    """For an axis-aligned box and straight axis translation the sweep is exactly one box."""
    lo, hi = insert.bounds
    if not np.isclose(np.prod(hi-lo), insert.volume, rtol=1e-7, atol=1e-5):
        raise ValueError("sweep is exact only for the rectangular control")
    travel = np.ceil(max(host.extents)) + 2.
    return {k: engine._intersect(host, box(np.minimum(lo,lo+travel*v), np.maximum(hi,hi+travel*v)))
            for k,v in DIRECTIONS.items()}


def audit_case(path, name):
    parts = fixture(name)
    author(path, parts)
    model = load_model(path)
    host, insert = separate_flat_colors(model)
    for original, returned in zip(parts, (host, insert)):
        if (not np.allclose(original.bounds, returned.bounds, atol=1e-5, rtol=0)
                or abs(original.volume - returned.volume) > .001):
            raise ValueError("fixture went out of original physical frame on import")
    report = body_audit.audit(path, target_mm=16., check_assembly=True)
    split = engine.split(model, engine.Config(target_mm=16.))
    trial = report.get("assembly_trial") or {}
    paths = exact_box_paths(host, insert)
    return dict(case=name, format=path.suffix[1:], source_sha256=sha256(path.read_bytes()).hexdigest(),
                nominal_side_gap_mm=CASES[name][0], color_solids=2, source_groups=len(report["source_groups"]),
                audit_candidate_groups=sum("candidate_volume_mm3" in p for p in report["source_groups"]),
                static_overlap_mm3=engine._intersect(host, insert),
                exact_nominal_free_axes=" ".join(k for k,v in paths.items() if v <= EPS),
                z_swept_overlap_mm3=paths["+Z"],
                diagnostic_certified_order=json.dumps(trial.get("certified_digital_extraction_order")),
                diagnostic_sampled_only_order=json.dumps(trial.get("sampled_extraction_order_not_certified")),
                diagnostic_trim_mm3=trial.get("trimmed_volume_mm3"),
                split_status=split.report.get("status"), split_reason=split.report.get("reason"),
                split_parts=len(split.parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    checkout = args.source_tree.resolve()
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src"):
        parser.error("point PYTHONPATH to the target checkout's src")
    if subprocess.check_output(["git", "-C", str(checkout), "status", "--porcelain", "--", "src"]):
        parser.error("target checkout has modified source files")
    tree = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "HEAD^{tree}"], text=True).strip()
    args.work.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in CASES:
        for ext in ("glb", "3mf"):
            row = audit_case(args.work / f"{name}.{ext}", name)
            rows.append(dict(beta_tree=tree, **row))
            print(row, flush=True)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
