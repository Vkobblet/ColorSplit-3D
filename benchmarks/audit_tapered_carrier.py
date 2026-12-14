"""QA-only four-piece, three-color alternative for the tapered accent fixture."""
import argparse
import csv
from hashlib import sha256
from itertools import combinations
import io
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile, ZipInfo

import numpy as np
import trimesh

from audit_tapered_accent import COLORS, fixture
from audit_authored_color_slices import stage
from colorsplit import engine
from colorsplit.export import assembly_3mf
from colorsplit.io import load_model


PEG = 2.35
GAP = .25
EXT = 3.1
EPS = .0001
NAMES = ("blue-base", "red-carrier", "green-ring", "red-cap")
PALETTE = (COLORS[0], COLORS[1], COLORS[2], COLORS[1])


def cylinder(radius, low, high):
    return trimesh.creation.cylinder(radius=radius, height=high-low, sections=48).apply_translation(
        [0., 0., (low+high)/2]
    )


def band(mesh, low, high):
    piece = engine._box_cut(mesh, high, True) if high < 48 else mesh.copy()
    return engine._box_cut(piece, low, False) if low > 0 else piece


def make_pieces(mesh, width, *, ring_radius=PEG+GAP):
    if width not in (2., 5.) or not np.allclose(mesh.bounds, [[-16, -16, 0], [16, 16, 48]]):
        raise ValueError("use only the pinned original trophy controls")
    top = 36 + width
    base = engine._bool("union", band(mesh, 0, 24), cylinder(PEG, 23.5, 24+EXT))
    carrier = engine._bool("union", band(mesh, 24, 36), cylinder(PEG, 35.5, top+EXT))
    carrier = engine._bool("difference", carrier, cylinder(PEG+GAP, 23.9, 24+EXT+GAP))
    ring = engine._bool("difference", band(mesh, 36, top), cylinder(ring_radius, 35.9, top+.1))
    cap = engine._bool("difference", band(mesh, top, 48), cylinder(PEG+GAP, top-.1, top+EXT+GAP))
    pieces = (base, carrier, ring, cap)
    if not all(engine._one(p) for p in pieces):
        raise ValueError("each authored part must be one closed positive volume")
    return pieces


def annular_sweep(moving, inner, solid_from=None):
    """Contain every +Z translated pose until it clears the 48 mm original."""
    lo, hi = moving.bounds
    # The minimum XY bounding circle around these centered controls is not
    # used as a proof. A full-radius polygon containing their outer square is.
    outer = float(np.linalg.norm(np.maximum(abs(lo[:2]), abs(hi[:2])))) / np.cos(np.pi/48) + .01
    shell = cylinder(outer, lo[2], 49.)
    ceiling = 49.1 if solid_from is None else solid_from
    return engine._bool("difference", shell, cylinder(inner, lo[2]-.1, ceiling))


def assembly_metrics(pieces, width):
    base, carrier, ring, cap = pieces
    top = 36+width
    envelopes = (annular_sweep(cap, PEG+GAP, top+EXT+GAP),
                 annular_sweep(ring, PEG+GAP),
                 annular_sweep(carrier, PEG+GAP, 24+EXT+GAP))
    fixed = ((base, carrier, ring), (base, carrier), (base,))
    moving = (cap, ring, carrier)
    # Verify the envelope contains the full part in its assembled pose.
    # For these fixtures the clearance extends from each
    # bottom to its analytic bore roof; intermediate +Z only raises that roof.
    for envelope, part in zip(envelopes, moving, strict=True):
        if float(part.volume)-engine._intersect(envelope, part) > EPS:
            raise ValueError("verification envelope does not contain its part")
    sweep = [max(engine._intersect(env, f) for f in others)
             for env, others in zip(envelopes, fixed, strict=True)]
    static = max(engine._intersect(a, b) for a,b in combinations(pieces, 2))
    # Irrefutable wrong-order witness: actual ring moved 0.2 mm with cap in place.
    invalid_order = engine._intersect(ring.copy().apply_translation([0, 0, .2]), cap)
    return static, sweep, invalid_order


