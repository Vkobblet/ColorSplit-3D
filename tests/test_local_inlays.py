import numpy as np
import pytest
import trimesh

from colorsplit.local_inlays import Patch, _sweep_blocked, combine_inlays


def base(height=5):
    return trimesh.creation.box(extents=[16,12,height])


def patch(x,height, direction="+Z"):
    return Patch(direction,np.ones((7,7),dtype=bool),np.full((7,7),height/2),
                 np.array([x,-1.2]),.4)


def test_separated_recesses_both_retain_local_stock_and_allow_full_assembly():
    r,parts=combine_inlays(base(),[patch(-5,5),patch(2,5)])
    assert r["passed"] and r["extraction_orders"]==[(1,2),(2,1)]
    assert r["pair_intersection_mm3"]==pytest.approx([0,0,0])
    assert max(r["final_core_floor_loss_mm3"]) < 1e-5
    assert not r["physical_print_verified"]
    assert len(parts)==3 and all(p.is_volume for p in parts)
    for result in r["patches"]:
        assert result["core_floor_retained_mm3"] == pytest.approx(result["core_floor_expected_mm3"])
        assert result["fit"]["requested_gap_mm"]==.25


def test_rejects_through_pocket_in_thin_stock():
    r,parts=combine_inlays(base(1.3),[patch(-5,1.3),patch(2,1.3)])
    assert not parts and not r["passed"]
    assert r["reason"]=="core_floor_not_continuous"


def test_rejects_two_overlapping_inserts_instead_of_silently_discarding_one():
    r,parts=combine_inlays(base(),[patch(-3,5),patch(-2,5)])
    assert not parts and not r["passed"]
    assert r["reason"] in ("combined_overlap","core_floor_not_continuous","no_original_joint_overlap")


def test_fixed_insert_interferes_between_endpoints():
    moving=trimesh.creation.box(extents=[2,2,2])
    fixed=moving.copy().apply_translation([0,0,5])
    assert _sweep_blocked(moving,fixed,"+Z",.25)
    assert not _sweep_blocked(moving,fixed,"-Z",.25)


def test_depth_search_finds_shallower_width_with_no_loss_of_host_floor():
    from colorsplit.local_inlays import search_depths
    height=1.92
    specs=[patch(-5,height),patch(2,height)]
    normal,_=combine_inlays(base(height),specs)
    assert not normal["passed"] and normal["reason"]=="core_floor_not_continuous"
    r,parts=search_depths(base(height),specs,[.9,.55,.3],nonconvex=True)
    assert r["passed"] and len(parts)==3
    assert [v["cut_depth_mm"] for v in r["patches"]]==[.55,.55]
    assert max(r["final_core_floor_loss_mm3"])<1e-5
    assert len(r["depth_trials"])==9
    assert any(v["reason"]=="insert_core_too_thin" for v in r["depth_trials"])
    assert any(v["reason"]=="core_floor_not_continuous" for v in r["depth_trials"])


def test_depth_search_is_bounded():
    from colorsplit.local_inlays import search_depths
    specs=[patch(-5,5),patch(2,5)]
    with pytest.raises(ValueError,match="candidate inlay depths"):
        search_depths(base(),specs,[.4,.5,.6,.7])


def test_rejects_nonfinite_final_pair_overlap(monkeypatch):
    import json
    from colorsplit import local_inlays

    carve = local_inlays.carve_patch
    intersect = local_inlays._intersect
    inserts = []

    def collect(*args, **kwargs):
        result = carve(*args, **kwargs)
        inserts.append(result[2])
        return result

    def measure(first, second):
        if len(inserts) == 2 and first is inserts[0] and second is inserts[1]:
            return float("nan")
        return intersect(first, second)

    monkeypatch.setattr(local_inlays, "carve_patch", collect)
    monkeypatch.setattr(local_inlays, "_intersect", measure)
    report, parts = combine_inlays(base(), [patch(-5, 5), patch(2, 5)])
    assert not report["passed"] and not parts
    assert report["reason"] == "nonfinite_pair_overlap"
    assert report["pair_intersection_mm3"] == [0.0, 0.0, None]
    json.dumps(report, allow_nan=False)


