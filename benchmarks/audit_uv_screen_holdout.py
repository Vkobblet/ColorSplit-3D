"""Replay two color-patches modes on already-downloaded SHA-pinned GLBs."""

import argparse
from collections import Counter
import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from run import find_input, HERE


def summarize(report):
    if report.get("status") != "diagnostic_only":
        if report.get("status") == "error":
            return dict(status="cli_error", reason=report.get("reason", "unknown"))
        raise ValueError("unexpected color-patches report")
    if report.get("physical_inserts_created") is not False:
        raise ValueError("expected an in-memory assessment only")
    reasons = Counter()
    for v in report["views"]:
        reasons.update(v["rejected_by_first_reason"])
    trial = report["inlay_trial"]
    return dict(status="diagnostic_only", reason=trial["reason"],
                body_method=trial.get("body_method", ""),
                visible_pixels=sum(v["visible_pixels"] for v in report["views"]),
                candidate_count=sum(v["candidate_count"] for v in report["views"]),
                candidates_screened=len(trial.get("screened_candidates", [])),
                pair_trials=len(trial.get("paired_attempts", [])), digital_pair=trial["passed"],
                small_area=reasons["small_area"], no_inset_core=reasons["no_inset_core"],
                touches_silhouette=reasons["touches_silhouette"],
                deep_surface_relief=reasons["deep_surface_relief"])


def trial(source_tree, path, mode, timeout, *, repair_pitch=None):
    cmd = [sys.executable, "-m", "colorsplit", "color-patches", str(path.resolve()),
           "--size", "65", "--grid", ".4", "--colors", "5", "--nozzle", ".4",
           "--auto-inlays"]
    if mode == "uv":
        cmd.append("--sample-uv")
    if repair_pitch is not None:
        cmd.extend(["--body-pitch", str(repair_pitch)])
    with TemporaryDirectory() as work:
        env = dict(os.environ, PYTHONPATH=str(source_tree.resolve() / "src"),
                   OPENBLAS_NUM_THREADS="2", OMP_NUM_THREADS="2")
        try:
            proc = subprocess.run(cmd, cwd=work, capture_output=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return dict(status="timeout", reason=f"{timeout}s budget"), None
        if list(Path(work).iterdir()):
            raise ValueError("diagnostic emitted unexpected extra files")
    content = proc.stdout if not proc.returncode else proc.stderr
    # A numerical warning can precede the final single-line JSON error.
    report = json.loads(content.splitlines()[-1])
    summary = summarize(report)
    if (proc.returncode == 0) != (summary["status"] == "diagnostic_only"):
        raise ValueError("CLI exit status and report disagree")
    return summary, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True)
    parser.add_argument("--input-root", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    with (HERE / "inputs.csv").open(newline="", encoding="utf-8") as f:
        inputs = [r for r in csv.DictReader(f) if r["partition"] == "objects-holdout"
                  or r["filename"] == "materials-holdout__Fox.glb"]
    args.output.mkdir(parents=True, exist_ok=True)

    def evaluate(item):
        entry, mode = item
        p = find_input(entry, args.output, args.input_root, False)
        row, report = trial(args.source_tree, p, mode, args.timeout)
        return dict(case=p.name, source_sha256=entry["sha256"], mode=mode, **row), report

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        entries = list(pool.map(evaluate, product(inputs, ("centroid", "uv"))))
    (args.output / "results.json").write_text(json.dumps(entries, indent=2))
    print(json.dumps([r for r,_ in entries]))


if __name__ == "__main__":
    main()
