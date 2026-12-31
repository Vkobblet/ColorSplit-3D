import json
import subprocess
import sys

import numpy as np
import pytest
import trimesh

from colorsplit.clearance_pocket import DIRECTIONS, _frame, fit_pocket
from colorsplit.engine import _intersect


def shapes():
    base = trimesh.creation.box(extents=[12,10,6])
    insert = trimesh.creation.box(extents=[2,2,4]).apply_translation([0,0,3])
    return base,insert


@pytest.mark.parametrize("gap",[.1,.2,.3,.4])
def test_clearance_is_continuous_and_base_keeps_its_shape_budget(gap):
    base,insert = shapes()
    d,host = fit_pocket(base,insert,"+Z",gap=gap)
    assert d["passed"] and d["reason"] == "digital_pair_only"
    assert host.is_volume
    assert d["swept_gap_envelope_intersection_mm3"] < 1e-5
    assert d["assembled_overlap_mm3"] < 1e-5
    assert d["original_overlap_mm3"] == pytest.approx(8.)
    assert .01 < d["removed_host_fraction"] < .04
    for fraction in np.linspace(0,1,13):
        nudged = insert.copy().apply_translation([gap,0,fraction*d["extraction_travel_mm"]])
        assert _intersect(host,nudged) < 1e-5


@pytest.mark.parametrize("direction",DIRECTIONS)
def test_rotation_preserves_pocket_and_clearance_in_all_frames(direction):
    a,b = shapes()
    frame = np.eye(4)
    frame[:3,:3] = _frame(direction)
    result,_ = fit_pocket(a.apply_transform(frame),b.apply_transform(frame),direction)
    assert result["passed"] and result["original_overlap_mm3"] == pytest.approx(8.)


def test_refuses_a_cut_that_takes_too_much_host_or_disconnects_it(monkeypatch):
    from colorsplit import clearance_pocket

    boolean = clearance_pocket._bool
    split = trimesh.Trimesh.split
    cut_host = None
    cut_splits = 0

    def track_boolean(operation, *meshes):
        nonlocal cut_host
        result = boolean(operation, *meshes)
        if operation == "difference":
            cut_host = result
        return result

    def track_split(mesh, *args, **kwargs):
        nonlocal cut_splits
        if mesh is cut_host:
            cut_splits += 1
        return split(mesh, *args, **kwargs)

    monkeypatch.setattr(clearance_pocket, "_bool", track_boolean)
    monkeypatch.setattr(trimesh.Trimesh, "split", track_split)
    a,b = shapes()
    refused,piece = fit_pocket(a,b,"+Z",removal_budget=.005)
    assert not refused["passed"] and piece is None
    assert refused["reason"] == "host_removal_budget_exceeded"
    assert refused["host_removal_budget_fraction"] == .005
    assert refused["removed_host_fraction"] > refused["host_removal_budget_fraction"]
    assert cut_splits == 1
    cut_splits = 0
    b = trimesh.creation.box(extents=[2,20,20])
    refused,piece = fit_pocket(a,b,"+Z")
    assert not refused["passed"] and piece is None
    assert refused["reason"] == "host_not_single_solid_after_cut"
    assert cut_splits == 1
    assert refused["host_components_after_cut"] == 2
    assert refused["host_watertight_after_cut"] is True
    assert 0 < refused["host_smallest_component_mm3"] < a.volume / 2


