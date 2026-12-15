"""QA blind normal-to-fit trial with widely spaced and edge-near paint."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path

from audit_local_frame_inlay_pair import combine, local_cut
from audit_multiface_texture_islands import generate
from audit_painted_normal_discovery import discover
from colorsplit import engine
from colorsplit.io import load_model


def probe(path, pitch, *, twist_deg=0.):
    model = load_model(path, capture_uv=True)
    proposals = discover(model, pitch)
    row = dict(proposals=len(proposals))
    if len(proposals) != 2:
        return dict(row, reason="expected_two_axis_proposals")
    normals = tuple(axis for axis, _ in proposals)
    cuts = []
    for direction in normals:
        try:
            cuts.append(local_cut(model, direction, pitch, twist_deg=twist_deg))
        except ValueError as exc:
            return dict(row, reason="single_cut_refused", cut_detail=str(exc), cuts=len(cuts))
    insert_overlap = engine._intersect(cuts[0][1], cuts[1][1])
    return dict(row, cuts=len(cuts), insert_overlap_mm3=insert_overlap, **combine(*cuts, normals))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for shear in (25, 45):
        for tilt, spin in ((0, 0), (37, 29)):
            for edge in (None, 0, 1, 2, 4):
                path = args.output / f"shear-{shear}-tilt-{tilt}-spin-{spin}-edge-{edge}.glb"
                generate(path, tilt, shear_deg=shear, spin_deg=spin, edge_texels=edge)
                for pitch in (.4, .25):
                    row = dict(shear_deg=shear, tilt_deg=tilt, spin_deg=spin, edge_texels=edge,
                               grid_mm=pitch, sha256=sha256(path.read_bytes()).hexdigest(),
                               **probe(path, pitch))
                    print(row, flush=True)
                    rows.append(row)
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
