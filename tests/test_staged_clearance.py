import pytest
import trimesh

from benchmarks.staged_clearance import staged_clearance


def test_explicit_sequence_rechecks_only_the_parts_left_seated():
    lower = trimesh.creation.box()
    upper = lower.copy().apply_translation([0, 0, 1.2])
    parts = {"lower": lower, "upper": upper}

    blocked = staged_clearance(parts, [("lower", "+Z", .1), ("upper", "+Z", .1)])
    assert blocked["seated_overlaps"] == []
    assert blocked["remaining"] == ["lower", "upper"]
    assert len(blocked["steps"]) == 1
    assert blocked["steps"][0]["status"] == "envelope_intersection"
    assert blocked["steps"][0]["swept_mm3"]["upper"] > 0

    upper_first = staged_clearance(parts, [("upper", "+Z", .1), ("lower", "+Z", .1)])
    assert all(step["passed"] for step in upper_first["steps"])
    assert upper_first["remaining"] == []


def test_continuous_clearance_distinguishes_an_under_gap_path():
    moving = trimesh.creation.box()
    neighbor = moving.copy().apply_translation([1.05, 0, 0])
    report = staged_clearance({"moving": moving, "neighbor": neighbor}, [("moving", "+Z", .1)])
    assert report["seated_overlaps"] == []
    assert report["steps"][0]["swept_mm3"]["neighbor"] > 0
    assert not report["steps"][0]["passed"]


def test_rounded_clearance_distinguishes_two_diagonal_gaps():
    moving = trimesh.creation.box()
    far = moving.copy().apply_translation([1.08, 1.08, 0])
    near = moving.copy().apply_translation([1.06, 1.06, 0])
    step = [("moving", "+Z", .1)]
    assert not staged_clearance({"moving": moving, "neighbor": far}, step)["steps"][0]["passed"]
    assert staged_clearance({"moving": moving, "neighbor": far}, step,
                            gap_profile="rounded")["steps"][0]["passed"]
    assert not staged_clearance({"moving": moving, "neighbor": near}, step,
                                gap_profile="rounded")["steps"][0]["passed"]


def test_duplicate_steps_refuse_before_extraction():
    with pytest.raises(ValueError, match="distinct"):
        staged_clearance({"part": trimesh.creation.box()}, [("part", "+Z", .1), ("part", "+X", .2)])
