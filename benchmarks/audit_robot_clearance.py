"""Bound the clearance of the two restored RobotExpressive shells along -Z."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess

import numpy as np

from audit_robot_pair_overlap import EPS_VOLUME, INPUT_REPORT, appearance
from audit_shell_loss import shell_key
from audit_visible_shells import shell_labels, shell_properties
from audit_zero_area_shells import remove_zero
from colorsplit import engine
from colorsplit.clearance_pocket import _frame
from colorsplit.face_sweep import boolean64, face_envelope
from colorsplit.io import load_model


def bounds_touch(a, b):
    """Include boundary touch as unknown for unresolved geometry."""
    return bool(np.all(np.minimum(a[1], b[1]) >= np.maximum(a[0], b[0])))


def volume_in(a, b):
    if not bounds_touch(a.bounds, b.bounds):
        return 0.
    volume = float(boolean64("intersection", a, b).volume)
    if not np.isfinite(volume) or volume < -EPS_VOLUME:
        raise ValueError("Invalid intersection volume")
    return max(0., volume)


def validate_envelope(envelope, neighbors, unresolved):
    """Fail closed if any Boolean fails or an unresolved shell reaches the envelope box."""
    blocked, uncertain = [], []
    for key, body in sorted(neighbors.items()):
        try:
            volume = volume_in(envelope, body)
        except (RuntimeError, ValueError):
            uncertain.append(key)
            continue
        if volume > EPS_VOLUME:
            blocked.append(dict(key=key, volume_mm3=round(volume, 8)))
    for key, bounds in sorted(unresolved.items()):
        if bounds_touch(envelope.bounds, bounds):
            uncertain.append(key)
    status = "blocked" if blocked else ("unknown" if uncertain else "clear_in_model")
    return dict(status=status, blocking_neighbors=blocked, unresolved_neighbors=uncertain)


def audit(model, prior, *, round_buffer=False, pose_buffer=False):
    mesh = engine._normalize(model.mesh.copy(include_visual=False), 65.)
    _, f, v, order, offsets = shell_labels(mesh)
    _, positives = shell_properties(f, v, order, offsets)
    solids, unresolved = {}, {}
    wanted = {r["key"] for r in prior["repairs"]}
    for i, (a, b) in enumerate(zip(offsets[:-1], offsets[1:], strict=True)):
        ids = order[a:b]
        key = shell_key(v, f[ids])
        body = positives.get(i)
        if key in wanted:
            body, _ = remove_zero(mesh, f, v, ids)
            if body is None:
                raise ValueError("Previously verified cleanup no longer passes")
        if body is None:
            xyz = mesh.vertices[mesh.faces[ids].ravel()]
            unresolved[key] = np.stack((xyz.min(axis=0), xyz.max(axis=0)))
        else:
            solids[key] = body
    pairs = []
    for c in prior["overlap_checks"]:
        if c["overlap_mm3"] is None or c["overlap_mm3"] <= EPS_VOLUME:
            continue
        moving, fixed = sorted(c["pair"], key=lambda k: k not in wanted)
        pairs.append((moving, fixed))
    if len(pairs) != 2 or len({key for p in pairs for key in p}) != 4:
        raise ValueError("Expected two noncompeting pocket cuts")
    frame = _frame("-Z")
    # Extend beyond the original scene by enough to fully withdraw the movers.
    top = float(np.max(mesh.vertices @ frame[:, 2]) + max(
        np.ptp(solids[m].vertices @ frame[:, 2]) for m, _ in pairs) + 1.)
    trials = []
    for gap in (.10, .25, .40):
        trial = dict(solids)
        cages = {}
        for moving, fixed in pairs:
            insert, host = solids[moving], solids[fixed]
            cutter = face_envelope(insert, frame, top, gap+.015)
            trial[fixed] = boolean64("difference", host, cutter)
            if not engine._one(trial[fixed]):
                raise ValueError("Pocket disconnected or invalidated the host")
            cages[moving] = face_envelope(insert, frame, top, gap)
        for moving, fixed in pairs:
            insert, host = solids[moving], solids[fixed]
            neighbors = {key: part for key, part in trial.items() if key != moving}
            extra = {}
            if round_buffer:
                from spherical_sweep_bounds import compare_round
                extra["round_bound"] = compare_round(insert, frame, top, gap, neighbors, unresolved)
            if pose_buffer and gap == .10:
                from spherical_sweep_bounds import compare_pose
                extra["start_pose_bound"] = [compare_pose(insert, radius, neighbors, unresolved)
                                             for radius in (.05, .06, .07, .08, .10)]
            trials.append(dict(
                gap_mm=gap, repaired_shell=moving, pocket_host=fixed, direction="-Z",
                pocket_removed_mm3=round(float(host.volume-trial[fixed].volume), 8),
                local=validate_envelope(cages[moving], {fixed: trial[fixed]}, {}),
                full_scene=validate_envelope(cages[moving], neighbors, unresolved),
                appearance=appearance((insert, host), (insert, trial[fixed])), **extra,
            ))
    return dict(positive_shells=len(solids), unresolved_shells=len(unresolved), trials=trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round-buffer", action="store_true")
    parser.add_argument("--pose-buffer", action="store_true")
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    prior = json.loads(INPUT_REPORT.read_text(encoding="utf-8"))
    checkout = args.source_tree.resolve()
    git = ["git", "-C", str(checkout)]
    if not Path(engine.__file__).resolve().is_relative_to(checkout / "src") or subprocess.check_output(
        [*git, "status", "--porcelain", "--", "src"]
    ):
        parser.error("Use a clean checkout and its PYTHONPATH")
    tree = subprocess.check_output([*git, "rev-parse", "HEAD^{tree}"], text=True).strip()
    with args.input.open("rb") as file:
        digest = file_digest(file, "sha256").hexdigest()
    if digest != prior["sha256"] or tree != prior["source_tree"]:
        parser.error("Input or source tree does not match the pinned audit")
    report = dict(source_tree=tree, input_sha256=digest, appearance_pitch_mm=.2,
                  **audit(load_model(args.input), prior, round_buffer=args.round_buffer,
                          pose_buffer=args.pose_buffer))
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main()
