"""Probe inlay diagnostics on a rigidly tilted, closed two-island GLB."""

import argparse
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from colorsplit import engine
from colorsplit.io import load_model
from colorsplit.visible_color import analyze
from texture_island_control import generate

ANGLES = (0, 5, 10, 15, 25, 45, 70, 90)
GRIDS = (.4, .25)


def trial(path, grid):
    model = load_model(path, capture_uv=True)
    source = engine._normalize(model.mesh, 48)
    host, method = engine._prepared(source, engine.Config())
    result = analyze(model, size=48, pitch=grid, bins=2, nozzle=.4, sample_uv=True,
                     auto_inlays=True)
    t = result["inlay_trial"]
    v = result["views"]
    return dict(sha256=sha256(path.read_bytes()).hexdigest(), host=method,
                volume_mm3=None if host is None else float(host.volume),
                faces=len(model.mesh.faces), grid=grid, reason=t["reason"],
                candidates=sum(x["candidate_count"] for x in v),
                relief_refusals=sum(x["rejected_by_first_reason"].get("deep_surface_relief", 0) for x in v),
                extraction_orders=len(t.get("extraction_orders", [])),
                digital_pair=bool(t["passed"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for angle, grid in product(ANGLES, GRIDS):
        path = args.output / f"tilt-{angle}.glb"
        if grid == GRIDS[0]:
            generate(path, tilt_deg=angle)
        row = dict(tilt_deg=angle, **trial(path, grid))
        rows.append(row)
        print(json.dumps(row), flush=True)
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        w = csv.DictWriter(file, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