def test_scene_pocket_is_diagnostic_and_does_not_write_parts(tmp_path):
    a,b = shapes()
    scene = trimesh.Scene([a.apply_scale(.001),b.apply_scale(.001)])
    path = tmp_path / "synthetic.glb"
    path.write_bytes(scene.export(file_type="glb"))
    command = [sys.executable, "-m", "colorsplit", "inspect", str(path), "--size", "12"]
    joint_command = [*command, "--joint", "1", "2"]
    run = subprocess.run(joint_command, check=True, capture_output=True, text=True)
    rep = json.loads(run.stdout)
    assert rep["status"] == "diagnostic_only"
    assert not rep["print_files_exported"]
    assert not rep["pocket_trial"]["other_groups_checked"]
    assert rep["pocket_trial"]["surface_fidelity_checked"]
    directions = rep["pocket_trial"]["directions"]
    assert [result["direction"] for result in directions] == list(DIRECTIONS)
    assert any(result["passed"] for result in directions)
    assert all(result["host_removal_budget_fraction"] == .08
               for result in directions if result["passed"])

    selected = subprocess.run([*joint_command, "--joint-direction=-Z"],
                              check=True, capture_output=True, text=True)
    selected_trial = json.loads(selected.stdout)["pocket_trial"]
    assert selected_trial["directions"] == [result for result in directions if result["direction"] == "-Z"]

    unused = subprocess.run([*command, "--joint-direction=-Z"], capture_output=True, text=True)
    assert unused.returncode != 0
    assert "--joint-direction requires --joint" in unused.stderr
    assert list(tmp_path.iterdir()) == [path]


def test_sectioned_sweep_does_not_cut_for_a_wide_cap_far_above_host():
    from colorsplit.engine import _bool
    base = trimesh.creation.box(extents=[16,16,6])
    stem = trimesh.creation.box(extents=[2,2,7]).apply_translation([0,0,4.5])
    cap = trimesh.creation.box(extents=[8,8,2]).apply_translation([0,0,8])
    insert = _bool("union",stem,cap)
    conventional,_ = fit_pocket(base,insert,"+Z",bands=1,removal_budget=.20)
    refined,host = fit_pocket(base,insert,"+Z",bands=6)
    assert conventional["passed"] and refined["passed"]
    assert refined["removed_host_mm3"] < .2 * conventional["removed_host_mm3"]
    assert refined["swept_gap_envelope_intersection_mm3"] == 0
    for height in np.linspace(0,refined["extraction_travel_mm"],17):
        for dx,dy in ((.25,0),(-.25,0),(0,.25),(0,-.25)):
            assert _intersect(host,insert.copy().apply_translation([dx,dy,height])) < 1e-5


def test_section_interpolates_edges_instead_of_using_only_existing_vertices():
    from colorsplit.clearance_pocket import _band_profiles
    cone = trimesh.creation.cone(radius=4,height=6,sections=24)
    bands = _band_profiles(cone, cone.vertices @ _frame("+Z"), 4)
    for (z,points),radius in zip(bands,(4.,3.,2.,1.)):
        assert np.max(np.linalg.norm(points,axis=1)) == pytest.approx(radius)


def test_joint_audit_measures_original_overlap_once(tmp_path, monkeypatch):
    from colorsplit import body_audit, clearance_pocket

    path = tmp_path / "joint.glb"
    base, insert = shapes()
    path.write_bytes(trimesh.Scene([base.apply_scale(.001), insert.apply_scale(.001)]).export(file_type="glb"))
    intersect = clearance_pocket._intersect
    original_pairs = []

    def record_positional_overlap(first, second):
        original_pairs.append((first, second))
        return intersect(first, second)

    def check_pocket_overlap(first, second):
        assert not any(first is a and second is b for a, b in original_pairs)
        return intersect(first, second)

    monkeypatch.setattr(body_audit, "_intersect", record_positional_overlap)
    monkeypatch.setattr(clearance_pocket, "_intersect", check_pocket_overlap)
    report = body_audit.audit(path, target_mm=12, joint=(1, 2))
    assert len(original_pairs) == 1
    base, insert = original_pairs[0]
    monkeypatch.setattr(clearance_pocket, "_intersect", intersect)
    for trial, direction in zip(report["pocket_trial"]["directions"], DIRECTIONS, strict=True):
        expected, _ = fit_pocket(base, insert, direction)
        clearance_passed = trial.get("pair_clearance_passed", False)
        assert clearance_passed is expected["passed"]
        assert {k: trial[k] for k in expected if k not in {"passed", "reason"}} == {
            k: v for k, v in expected.items() if k not in {"passed", "reason"}
        }


