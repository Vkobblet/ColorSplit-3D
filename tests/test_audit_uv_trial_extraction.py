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


def test_sweep_bound_warns_on_obstruction_between_samples():
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "audit_uv_trial_extraction.py"
    sweep = runpy.run_path(str(script))["sweep_extraction"]
    barrier = trimesh.creation.box(extents=[6, 6, .1]).apply_translation([0, 0, 2])
    inserts = tuple(trimesh.creation.box().apply_translation([x, 0, 0]) for x in (-1, 1))
    report = sweep(barrier, inserts, poses=2, bounds_check=True)
    for order in report["orders"]:
        assert order["passed"]  # Both endpoint samples miss the obstacle.
        assert all(motion["convex_sweep"]["status"] == "inconclusive_overlap"
                   for motion in order["motions"])


def test_overlapping_envelope_is_not_a_collision_claim():
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "audit_uv_trial_extraction.py"
    sweep = runpy.run_path(str(script))["sweep_extraction"]
    outer = trimesh.creation.box(extents=[4, 4, .5])
    cutout = trimesh.creation.box(extents=[3, 3, 2])
    ring = trimesh.boolean.difference([outer, cutout], engine="manifold")
    plug = trimesh.creation.box(extents=[1, 1, 3])
    other = trimesh.creation.box().apply_translation([6, 0, 0])
    report = sweep(plug, [ring, other], bounds_check=True)
    for order in report["orders"]:
        assert order["passed"]
        assert next(m for m in order["motions"] if m["insert"] == 1)["convex_sweep"]["status"] == "inconclusive_overlap"
        assert next(m for m in order["motions"] if m["insert"] == 2)["convex_sweep"]["status"] == "no_overlap_above_tolerance"


def test_sweep_lateral_margin_brackets_a_known_one_sided_gap():
    script = Path(__file__).resolve().parents[1] / "benchmarks" / "audit_uv_trial_extraction.py"
    bound = runpy.run_path(str(script))["convex_sweep_bound"]
    part = trimesh.creation.box()
    # The moving part ends at x=.5, and the obstacle starts at x=.75.
    obstacle = trimesh.creation.box().apply_translation([1.25, 0, 1])
    safe = bound(part, [obstacle], 2, xy_margin=.24)
    overlap = bound(part, [obstacle], 2, xy_margin=.26)
    assert safe["status"] == "no_overlap_above_tolerance"
    assert overlap["status"] == "inconclusive_overlap"
    assert overlap["max_envelope_intersection_mm3"] > .009
