"""Stage original shallow-inlay QA fixture meshes, not a product print bundle."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import trimesh

from audit_aligned_texture_islands import sweep
from audit_local_frame_inlay_pair import combine, local_cut
from audit_multiface_texture_islands import generate
from audit_painted_normal_discovery import discover
from audit_shallow_inlay_pairs import color_witness
from audit_skew_texture_islands import face_rotation
from colorsplit import engine
from colorsplit.io import load_model


def bed_frame(mesh, normal):
    rotation = face_rotation(normal)
    oriented = mesh.copy().apply_transform(rotation)
    anchor = np.array([*oriented.bounds.mean(axis=0)[:2], oriented.bounds[0, 2]])
    return (oriented.apply_translation(-anchor),
            np.linalg.inv(rotation) @ trimesh.transformations.translation_matrix(anchor))


def stage(source, directory, depths):
    """Refuse invalid individual mesh outputs before any slicer artifact is staged."""
    model = load_model(source, capture_uv=True)
    directions = tuple(axis for axis, _ in discover(model, .25))
    if len(directions) != 2:
        return dict(status="no_axis_pair")
    cuts = [local_cut(model, axis, .25, cut_depth=depth)
            for axis, depth in zip(directions, depths, strict=True)]
    assembled = combine(*cuts, directions)
    if assembled["reason"] != "nominal_only":
        return dict(status="joint_refused", **assembled)
    parts = engine._bool("intersection", cuts[0][0], cuts[1][0]), cuts[0][1], cuts[1][1]
    info, restored, payloads = [], [], []
    for name, part, axis in zip(("host", "insert-a", "insert-b"), parts,
                                (np.array([0., 0., 1.]), *directions)):
        bed, inverse = bed_frame(part, axis)
        data = trimesh.exchange.stl.export_stl(bed)
        new = trimesh.load(BytesIO(data), file_type="stl", force="mesh")
        ok = (engine._one(new) and np.all(new.area_faces > 0) and
              np.allclose(bed.bounds, new.bounds, rtol=0, atol=1e-5) and
              np.isclose(bed.volume, new.volume, rtol=1e-4, atol=1e-6))
        info.append(dict(name=name, valid_round_trip=bool(ok), sha256=sha256(data).hexdigest(),
                         dimensions_mm=new.extents.tolist(), volume_mm3=float(new.volume),
                         bed_to_world=inverse.tolist()))
        restored.append(new.apply_transform(inverse))
        payloads.append(data)
    if not all(p["valid_round_trip"] for p in info):
        return dict(status="invalid_stl_round_trip", parts=info)
    static = max(engine._intersect(restored[i], restored[j]) for i,j in ((0,1),(0,2),(1,2)))
    motions = sweep(restored, directions)
    max_bound = max(x["envelope_max_mm3"] for x in motions)
    max_sample = max(x["sampled_max_mm3"] for x in motions)
    if max(static, max_bound, max_sample) > 1e-5:
        return dict(status="round_trip_overlap", static_mm3=static, bound_mm3=max_bound,
                    sample_mm3=max_sample, parts=info)
    paint = [color_witness(model, restored, axis) for axis in directions]
    directory.mkdir(parents=True, exist_ok=True)
    for record, payload in zip(info, payloads):
        (directory / (record["name"] + ".stl")).write_bytes(payload)
    return dict(status="qa_staged", parts=info, static_mm3=static, bound_mm3=max_bound,
                sample_mm3=max_sample, paint=paint, physical_print_verified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    source = args.output / "fixture.glb"
    generate(source, 0, shear_deg=25, edge_texels=4)
    for name, depths in (("both-shallow", (.5, .5)), ("mixed", (.7, .5))):
        report = stage(source, args.output / name, depths)
        text = json.dumps(report, indent=2)
        (args.output / (name + ".json")).write_text(text, encoding="utf-8")
        print(name, report["status"], flush=True)


if __name__ == "__main__":
    main()
