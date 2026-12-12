"""Run the same diagnostic inlay CLI on two committed source checkouts."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

# Both children use the same interpreter and installed dependencies.
_ENTRY = """
import json, resource, sys
from colorsplit.cli import main
try:
    raise SystemExit(main(sys.argv[1:]))
finally:
    print(json.dumps({"peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), file=sys.stderr)
"""


def snapshot(path):
    if subprocess.check_output(["git", "-C", str(path), "status", "--porcelain"], text=True).strip():
        raise ValueError(f"Checkout is not clean: {path}")
    if not (path / "src/colorsplit/cli.py").is_file():
        raise ValueError(f"Missing ColorSplit source: {path}")
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def run(checkout, model, pitch, timeout, selection):
    opts = ["color-patches", str(model), "--size", "65", "--grid", ".5",
            "--colors", "5", "--nozzle", ".4", "--auto-inlays",
            "--sample-uv", "--nonconvex-inlays", "--body-pitch", str(pitch)]
    if selection != "default":
        opts.extend(("--inlay-selection", selection))
    env = dict(os.environ, PYTHONPATH=str(checkout / "src"))
    start = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, "-c", _ENTRY, *opts], cwd=checkout,
                              env=env, capture_output=True, encoding="utf-8", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"outcome": "timeout", "elapsed_sec": time.monotonic() - start}
    return summarize(proc, time.monotonic() - start)


def summarize(proc, elapsed):
    meta = {"elapsed_sec": elapsed, "exit_code": proc.returncode}
    try:
        peak = json.loads(proc.stderr.splitlines()[-1])["peak_rss_kib"]
        if type(peak) is int and peak >= 0:
            meta["peak_rss_kib"] = peak
    except (ValueError, KeyError, TypeError, IndexError):
        pass
    if proc.returncode:
        # Never pass a run if the child exited unsuccessfully, even if it printed
        # a seemingly valid report first. Avoid copying local paths from stderr.
        return dict(meta, outcome="process_error")
    try:
        data = json.loads(proc.stdout)
        trial = data["inlay_trial"]
        views = data["views"]
        if data["status"] != "diagnostic_only" or type(trial["passed"]) is not bool:
            raise ValueError("unexpected report status")
        counts = [v["visible_pixels"] for v in views]
        if len(counts) != 6 or any(type(n) is not int or n < 0 for n in counts):
            raise ValueError("invalid view counts")
        source = sum(counts)
        totals = data.get("projected_color_fidelity", {}).get("totals", {})
        patches = trial.get("selected_patches")
        if trial["passed"]:
            matches = totals["result_depth_and_color"]
            if (not isinstance(patches, list) or len(patches) != 2 or not source
                    or type(matches) is not int or not 0 <= matches <= source
                    or totals["source"] != source):
                raise ValueError("inconsistent verified-pair report")
        return dict(meta, outcome="verified_pair" if trial["passed"] else "refused",
                    reason=trial.get("reason"), patches=patches, source_pixels=source,
                    depth_color_matches=totals.get("result_depth_and_color"),
                    baseline_depth_color_matches=totals.get("baseline_depth_and_color"),
                    gain_over_best_single_pixels=trial.get("gain_over_best_single_pixels"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return dict(meta, outcome="invalid_report")


def planned_runs(repeats):
    """Alternate which revision goes first to limit systematic warm-up bias."""
    if not 1 <= repeats <= 5:
        raise ValueError("Repetitions must be in [1, 5].")
    for trial in range(1, repeats + 1):
        order = (0, 1) if trial % 2 else (1, 0)
        for position, side in enumerate(order, 1):
            yield trial, position, side


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True,
                        help="Directory containing chosen models under their manifest filenames.")
    parser.add_argument("--manifest", type=Path,
                        default=Path(__file__).with_name("inputs.csv"))
    parser.add_argument("--model", nargs=2, metavar=("MANIFEST_FILENAME", "PITCH_MM"),
                        action="append", required=True)
    for side in ("before", "after"):
        parser.add_argument(f"--{side}-selection", choices=("default", "area", "coverage"),
                            default="default", help="Default omits the option for older commits.")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--repeats", type=int, choices=range(1, 6), default=1,
                        help="Alternating repeat pairs per model. Keep every attempt.")
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.error("Linux is required to record peak RSS in KiB consistently.")
    if not 0 < args.timeout <= 600:
        parser.error("Timeout must be positive and at most 600 seconds.")
    paths = [args.before.resolve(), args.after.resolve()]
    refs = [snapshot(path) for path in paths]
    with args.manifest.open(newline="", encoding="utf-8-sig") as file:
        allowed = {r["filename"]: r for r in csv.DictReader(file) if r["kind"] == "public"}
    prepared = []
    for name, pitch in args.model:
        if name != Path(name).name or name not in allowed:
            parser.error(f"Model must be a public filename in the manifest: {name}")
        p = (args.models / name).resolve()
        with p.open("rb") as src:
            sha = hashlib.file_digest(src, "sha256").hexdigest()
        if sha != allowed[name]["sha256"]:
            parser.error(f"SHA256 mismatch: {name}")
        pitch = float(pitch)
        if not .25 <= pitch <= 1.5:
            parser.error("Body pitch outside the benchmark range [0.25, 1.5] mm.")
        prepared.append((p, pitch, sha))
    selections = (args.before_selection, args.after_selection)
    for p, pitch, sha in prepared:
        for trial, position, index in planned_runs(args.repeats):
            result = run(paths[index], p, pitch, args.timeout, selections[index])
            print(json.dumps(dict(result, model=p.name, model_sha256=sha, body_pitch_mm=pitch,
                                  commit=refs[index], side=("before", "after")[index],
                                  selection=selections[index], repeat=trial, order_in_repeat=position,
                                  timeout_sec=args.timeout, python=sys.version.split()[0])), flush=True)


if __name__ == "__main__":
    main()