def exterior(model, meshes):
    """Stratify by original RGB; test every color against its matching output surfaces."""
    result = []
    for i, rgb in enumerate(COLORS):
        subset = model.mesh.submesh([(model.face_rgb == rgb).all(axis=1)], append=True, repair=False)
        points, _ = engine._sample(subset, 1024, 4252+i)
        distances = [engine._closest(p, points)[0] for p, color in zip(meshes, PALETTE) if color == rgb]
        result.append(float(np.max(np.min(distances, axis=0))))
    return result


def verify_and_stage(model, width, folder):
    parts = make_pieces(model.mesh, width)
    static, sweep, wrong_order = assembly_metrics(parts, width)
    if max(static, *sweep) > EPS or wrong_order <= 1:
        raise ValueError("assembly or negative order control failed")
    failed = make_pieces(model.mesh, width, ring_radius=PEG-.10)
    tight_overlap = engine._intersect(failed[1], failed[2])
    if tight_overlap <= .1:
        raise ValueError("negative fit control did not interfere")
    folder.mkdir()
    rebuilt, metadata = [], []
    for piece, name, color in zip(parts, NAMES, PALETTE, strict=True):
        path = folder / (name + ".stl")
        frame = stage(path, piece)
        returned = trimesh.load_mesh(path).apply_transform(frame)
        rebuilt.append(returned)
        metadata.append(dict(name=name, color=color, sha256=sha256(path.read_bytes()).hexdigest(),
                             bed_to_assembly=frame.tolist()))
    static_after, sweep_after, _ = assembly_metrics(rebuilt, width)
    dist = exterior(model, rebuilt)
    outside = sum(max(0., p.volume-engine._intersect(p, model.mesh)) for p in rebuilt)
    if max(static_after, *sweep_after, *dist, outside) > EPS:
        raise ValueError(f"STL stage altered assembly/exterior: {static_after} {sweep_after} {dist} {outside}")
    output = folder / "assembled-reference.3mf"
    data = assembly_3mf([SimpleNamespace(mesh=p, color=c, name=n)
                         for p,n,c in zip(rebuilt, NAMES, PALETTE, strict=True)])
    with ZipFile(io.BytesIO(data)) as original, ZipFile(output, "x") as stable:
        for name in original.namelist():
            stable.writestr(ZipInfo(name), original.read(name))
    reference = load_model(output)
    if set(map(tuple, np.unique(reference.face_rgb, axis=0))) != set(COLORS):
        raise ValueError("assembled reference lost original RGBs")
    manifest = dict(status="qa_staged_not_sliced", width_mm=width, parts=metadata,
                    removal_order=["red-cap","green-ring","red-carrier"],
                    installation_order=["blue-base","red-carrier","green-ring","red-cap"])
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return dict(width_mm=width, meshes=len(parts), static_overlap_mm3=round(static_after, 8),
                cap_sweep_bound_mm3=round(sweep_after[0], 8),
                ring_sweep_bound_mm3=round(sweep_after[1], 8),
                carrier_sweep_bound_mm3=round(sweep_after[2], 8),
                ring_first_collision_mm3=round(wrong_order, 6), tight_ring_overlap_mm3=round(tight_overlap, 6),
                color_sample_max_distance_mm=round(max(dist), 7), original_surface_probes=3072,
                added_outside_volume_mm3=round(outside, 7), reference_rgb_count=3,
                reference_sha256=sha256(output.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=False)
    with Path(__file__).with_name("tapered_accent_results.csv").open(newline="", encoding="utf-8") as file:
        known = {float(r["accent_width_mm"]): r["source_sha256"] for r in csv.DictReader(file)}
    rows = []
    for width in (2., 5.):
        path = args.work / f"source-{width}.3mf"
        fixture(path, width)
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != known[width]:
            raise ValueError("fixture differs from the original audit")
        result = verify_and_stage(load_model(path), width, args.work / f"carrier-{width}")
        print(result, flush=True)
        rows.append(dict(source_sha256=digest, **result))
    with (args.work / "summary.csv").open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
