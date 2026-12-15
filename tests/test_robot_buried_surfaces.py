from pathlib import Path
import runpy

import numpy as np
import trimesh


def test_lipschitz_margin_proves_inside_but_rejects_protrusion(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    mod = runpy.run_path(str(bench / "robot_buried_surfaces.py"))
    cube = trimesh.creation.box(extents=[2.,2.,2.])
    triangle = np.asarray([[[-.2,0,0], [.2,0,0], [0,.2,0]]])
    inner = mod["surface_bound"](cube, triangle)
    assert inner["all_surfaces_inside"] and inner["lower_margin_mm"] > .7
    beyond = triangle.copy()
    beyond[0,2,1] = 1.1
    outer = mod["surface_bound"](cube, beyond)
    assert not outer["all_surfaces_inside"]
    assert outer["evidence"][0]["outside_sample_points"] > 0
