"""QA only: inspect temporary STL round trips of successful in-memory UV trials."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import trimesh

from colorsplit import auto_inlays
from colorsplit.engine import _intersect, _one
from colorsplit.io import load_model
from colorsplit.visible_color import analyze


def stage(source, directory, *, pitch, nozzle):
    """Observe the unchanged trial; stage slicer samples only after round-trip checks."""
    output = Path(directory)
    captured = []
    actual = auto_inlays.choose_two

    def observe(*args, **kwargs):
        result = actual(*args, **kwargs)
        captured.append(result[1])
        return result

    with patch.object(auto_inlays, "choose_two", observe):
        report = analyze(load_model(source, capture_uv=True), size=48, pitch=pitch,
                         bins=2, nozzle=nozzle, sample_uv=True, auto_inlays=True)
    trial = report["inlay_trial"]
    meta = dict(source_sha256=sha256(Path(source).read_bytes()).hexdigest(),
                grid_mm=pitch, nozzle_mm=nozzle, reason=trial["reason"],
                extraction_orders=trial.get("extraction_orders", []), parts=[])
    if not trial["passed"] or len(captured) != 1 or len(captured[0]) != 3:
        return dict(meta, status="no_trial_parts")
    parts = captured[0]
    payloads = [trimesh.exchange.stl.export_stl(part) for part in parts]
    reloaded = [trimesh.load(trimesh.util.wrap_as_stream(payload), file_type="stl", force="mesh")
                for payload in payloads]
    for name, old, new, content in zip(("host", "insert-a", "insert-b"), parts, reloaded, payloads):
        ok = (_one(new) and np.all(new.area_faces > 0) and
              np.allclose(old.bounds, new.bounds, rtol=0, atol=1e-5) and
              np.isclose(old.volume, new.volume, rtol=1e-4, atol=1e-6))
        meta["parts"].append(dict(name=name, valid_round_trip=bool(ok), volume_mm3=new.volume,
                                  extents_mm=new.extents.tolist(), sha256=sha256(content).hexdigest()))
    if not all(p["valid_round_trip"] for p in meta["parts"]):
        return dict(meta, status="invalid_stl_round_trip")
    overlaps = [_intersect(reloaded[i], reloaded[j]) for i,j in ((0,1),(0,2),(1,2))]
    meta["reloaded_overlap_mm3"] = overlaps
    if max(overlaps) > 1e-5:
        return dict(meta, status="overlap_after_round_trip")
    output.mkdir(parents=True, exist_ok=True)
    for info, payload in zip(meta["parts"], payloads):
        (output / (info["name"] + ".stl")).write_bytes(payload)
    return dict(meta, status="qa_staged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("directory")
    parser.add_argument("--grid", type=float, required=True)
    parser.add_argument("--nozzle", type=float, required=True)
    args = parser.parse_args()
    print(json.dumps(stage(args.source, args.directory, pitch=args.grid, nozzle=args.nozzle)))
