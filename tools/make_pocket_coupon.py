"""Generate original calibration STLs for the diagnostic pocket experiment."""

import argparse
import json
from pathlib import Path

import trimesh

from colorsplit.clearance_pocket import fit_pocket


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    p = parser.parse_args().output
    p.mkdir(parents=True,exist_ok=True)
    base = trimesh.creation.box(extents=[22,16,7])
    insert = trimesh.creation.box(extents=[6,4,5]).apply_translation([0,0,3.])
    evidence = []
    objects = {"insert.stl":insert}
    for gap in (.1,.2,.3,.4):
        result,host = fit_pocket(base,insert,"+Z",gap=gap)
        if not result["passed"]:
            raise SystemExit(result)
        evidence.append(result)
        objects[f"host-gap-{int(round(gap*100)):02d}.stl"] = host
    for name,obj in objects.items():
        printable = obj.copy().apply_translation([0,0,-obj.bounds[0,2]])
        printable.export(p/name)
        check = trimesh.load_mesh(p/name)
        if not check.is_volume or len(check.split(only_watertight=False,repair=False))!=1:
            raise SystemExit(f"STL round-trip failed: {name}")
    (p/"digital-geometry.json").write_text(json.dumps(evidence,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