@pytest.mark.parametrize("bands", [1, 6])
def test_pocket_builds_each_projected_hull_once(bands, monkeypatch):
    from colorsplit import clearance_pocket

    convex_hull = clearance_pocket.ConvexHull
    hull_calls = []

    def count_hull(points):
        hull_calls.append(len(points))
        return convex_hull(points)

    monkeypatch.setattr(clearance_pocket, "ConvexHull", count_hull)
    base, insert = shapes()
    report, host = fit_pocket(base, insert, "+Z", bands=bands)
    assert report["passed"] and host.is_volume
    assert report["swept_gap_envelope_intersection_mm3"] == 0
    assert len(hull_calls) == 3 * bands


@pytest.mark.parametrize(("options", "message"), [
    ({"joint_direction": "-Q"}, "signed principal axis"),
    ({"joint_gap": .5}, "gap in [0.1, 0.4]"),
    ({"joint_bands": 9}, "1–8 envelope bands"),
])
def test_invalid_pocket_options_fail_before_model_loading(tmp_path, options, message):
    from colorsplit.body_audit import audit

    with pytest.raises(ValueError) as error:
        audit(tmp_path / "missing.glb", joint=(1, 2), **options)
    assert message in str(error.value)


@pytest.mark.parametrize("joint", [(1, 1), (0, 2), (1, 3)])
def test_invalid_joint_groups_fail_before_reconstruction(tmp_path, monkeypatch, joint):
    from colorsplit import body_audit

    path = tmp_path / "joint.glb"
    path.write_bytes(trimesh.Scene(shapes()).export(file_type="glb"))

    def unexpected_repair(*args):
        pytest.fail("An invalid joint pair must be rejected before reconstruction")

    monkeypatch.setattr(body_audit, "_prepared", unexpected_repair)
    with pytest.raises(ValueError, match="source-group IDs"):
        body_audit.audit(path, target_mm=12, repair_pitch_mm=.85, joint=joint)


def test_pocket_projects_insert_vertices_once(monkeypatch):
    base, insert = shapes()
    projected = []
    vertices = trimesh.Trimesh.vertices

    class TracedVertices(np.ndarray):
        def __matmul__(self, frame):
            projected.append(True)
            return np.asarray(self) @ frame

    def track(mesh):
        points = vertices.fget(mesh)
        return points.view(TracedVertices) if mesh is insert else points

    monkeypatch.setattr(trimesh.Trimesh, "vertices", property(track, vertices.fset))
    report, host = fit_pocket(base, insert, "+Z", bands=6)
    assert report["passed"] and host.is_volume
    assert len(projected) == 1


