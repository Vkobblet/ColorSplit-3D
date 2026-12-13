from pathlib import Path
import runpy

import trimesh


def test_sweep_finds_a_blocked_path_even_when_assembled_overlap_is_zero():
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "audit_uv_trial_extraction.py"
    sweep = runpy.run_path(str(script))["sweep_extraction"]
    barrier = trimesh.creation.box(extents=[6, 6, 1]).apply_translation([0, 0, 2])
    inserts = tuple(trimesh.creation.box().apply_translation([x, 0, 0]) for x in (-1, 1))
    blocked = sweep(barrier, inserts)
    for order in blocked["orders"]:
        assert not order["passed"]
        assert all(motion["first_collision_mm"] > 0 for motion in order["motions"])
    lower = barrier.copy().apply_translation([0, 0, -4])
    clear = sweep(lower, inserts)
    assert all(order["passed"] for order in clear["orders"])
