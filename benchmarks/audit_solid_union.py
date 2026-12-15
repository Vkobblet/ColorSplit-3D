"""Diagnostic-only union trial on welded shells; never writes print geometry."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from colorsplit import engine
from colorsplit.body_audit import _clean
from colorsplit.io import load_model


def shape_samples(source, candidate, samples):
    distances = {}
    for key, start, end, seed in (
        ("raw_source_to_union", source, candidate, 42091),
        ("union_to_raw_source", candidate, source, 42092),
    ):
        points, _ = engine._sample(start, samples, seed)
        dist, _ = engine._closest(end, points)
        distances[key] = {"p95_mm": float(np.quantile(dist, .95)),
                          "max_mm": float(dist.max()),
                          "over_025mm": int(np.count_nonzero(dist > .25))}
    return distances


def diagnose(source, target_mm=65., samples=4000):
    orig = engine._normalize(source, target_mm)
    work = _clean(orig)
    shells = work.split(only_watertight=False, repair=False) if len(work.faces) else []
    # Do not silently fill inward shells: they may represent intentional cavities.
    result = {"faces": len(source.faces), "welded_faces": len(work.faces),
              "shells": len(shells), "positive_shells": sum(bool(s.is_volume) for s in shells),
              "open_shells": sum(not s.is_watertight for s in shells)}
    if len(shells) < 2:
        return {**result, "status": "not_multi_shell"}, None
    if len(shells) > 24 or len(work.faces) > 100_000:
        return {**result, "status": "trial_size_limit"}, None
    if result["positive_shells"] != len(shells):
        return {**result, "status": "non_positive_shell"}, None
    try:
        combined = engine._bool("union", *shells)
    except (ValueError, RuntimeError):
        return {**result, "status": "union_failed"}, None
    if not engine._one(combined):
        return {**result, "status": "union_not_single_solid"}, None
    return {**result, "status": "single_union_diagnostic", "union_faces": len(combined.faces),
            "union_volume_mm3": float(combined.volume),
            "raw_surface_displacement_samples_per_direction": samples,
            "distance_to_nearest_surface": shape_samples(orig, combined, samples)}, combined


def run(paths, *, target_mm=65., samples=4000, trial_split=False):
    rows = []
    for path in paths:
        model = load_model(path)
        row, candidate = diagnose(model.mesh, target_mm, samples)
        if candidate is not None and trial_split:
            config = engine.Config(target_mm=target_mm)
            with patch.object(engine, "_prepared", return_value=(candidate, "bench_union_only")):
                report = engine.split(model, config).report
            row["axial_split_trial"] = {key: report.get(key) for key in
                                        ("status", "reason", "shape_p95_mm",
                                         "shape_sample_max_mm", "score", "parts")}
        sha = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                sha.update(chunk)
        rows.append({"input": path.name, "sha256": sha.hexdigest(), **row})
    return {"scope": "raw mesh shell union diagnostic; raw source includes hidden surfaces",
            "target_mm": target_mm, "print_files_exported": False, "sliced": False,
            "physical_printed": False, "results": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--trial-split", action="store_true",
                        help="run existing shape/color/assembly gates on the union in memory")
    args = parser.parse_args()
    print(json.dumps(run(args.inputs, trial_split=args.trial_split), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