@pytest.mark.parametrize("measurement", ["original", "swept", "seated"])
def test_pocket_refuses_nonfinite_overlap(monkeypatch, measurement):
    from colorsplit import clearance_pocket

    base, insert = shapes()

    def measure(first, second):
        role = "original" if first is base else "seated" if second is insert else "swept"
        return float("nan") if role == measurement else _intersect(first, second)

    monkeypatch.setattr(clearance_pocket, "_intersect", measure)
    result, host = fit_pocket(base, insert, "+Z", bands=6)
    assert not result["passed"]
    assert result["reason"] == "nonfinite_overlap_measurement"
    assert host is None
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("joint", [(1, 2), (2, 1)])
def test_joint_report_keeps_nonfinite_original_overlap_out_of_json(tmp_path, monkeypatch, joint):
    from colorsplit import body_audit

    path = tmp_path / "joint.glb"
    base, insert = shapes()
    scene = trimesh.Scene([base.apply_scale(.001), insert.apply_scale(.001)])
    path.write_bytes(scene.export(file_type="glb"))
    monkeypatch.setattr(body_audit, "_intersect", lambda *args: float("nan"))

    report = body_audit.audit(path, target_mm=12, joint=joint, joint_direction="+Z")
    assert report["candidate_pair_intersections"][0]["intersection_mm3"] is None
    pocket = report["pocket_trial"]
    assert (pocket["host_group"], pocket["insert_group"]) == joint
    trial, = pocket["directions"]
    assert trial["reason"] == "nonfinite_overlap_measurement"
    assert not trial["passed"]
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize(("backend", "error_type", "reason"), [
    ("_band_profiles", "hull", "pocket_hull_failed"),
    ("_bool", "runtime", "pocket_geometry_backend_failed"),
    ("_bool", "invalid_volume", "pocket_geometry_backend_failed"),
])
def test_joint_report_keeps_other_directions_after_geometry_failure(tmp_path, monkeypatch, backend, error_type, reason):
    from scipy.spatial import QhullError
    from colorsplit import body_audit, clearance_pocket

    path = tmp_path / "joint.glb"
    base, insert = shapes()
    scene = trimesh.Scene([base.apply_scale(.001), insert.apply_scale(.001)])
    path.write_bytes(scene.export(file_type="glb"))
    operation = getattr(clearance_pocket, backend)
    errors = {
        "hull": QhullError("Injected hull failure"),
        "runtime": RuntimeError("Injected geometry failure"),
        "invalid_volume": ValueError("Not all meshes are volumes!"),
    }
    calls = 0

    def fail_first(*args):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise errors[error_type]
        return operation(*args)

    monkeypatch.setattr(clearance_pocket, backend, fail_first)
    directions = body_audit.audit(path, target_mm=12, joint=(1, 2))["pocket_trial"]["directions"]
    assert [trial["direction"] for trial in directions] == list(DIRECTIONS)
    assert not directions[0]["passed"]
    assert directions[0]["reason"] == reason
    assert directions[4]["passed"]


def test_joint_report_survives_unavailable_original_overlap(tmp_path, monkeypatch):
    from colorsplit import body_audit, clearance_pocket

    path = tmp_path / "joint.glb"
    base, insert = shapes()
    scene = trimesh.Scene([base.apply_scale(.001), insert.apply_scale(.001)])
    path.write_bytes(scene.export(file_type="glb"))

    def unavailable(*args):
        raise RuntimeError("Injected positional overlap failure")

    pocket_intersections = []

    def measure(*args):
        pocket_intersections.append(args)
        return _intersect(*args)

    monkeypatch.setattr(body_audit, "_intersect", unavailable)
    monkeypatch.setattr(clearance_pocket, "_intersect", measure)
    report = body_audit.audit(path, target_mm=12, joint=(1, 2))
    assert pocket_intersections == []
    assert report["candidate_pair_intersections"][0]["intersection_mm3"] is None
    directions = report["pocket_trial"]["directions"]
    assert [trial["direction"] for trial in directions] == list(DIRECTIONS)
    assert all(not trial["passed"] and trial["reason"] == "original_overlap_unavailable"
               and trial["original_overlap_mm3"] is None for trial in directions)
    json.dumps(report, allow_nan=False)



def test_pocket_directions_measures_overlap_when_omitted():
    from colorsplit.clearance_pocket import fit_pocket_directions

    base, insert = shapes()
    report, = fit_pocket_directions(base, insert, direction="+Z")
    assert report["passed"]
    assert report["original_overlap_mm3"] == pytest.approx(8.)


def test_pocket_reads_host_axis_without_projecting_mesh(monkeypatch):
    base, insert = shapes()
    vertices = trimesh.Trimesh.vertices

    class HostVertices(np.ndarray):
        def __matmul__(self, frame):
            pytest.fail("Pocket travel only needs the host extent on the extraction axis")

    def track(mesh):
        points = vertices.fget(mesh)
        return points.view(HostVertices) if mesh is base else points

    monkeypatch.setattr(trimesh.Trimesh, "vertices", property(track, vertices.fset))
    result, host = fit_pocket(base, insert, "+Z", bands=6)
    assert result["passed"] and host.is_volume
    assert result["extraction_travel_mm"] == pytest.approx(3.25)


