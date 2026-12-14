"""QA attribution of pocket-floor deficit before and after a geometry cut."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch


import audit_local_frame_inlay_pair as local
from audit_multiface_texture_islands import generate
from audit_painted_normal_discovery import discover
from colorsplit import engine, local_inlays
from colorsplit.io import load_model


def floor_attribution(source, cut, floor, *, measured_after=None):
    target = float(floor.volume)
    before = engine._intersect(source, floor)
    after = engine._intersect(cut, floor) if measured_after is None else measured_after
    return dict(target_floor_mm3=target, present_before_mm3=before, present_after_mm3=after,
                missing_in_source_mm3=max(0., target-before), removed_by_cut_mm3=max(0., before-after),
                after_minus_before_mm3=after-before)


def capture_cut(model, normal, pitch, twist):
    core_carve = local_inlays.carve_patch
    columns = local_inlays._columns
    intersect = local_inlays._intersect
    evidence = {}
    floors = []

    def watch_columns(mask, origin, pitch, low, high, axes):
        result = columns(mask, origin, pitch, low, high, axes)
        if abs((high - low) - .8) < 1e-10:
            floors.append(result)
        return result

    def watch_carve(source, base, *args, **kwargs):
        def watch_intersect(body, other):
            value = intersect(body, other)
            if floors and other is floors[-1]:
                evidence.update(floor_attribution(source, body, other, measured_after=value))
            return value
        with patch.object(local_inlays, "_columns", watch_columns), \
             patch.object(local_inlays, "_intersect", watch_intersect):
            result = core_carve(source, base, *args, **kwargs)
        evidence["carve_reason"] = result[0]["reason"]
        return result

    with patch.object(local, "carve_patch", watch_carve):
        try:
            parts = local.local_cut(model, normal, pitch, twist_deg=twist)
        except ValueError as exc:
            return dict(evidence, outcome=evidence.get("carve_reason", str(exc))), None
    return dict(evidence, outcome="single_carve_accepted"), parts


def cases(path, pitch, twist):
    model = load_model(path, capture_uv=True)
    source, method = engine._prepared(model.mesh, engine.Config())
    if method != "weld_manifold":
        raise ValueError("fixture must be closed without repair")
    proposals = discover(model, pitch)
    if len(proposals) != 2:
        raise ValueError("expected two discovered directions")
    normals = tuple(axis for axis, _ in proposals)
    cuts = []
    for i, normal in enumerate(normals):
        report, parts = capture_cut(model, normal, pitch, twist)
        cuts.append(parts)
        yield dict(axis=i+1, axis_z=float(normal[2]), stage="single", **report)
    if all(cut is not None for cut in cuts):
        final = engine._bool("intersection", cuts[0][0], cuts[1][0])
        if not engine._one(final):
            raise ValueError("fixture produced an invalid joint host")
        for i, (body, _, floor) in enumerate(cuts):
            yield dict(axis=i+1, axis_z=float(normals[i][2]), stage="joint",
                       outcome="joint_floor_measured",
                       **floor_attribution(source, final, floor),
                       during_second_mm3=max(0., engine._intersect(body, floor)
                                             - engine._intersect(final, floor)))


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
                                    (25, 0, 0, 4), (35, 18, 19, 3)):
        path = args.output / f"shear-{shear}-tilt-{tilt}-spin-{spin}-edge-{edge}.glb"
        generate(path, tilt, shear_deg=shear, spin_deg=spin, edge_texels=edge)
        for pitch in (.4, .25):
            for twist in (0, 30):
                for record in cases(path, pitch, twist):
                    row = dict(shear_deg=shear, tilt_deg=tilt, spin_deg=spin, edge_texels=edge,
                               grid_mm=pitch, twist_deg=twist, sha256=sha256(path.read_bytes()).hexdigest(),
                               **record)
                    print(row, flush=True)
                    rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
