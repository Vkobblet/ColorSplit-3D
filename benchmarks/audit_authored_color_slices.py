"""Slice original separated socket controls on a standalone A1; audit axial toolpaths."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh

from audit_authored_color_parts import CASES, EPS, exact_box_paths, separate_flat_colors
from audit_curved_pocket_orientation import from_sliced
from audit_shallow_inlay_slices import slice_part
from colorsplit import engine
from colorsplit.io import load_model


def count_box_crossings(moves, low, high, pad=.02):
    """Count segments entering the open box inset; endpoint-only tangency does not count."""
    segments = np.asarray(moves, dtype=float).reshape(-1, 2, 3)
    start, stop = segments[:, 0], segments[:, 1]
    lo, hi = np.asarray(low, dtype=float) + pad, np.asarray(high, dtype=float) - pad
    if np.any(hi <= lo) or not np.isfinite(segments).all():
        raise ValueError("invalid box or toolpath")
    enter, leave = np.zeros(len(start)), np.ones(len(start))
    okay = np.ones(len(start), dtype=bool)
    for axis in range(3):
        a = start[:, axis]
        d = stop[:, axis] - a
        live = abs(d) > 1e-10
        okay &= live | ((a > lo[axis]) & (a < hi[axis]))
        t0, t1 = (lo[axis]-a[live])/d[live], (hi[axis]-a[live])/d[live]
        enter[live] = np.maximum(enter[live], np.minimum(t0, t1))
        leave[live] = np.minimum(leave[live], np.maximum(t0, t1))
    return int(np.count_nonzero(okay & (leave-enter > 1e-9)))


def stage(path, mesh):
    frame = np.eye(4)
    frame[2, 3] = mesh.bounds[0, 2]
    posed = mesh.copy().apply_transform(np.linalg.inv(frame))
    path.write_bytes(posed.export(file_type="stl"))
    recovered = trimesh.load_mesh(path).apply_transform(frame)
    if (not engine._one(recovered) or not np.allclose(mesh.bounds, recovered.bounds, atol=1e-5, rtol=0)
            or abs(recovered.volume - mesh.volume) > .001):
        raise ValueError("STL staging changed dimensions or volume")
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cases", "orca", "presets", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest_path = Path(__file__).with_name("authored_color_parts_results.csv")
    with manifest_path.open(newline="", encoding="utf-8") as file:
        hashes = {r["case"]: r["source_sha256"] for r in csv.DictReader(file) if r["format"] == "glb"}
    rows, seen_insert = [], None
    for case in CASES:
        path = args.cases / (case + ".glb")
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != hashes[case]:
            raise ValueError("authored source hash changed")
        host, insert = separate_flat_colors(load_model(path))
        lo, hi = insert.bounds
        top = hi.copy()
        top[2] = host.bounds[1, 2] + .5
        blocked = exact_box_paths(host, insert)["+Z"] > EPS
        for role, part in (("host", host), ("insert", insert)):
            stl = output / f"{case}-{role}.stl"
            restore = stage(stl, part)
            part_sha = sha256(stl.read_bytes()).hexdigest()
            if role == "insert":
                if seen_insert is not None:
                    if seen_insert != part_sha:
                        raise ValueError("fixture inserts are not byte-identical")
                    continue
                seen_insert = part_sha
            for nozzle in (.2, .4):
                target = output / f"{case}-{role}-{nozzle}"
                result = slice_part(args.orca.resolve(), args.presets.resolve(), stl, target,
                                    nozzle=nozzle, supports=False)
                row = dict(case=case, part=role, nozzle_mm=nozzle, supports=False,
                           source_sha256=digest, nominal_side_gap_mm=CASES[case][0],
                           original_axial_interference=blocked, **result)
                if result["supplied_input_sha256"] != part_sha:
                    raise ValueError("unexpected sliced input")
                if role == "host" and result["status"] != "refused":
                    paths = from_sliced(target, stl, restore)
                    row.update({f"{k}_nominal_insert_hits":count_box_crossings(v, lo, hi)
                                for k,v in paths.items()})
                    row.update({f"{k}_nominal_upward_sweep_hits":count_box_crossings(v, lo, top)
                                for k,v in paths.items()})
                print(row, flush=True)
                rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
