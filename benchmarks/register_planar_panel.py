"""Fit and verify rectangular registration keys on a planar color panel."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import trimesh as tr

from colorsplit.clearance_pocket import DIRECTIONS, _CUT_MARGIN, _frame, _pocket_deviation
from colorsplit.engine import Config, OVERLAP_TOL_MM3, _one, _sample
from colorsplit.export import _positive_face_areas
from colorsplit.face_sweep import boolean64, face_envelope

_EMBED_MM = .20


def fit_panel_registration(host, panel, direction, keys, *, gap=.1):
    """Return the keyed panel, pocketed host, clearance envelope and audit."""
    keys = np.asarray(keys, dtype=float)
    if (keys.ndim != 2 or keys.shape[1] != 5 or not 1 <= len(keys) <= 4
            or not np.isfinite(keys).all() or np.any(keys[:, 2:] <= 0)):
        raise ValueError("Expected one to four finite keys with positive width, length and depth.")
    if direction not in DIRECTIONS or not np.isfinite(gap) or not .10 <= gap <= .40:
        raise ValueError("Expected an axial direction and a clearance from 0.10 to 0.40 mm.")
    if not all(_one(mesh) and _positive_face_areas(mesh) for mesh in (host, panel)):
        raise ValueError("Expected a closed host and a closed panel with positive face areas.")
    frame = _frame(direction)
    local = panel.vertices @ frame
    back, front = local[:, 2].min(), local[:, 2].max()
    if front - back <= _EMBED_MM:
        raise ValueError("The panel is too thin to embed the keys.")
    center = local.mean(axis=0)[:2]
    bosses = []
    for u, v, width, length, depth in keys:
        key = tr.creation.box(extents=[width, length, depth + _EMBED_MM])
        key.apply_translation([*(center + [u, v]), back + (_EMBED_MM - depth) / 2])
        key.vertices = key.vertices @ frame.T
        attached = _overlap(panel, key)
        if not np.isfinite(attached) or attached < width * length * _EMBED_MM - OVERLAP_TOL_MM3:
            raise ValueError("A key extends beyond the panel back.")
        bosses.append(key)

    keyed = boolean64("union", panel, *bosses)
    if not _one(keyed) or not _positive_face_areas(keyed):
        raise ValueError("The joined panel and registration keys are not a closed solid.")
    outside = abs(float(boolean64("difference", keyed, host).volume))
    if not np.isfinite(outside) or outside > OVERLAP_TOL_MM3:
        raise ValueError("The keyed panel extends beyond the original host.")

    top = float((host.vertices @ frame)[:, 2].max()) + 2.
    cutter = face_envelope(keyed, frame, top, gap + _CUT_MARGIN)
    retained = boolean64("difference", host, cutter)
    if not _one(retained) or not _positive_face_areas(retained):
        raise ValueError("The registered pocket does not leave a closed host.")
    sweep = face_envelope(keyed, frame, top, gap)
    seated, moving = _overlap(retained, keyed), _overlap(retained, sweep)
    if not np.isfinite([seated, moving]).all() or max(seated, moving) > OVERLAP_TOL_MM3:
        raise ValueError("The panel or its clearance envelope intersects the pocketed host.")

    assembled = boolean64("union", retained, keyed)
    samples = _sample(host, 1200, 1216)[0]
    host_shape = _pocket_deviation(host, retained, samples)
    assembled_shape = _pocket_deviation(host, assembled, samples)
    deviations = (*host_shape.values(), *assembled_shape.values())
    if any(value is None or value > Config().max_shape_error_mm for value in deviations):
        raise ValueError("The pocketed host or seated assembly exceeds the shape tolerance.")
    return keyed, retained, sweep, {
        "direction": direction,
        "gap_mm": gap,
        "cut_gap_mm": gap + _CUT_MARGIN,
        "host_shape": host_shape,
        "assembled_shape": assembled_shape,
        "seated_overlap_mm3": seated,
        "sweep_host_mm3": moving,
    }


def _overlap(first, second):
    return abs(float(boolean64("intersection", first, second).volume))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("overlay", type=Path, help="Conformed host overlay NPZ")
    parser.add_argument("panel", type=Path, help="Planar color shell NPZ")
    parser.add_argument("output", type=Path, help="New registered panel and pocket NPZ")
    parser.add_argument("--direction", choices=DIRECTIONS, required=True)
    parser.add_argument("--gap", type=float, default=.10)
    parser.add_argument("--key", type=float, nargs=5, action="append", required=True,
                        metavar=("U", "V", "WIDTH", "LENGTH", "DEPTH"),
                        help="Key dimensions and offsets from the panel vertex mean in the local frame")
    args = parser.parse_args()
    with np.load(args.overlay) as data:
        host = tr.Trimesh(data["vertices"], data["faces"], process=False)
    with np.load(args.panel) as data:
        panel = tr.Trimesh(data["vertices"], data["faces"], process=False)
        label = int(data["label"])
        normal = data["direction"]
    if not np.allclose(normal, _frame(args.direction)[:, 2], rtol=0, atol=1e-7):
        parser.error("The extraction direction must match the outward panel normal.")
    try:
        keyed, retained, sweep, report = fit_panel_registration(host, panel, args.direction, args.key, gap=args.gap)
    except ValueError as error:
        parser.error(str(error))
    with args.output.open("xb") as target:
        np.savez_compressed(target, vertices=keyed.vertices, faces=keyed.faces, label=label,
                            host_vertices=retained.vertices, host_faces=retained.faces,
                            sweep_vertices=sweep.vertices, sweep_faces=sweep.faces)
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
