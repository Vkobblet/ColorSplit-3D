"""Combine capped UV inlay trials with separate repaired-host shape audits."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import product
import json
from pathlib import Path

from audit_repair_projection import projected_delta
from audit_solid_union import shape_samples
from audit_uv_screen_holdout import trial
from colorsplit.engine import Config, _normalize, _prepared
from colorsplit.io import load_model
from run import find_input, HERE

ASSETS = ("Avocado", "Corset", "SheenWoodLeatherSofa")


def assess(source, source_tree, pitch, timeout=55):
    row, raw = trial(source_tree, source, "uv", timeout, repair_pitch=pitch)
    original = _normalize(load_model(source).mesh, 65)
    body, reason = _prepared(original, Config(repair=True, repair_pitch_mm=pitch))
    report = dict(screen=row, cli=raw, measured_host_method=reason)
    if body is not None:
        report["projection"] = projected_delta(original, body, pitch=.4, depth_limit=.5, patches=True)
        report["surface"] = shape_samples(original, body, 2000)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=Path, required=True,
                        help="must also match the active PYTHONPATH implementation")
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=55)
    args = parser.parse_args()
    from colorsplit import engine
    if not Path(engine.__file__).resolve().is_relative_to((args.source_tree / "src").resolve()):
        parser.error("set PYTHONPATH to the target checkout's src before running this audit")
    args.output.mkdir(parents=True, exist_ok=True)
    with (HERE / "inputs.csv").open(newline="", encoding="utf-8") as file:
        entries = {x["filename"]: x for x in csv.DictReader(file)}

    def evaluate(item):
        name, pitch = item
        entry = entries[f"objects-holdout__{name}.glb"]
        src = find_input(entry, args.output, [args.input_root], False)
        return dict(asset=name, pitch=pitch, source_sha256=entry["sha256"],
                    **assess(src, args.source_tree, pitch, timeout=args.timeout))

    with ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(evaluate, product(ASSETS, (.6, .85))))
    (args.output / "results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps([{k: r[k] for k in ("asset", "pitch", "screen", "surface") if k in r}
                      for r in results]))


if __name__ == "__main__":
    main()