def test_rejects_nonfinite_final_floor_loss(monkeypatch):
    import json
    from colorsplit import local_inlays

    carve = local_inlays.carve_patch
    intersect = local_inlays._intersect
    floors = []

    def collect(*args, **kwargs):
        result = carve(*args, **kwargs)
        floors.append(result[3])
        return result

    def measure(first, second):
        if len(floors) == 2 and second is floors[0]:
            return float("nan")
        return intersect(first, second)

    monkeypatch.setattr(local_inlays, "carve_patch", collect)
    monkeypatch.setattr(local_inlays, "_intersect", measure)
    report, parts = combine_inlays(base(), [patch(-5, 5), patch(2, 5)])
    assert not report["passed"] and not parts
    assert report["reason"] == "nonfinite_final_core_floor_loss"
    assert report["final_core_floor_loss_mm3"][0] is None
    assert report["final_core_floor_loss_mm3"][1] == pytest.approx(0.0, abs=1e-5)
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize("nonconvex", [False, True])
def test_nonfinite_sweep_is_not_clear(monkeypatch, nonconvex):
    from types import SimpleNamespace

    from colorsplit import face_sweep, local_inlays

    moving = trimesh.creation.box(extents=[2, 2, 2])
    fixed = moving.copy().apply_translation([0, 0, 5])
    if nonconvex:
        monkeypatch.setattr(face_sweep, "boolean64", lambda *args: SimpleNamespace(volume=float("nan")))
    else:
        monkeypatch.setattr(local_inlays, "_intersect", lambda *args: float("nan"))
    assert _sweep_blocked(moving, fixed, "+Z", .25, nonconvex)


@pytest.mark.parametrize(("min_insert_core", "measurement"), [
    (.45, "insert_core_retained_mm3"),
    (None, "core_floor_retained_mm3"),
])
def test_carve_refuses_nonfinite_retained_stock(monkeypatch, min_insert_core, measurement):
    import json
    from colorsplit import local_inlays

    original = base()
    monkeypatch.setattr(local_inlays, "_intersect", lambda *args: float("nan"))
    report, *parts = local_inlays.carve_patch(
        original, original, patch(-5, 5), .25, .8, min_insert_core=min_insert_core,
    )
    assert not report["passed"]
    assert parts == [None, None, None]
    assert report["reason"] == "nonfinite_retained_stock"
    assert report[measurement] is None
    json.dumps(report, allow_nan=False)


def test_carve_refuses_nonfinite_surface_distance(monkeypatch):
    import json
    from colorsplit import local_inlays

    original = base()
    monkeypatch.setattr(local_inlays, "_closest", lambda mesh, points: (np.full(len(points), np.nan), None))
    report, *parts = local_inlays.carve_patch(original, original, patch(-5, 5), .25, .8)
    assert not report["passed"]
    assert parts == [None, None, None]
    assert report["reason"] == "nonfinite_host_surface_distance"
    assert report["local_source_to_host_p95_mm"] is None
    json.dumps(report, allow_nan=False)


def test_depth_search_continues_after_geometry_failure(monkeypatch):
    from colorsplit import local_inlays

    combine = local_inlays.combine_inlays
    attempts = []

    def fail_first(*args, **kwargs):
        attempts.append(kwargs["depths"])
        if len(attempts) == 1:
            raise RuntimeError("Injected Boolean failure")
        return combine(*args, **kwargs)

    monkeypatch.setattr(local_inlays, "combine_inlays", fail_first)
    report, parts = local_inlays.search_depths(base(), [patch(-5, 5), patch(2, 5)], [.55, .9])
    assert len(attempts) == len(report["depth_trials"]) == 4
    assert report["depth_trials"][0] == {
        "depths_mm": (.55, .55),
        "passed": False,
        "reason": "invalid_trial",
        "detail": "Injected Boolean failure",
    }
    assert report["passed"] and len(parts) == 3


