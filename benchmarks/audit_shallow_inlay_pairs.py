"""QA comparison of existing 0.7/0.5 mm cut depths on local-frame pairs."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np

from audit_local_frame_inlay_pair import combine, local_cut
from audit_multiface_texture_islands import generate
from audit_painted_normal_discovery import discover
from audit_skew_texture_islands import face_rotation
from colorsplit import engine
from colorsplit.io import load_model
from colorsplit.texture_samples import gather
from colorsplit.visible_color import _raster


def color_witness(model, parts, axis, pitch=.2):
    """Sample source paint and assembled first hits on one registered raster."""
    view = face_rotation(axis)[:3, :3].T
    ids, depth, origin, bary = _raster(model.mesh, view, pitch, corner_weights=True)
    mask = ids >= 0
    source = gather(model, ids[mask], bary[mask], {})
    is_blue = source[:, 2] > source[:, 0]
    facing = (model.mesh.face_normals[ids[mask]] @ axis) >= .996
    grid = origin, ids.shape[::-1]
    layers = np.stack([_raster(part, view, pitch, grid=grid)[1][mask] for part in parts])
    top = layers.max(axis=0)
    near = abs(top-depth[mask]) <= .08
    # Prefer host at ties to avoid counting a coincident insert as color.
    blue = (layers.argmax(axis=0) != 0) & near
    return (int(np.count_nonzero(is_blue & facing)), int(np.count_nonzero(is_blue & facing & blue)),
            int(np.count_nonzero(~is_blue & facing & blue)))


def probe(model, pitch, depths):
    axes = tuple(axis for axis, _ in discover(model, pitch))
    if len(axes) != 2:
        return dict(reason="expected_two_axis_proposals", proposals=len(axes))
    cuts = []
    for axis, depth in zip(axes, depths, strict=True):
        try:
            cuts.append(local_cut(model, axis, pitch, cut_depth=depth))
        except ValueError as exc:
            return dict(reason="single_cut_refused", detail=str(exc), cuts=len(cuts))
    row = dict(cuts=2, **combine(*cuts, axes))
    if row["reason"] == "nominal_only":
        final = engine._bool("intersection", cuts[0][0], cuts[1][0])
        parts = (final, cuts[0][1], cuts[1][1])
        a, b = [color_witness(model, parts, axis) for axis in axes]
        row.update(blue_samples=a[0]+b[0], retained_blue=a[1]+b[1], extra_blue=a[2]+b[2])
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
    for shear, tilt, spin, edge in ((25, 0, 0, None), (45, 37, 29, None), (25, 0, 0, 2),
                                    (25, 0, 0, 4), (32, 19, 24, 4)):
        path = args.output / f"shear-{shear}-tilt-{tilt}-spin-{spin}-edge-{edge}.glb"
        generate(path, tilt, shear_deg=shear, spin_deg=spin, edge_texels=edge)
        model = load_model(path, capture_uv=True)
        for pitch in (.4, .25):
            for depths in ((.7, .7), (.5, .5), (.7, .5), (.5, .7)):
                row = dict(shear_deg=shear, tilt_deg=tilt, spin_deg=spin, edge_texels=edge,
                           grid_mm=pitch, depth_first_mm=depths[0], depth_second_mm=depths[1],
                           sha256=sha256(path.read_bytes()).hexdigest(), **probe(model, pitch, depths))
                print(row, flush=True)
                rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