def test_pocket_reports_unmeasured_removal_as_json_null(monkeypatch):
    from colorsplit import clearance_pocket

    base, insert = shapes()
    boolean = clearance_pocket._bool
    volume = trimesh.Trimesh.volume
    carved = None

    def track_cut(operation, *meshes):
        nonlocal carved
        result = boolean(operation, *meshes)
        if operation == "difference":
            carved = result
        return result

    def measure(mesh):
        return float("inf") if mesh is carved else volume.fget(mesh)

    monkeypatch.setattr(clearance_pocket, "_bool", track_cut)
    monkeypatch.setattr(trimesh.Trimesh, "volume", property(measure))
    report, host = fit_pocket(base, insert, "+Z")
    assert not report["passed"] and host is None
    assert report["reason"] == "nonfinite_host_removal"
    assert report["removed_host_mm3"] is None
    assert report["removed_host_fraction"] is None
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize("retry_fails", [False, True])
@pytest.mark.parametrize("first_error", [None, ValueError, RuntimeError])
def test_banded_pocket_retries_failed_union_in_double_precision(monkeypatch, retry_fails, first_error):
    from colorsplit import clearance_pocket, face_sweep
    from colorsplit.engine import _bool

    base, insert = shapes()
    unions = 0

    def split_first_union(operation, *meshes):
        nonlocal unions
        if operation == "union":
            unions += 1
            if unions == 1:
                if first_error is not None:
                    raise first_error("Injected standard-precision failure")
                extra = meshes[0].copy().apply_translation([20, 0, 0])
                return trimesh.util.concatenate([meshes[0], extra])
        return _bool(operation, *meshes)

    retry = face_sweep.boolean64
    retry_operations = []

    def measure_retry(operation, *meshes):
        retry_operations.append(operation)
        if retry_fails:
            raise ValueError("Injected double-precision failure")
        return retry(operation, *meshes)

    monkeypatch.setattr(clearance_pocket, "_bool", split_first_union)
    monkeypatch.setattr(face_sweep, "boolean64", measure_retry)
    if retry_fails and first_error is not None:
        with pytest.raises(first_error, match="Injected standard-precision failure"):
            fit_pocket(base, insert, "+Z", bands=6)
        assert retry_operations == ["union"]
        return

    report, host = fit_pocket(base, insert, "+Z", bands=6)
    assert retry_operations == ["union"]
    if retry_fails:
        assert not report["passed"]
        assert report["reason"] == "invalid_cut_envelope"
        assert host is None
        return
    assert unions == 2
    assert report["passed"] and host.is_volume
    assert report["swept_gap_envelope_intersection_mm3"] == 0
    assert report["assembled_overlap_mm3"] == 0



def test_joint_refuses_collision_free_channel_that_exceeds_source_shape_limit():
    from colorsplit.clearance_pocket import fit_pocket_directions

    base = trimesh.creation.box(extents=[40, 20, 20])
    insert = trimesh.creation.box(extents=[4, 4, 4])
    pair, _ = fit_pocket(base, insert, "+X")
    assert pair["passed"]
    assert pair["swept_gap_envelope_intersection_mm3"] <= 1e-5

    trial, = fit_pocket_directions(base, insert, direction="+X", sources=(base, insert))
    assert trial["pair_clearance_passed"]
    assert not trial["passed"]
    assert trial["reason"] == "pocket_shape_deviation_exceeded"
    assert trial["host_shape_deviation"]["source_to_candidate_p95_mm"] < 1.5
    assert trial["host_shape_deviation"]["candidate_to_source_p95_mm"] > 1.5


def test_joint_refuses_when_shape_measurement_is_unavailable(monkeypatch):
    from colorsplit import clearance_pocket

    base, insert = shapes()
    monkeypatch.setattr(clearance_pocket, "_shape_p95", lambda *args: None)

    trial, = clearance_pocket.fit_pocket_directions(base, insert, direction="+Z", sources=(base, insert))
    assert trial["pair_clearance_passed"]
    assert not trial["passed"]
    assert trial["reason"] == "pocket_shape_measurement_unavailable"
    json.dumps(trial, allow_nan=False)