def test_depth_search_refuses_unmeasured_removal(monkeypatch):
    import json
    from types import SimpleNamespace

    from colorsplit import local_inlays

    combine = local_inlays.combine_inlays
    expected_parts = {}

    def unmeasured_first(*args, **kwargs):
        result, parts = combine(*args, **kwargs)
        depths = kwargs["depths"]
        if depths == (.55, .55):
            assert result["passed"] and parts
            return result, (SimpleNamespace(volume=float("inf")), *parts[1:])
        expected_parts[depths] = parts
        return result, parts

    monkeypatch.setattr(local_inlays, "combine_inlays", unmeasured_first)
    report, parts = local_inlays.search_depths(base(), [patch(-5, 5), patch(2, 5)], [.55, .9])
    trials = report["depth_trials"]
    assert len(trials) == 4
    assert trials[0] == {
        "depths_mm": (.55, .55),
        "passed": False,
        "reason": "nonfinite_host_removal",
        "removed_host_mm3": None,
    }
    best_trial = min((trial for trial in trials if trial["passed"]), key=lambda trial: trial["removed_host_mm3"])
    assert report["passed"] and parts is expected_parts[best_trial["depths_mm"]]
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize("empty", [False, True])
@pytest.mark.parametrize("nonconvex", [False, True])
def test_inlay_sweep_blocks_invalid_envelope(monkeypatch, empty, nonconvex):
    from colorsplit import face_sweep, local_inlays

    moving = trimesh.creation.box(extents=[2, 2, 2])
    fixed = moving.copy().apply_translation([0, 0, 5])
    detached = moving.copy().apply_translation([5, 0, 0])
    invalid = trimesh.Trimesh() if empty else trimesh.util.concatenate([moving, detached])
    if nonconvex:
        monkeypatch.setattr(face_sweep, "face_envelope", lambda *args: invalid)
    else:
        monkeypatch.setattr(local_inlays, "_envelope", lambda *args: invalid)

    assert _sweep_blocked(moving, fixed, "+Z", .25, nonconvex)


@pytest.mark.parametrize("nonconvex", [False, True])
@pytest.mark.parametrize("stage", ["envelope", "intersection"])
def test_inlay_sweep_treats_backend_error_as_blocked(monkeypatch, nonconvex, stage):
    from colorsplit import face_sweep, local_inlays

    moving = trimesh.creation.box(extents=[2, 2, 2])
    fixed = moving.copy().apply_translation([0, 0, 5])

    def fail(*args):
        raise ValueError("Injected sweep backend failure")

    if nonconvex:
        monkeypatch.setattr(face_sweep, "face_envelope" if stage == "envelope" else "boolean64", fail)
    else:
        monkeypatch.setattr(local_inlays, "_envelope" if stage == "envelope" else "_intersect", fail)

    assert _sweep_blocked(moving, fixed, "+Z", .25, nonconvex)


@pytest.mark.parametrize("error", [ValueError, RuntimeError])
def test_two_inlays_report_unavailable_host_surface_measurement(monkeypatch, error):
    import json
    from colorsplit import local_inlays

    def fail(mesh, points):
        raise error("Injected nearest-surface failure")

    monkeypatch.setattr(local_inlays, "_closest", fail)
    report, parts = combine_inlays(base(), [patch(-5, 5), patch(2, 5)])
    assert not report["passed"]
    assert parts == ()
    assert report["reason"] == "host_surface_measurement_unavailable"
    assert report["patches"][0]["local_source_to_host_p95_mm"] is None
    json.dumps(report, allow_nan=False)
