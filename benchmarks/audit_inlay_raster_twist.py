"""QA sensitivity of local pocket geometry to raster orientation at fixed scale."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

from audit_blind_edge_inlay_pair import probe
from audit_multiface_texture_islands import generate
from colorsplit import engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    # Isolate twists on successful and previously refused wide, narrow and
    # edge-touching controls; discovery always runs on the unchanged source.
    for shear, tilt, spin, edge in ((25, 0, 0, None), (45, 37, 29, None),
                                    (25, 0, 0, 2), (25, 0, 0, 4), (25, 0, 0, 0)):
        path = args.output / f"shear-{shear}-tilt-{tilt}-spin-{spin}-edge-{edge}.glb"
        generate(path, tilt, shear_deg=shear, spin_deg=spin, edge_texels=edge)
        for pitch in (.4, .25):
            for twist in (0, 15, 30, 45, 60, 75):
                row = dict(shear_deg=shear, tilt_deg=tilt, spin_deg=spin, edge_texels=edge,
                           grid_mm=pitch, twist_deg=twist,
                           sha256=sha256(path.read_bytes()).hexdigest(),
                           **probe(path, pitch, twist_deg=twist))
                print(row, flush=True)
                rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
