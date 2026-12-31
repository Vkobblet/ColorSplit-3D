import numpy as np
import pytest
import trimesh

from colorsplit.assembly_audit import _envelope, _path_test, audit_assembly, trim_overlaps


def box(extents, center):
    return trimesh.creation.box(extents=extents).apply_translation(center)


def test_overlapping_solids_keep_priority_without_inventing_clearance():
    a, b = box([10,10,10],[0,0,0]), box([10,10,10],[8.75,0,0])
    parts, pairs = trim_overlaps([a,b])
    assert [p.volume for p in parts] == pytest.approx([1000,875])
    assert pairs[0]["intersection_mm3"] < 1e-6
    trial = audit_assembly([a,b])
    assert trial["trimmed_volume_mm3"] == pytest.approx(125)
    assert not trial["mounting_clearance_verified"]
    assert not trial["physical_fit_verified"]


def test_disjoint_boxes_find_fully_checked_order():
    trial = audit_assembly([box([2,2,2],[0,0,0]),box([2,2,2],[5,0,0])])
    assert len(trial["certified_digital_extraction_order"]) == 2
    assert trial["sampled_extraction_order_not_certified"] is None


def test_envelope_detects_contact_between_clear_samples(monkeypatch):
    moving = box([.06,.2,.2],[0,0,0])
    blocker = box([.06,.2,.2],[2.5,0,0])
    direction = np.array([1.,0.,0.])
    envelope = _envelope(moving,direction,10)
    if envelope is None:
        pytest.skip("This Manifold build has no Minkowski sweep.")

    def unexpected_copy():
        pytest.fail("All sampled positions already clear the fixed bounds")

    monkeypatch.setattr(moving, "copy", unexpected_copy)
    assert _path_test(moving,blocker,direction,10,lambda: envelope) == "not_certified_envelope_contact"


def test_continuous_envelope_can_clear_a_path_even_if_gen_bounds_overlap():
    moving = box([.4,.4,.4],[0,0,0])
    # Off the moving path, but the fixed part's AABB overlaps with it.
    bar1 = box([.2,.6,1.3],[2.5,.7,.35])
    bar2 = box([.2,1.3,.6],[2.5,.35,.7])
    from colorsplit.engine import _bool
    fixed = _bool("union",bar1,bar2)
    assert fixed.is_volume
    direction = np.array([1.,0.,0.])
    envelope = _envelope(moving,direction,10)
    if envelope is None:
        pytest.skip("This Manifold build has no Minkowski sweep.")
    # Neither a collision nor box-AABB separation may accidentally pass this assertion.
    assert _path_test(moving,fixed,direction,10,lambda: envelope) == "clear_swept_envelope"


def test_retries_priority_when_first_choice_severs_a_part():
    wall = box([1,4,4],[0,0,0])
    beam = box([6,1,1],[0,0,0])
    with pytest.raises(ValueError,match="disconnected"):
        trim_overlaps([wall,beam])
    trial = audit_assembly([wall,beam])
    assert trial["priority_order"] == [2,1]
    assert len(trial["allocation_failures"]) == 1
    assert trial["trimmed_pair_intersections"][0]["groups"] == [1, 2]
    assert trial["trimmed_pair_intersections"][0]["intersection_mm3"] < 1e-6


def test_allocation_reuses_verified_pair_intersections(monkeypatch):
    from colorsplit import assembly_audit

    original_intersect = assembly_audit._intersect
    measurements = []

    def measure(first, second):
        measurements.append((first, second))
        return original_intersect(first, second)

    monkeypatch.setattr(assembly_audit, "_intersect", measure)
    base = box([10, 10, 10], [0, 0, 0])
    insert = box([10, 10, 10], [8.75, 0, 0])
    parts, pairs, order, failures, _ = assembly_audit._allocate([base, insert])
    assert order == (0, 1)
    assert not failures
    assert pairs == [{"groups": [1, 2], "intersection_mm3": 0.0}]
    assert sum(first is parts[0] and second is parts[1] for first, second in measurements) == 1


def test_disjoint_swept_bounds_skip_envelope_construction(monkeypatch):
    from colorsplit import assembly_audit

    def unexpected_envelope(*args):
        pytest.fail("Swept bounds already separate both groups")

    monkeypatch.setattr(assembly_audit, "_envelope", unexpected_envelope)
    trial = audit_assembly([box([2, 2, 2], [0, 0, 0]), box([2, 2, 2], [5, 5, 0])])
    assert len(trial["certified_digital_extraction_order"]) == 2
    assert all(set(entry["blockers"].values()) == {"clear_swept_bounds"}
               for entry in trial["tested_directions"])


def test_direction_trials_reuse_verified_seated_pairs(monkeypatch):
    from colorsplit import assembly_audit

    meshes = [box([10, 10, 10], [0, 0, 0]), box([10, 10, 10], [8.75, 0, 0])]
    allocated = assembly_audit._allocate(meshes)
    first, second = allocated[0]
    monkeypatch.setattr(assembly_audit, "_allocate", lambda meshes, *, sources: allocated)
    intersect = assembly_audit._intersect

    def measure(moving, fixed):
        if (moving is first and fixed is second) or (moving is second and fixed is first):
            raise RuntimeError("Seated overlap was already verified during allocation")
        return intersect(moving, fixed)

    monkeypatch.setattr(assembly_audit, "_intersect", measure)
    trial = audit_assembly(meshes)
    assert len(trial["tested_directions"]) == 12
    assert any("sample_collision" in row["blockers"].values() for row in trial["tested_directions"])


def test_direction_reuses_translated_sample_across_blockers(monkeypatch):
    from colorsplit import assembly_audit

    moving = box([2, 2, 2], [0, 0, 0])
    blockers = [box([1, 1, 1], [x, 0, 0]) for x in (-1.5, 1.5)]
    intersect = assembly_audit._intersect
    samples = []

    def measure(first, second):
        if (any(second is blocker for blocker in blockers)
                and np.allclose(first.extents, [2, 2, 2])
                and np.allclose(first.bounds.mean(axis=0), [0, 0, .12])):
            samples.append(first)
        return intersect(first, second)

    monkeypatch.setattr(assembly_audit, "_intersect", measure)
    trial = audit_assembly([moving, *blockers])
    assert len(samples) == 2
    assert samples[0] is samples[1]
    assert len(trial["tested_directions"]) == 18


def test_sample_collision_skips_envelope_construction(monkeypatch):
    from colorsplit import assembly_audit

    moving = box([2, 2, 2], [0, 0, 0])
    blocker = box([2, 2, 2], [3, 0, 0])
    envelope = assembly_audit._envelope
    built = []

    def track(mesh, direction, distance):
        built.append((mesh, tuple(direction)))
        return envelope(mesh, direction, distance)

    monkeypatch.setattr(assembly_audit, "_envelope", track)
    trial = audit_assembly([moving, blocker])
    assert trial["tested_directions"][0]["blockers"] == {"2": "sample_collision"}
    assert not any(mesh is moving and axis == (1, 0, 0) for mesh, axis in built)


def test_trim_validates_unchanged_solids_once(monkeypatch):
    from colorsplit import assembly_audit

    first = box([2, 2, 2], [0, 0, 0])
    second = box([2, 2, 2], [5, 0, 0])
    validate = assembly_audit._one
    validated = []

    def track(mesh):
        validated.append(mesh)
        return validate(mesh)

    monkeypatch.setattr(assembly_audit, "_one", track)
    parts, pairs = trim_overlaps([first, second])
    assert parts[0] is first and parts[1] is second
    assert pairs == [{"groups": [1, 2], "intersection_mm3": 0.0}]
    assert len(validated) == 2
    assert validated[0] is first and validated[1] is second


def test_reuses_fixed_manifold_across_sweep_certifications(monkeypatch):
    import manifold3d as md
    from colorsplit import assembly_audit

    moving = box([2, 2, 2], [0, 0, 0])
    blocker = box([1, 1, 1], [1.5, 0, 0])
    # Stub sweep construction so the counter observes only fixed meshes.
    envelope = md.Manifold.cube((1., 1., 1.)).translate((20., 20., 20.))
    monkeypatch.setattr(assembly_audit, "_envelope", lambda *args: envelope)

    mesh_type = md.Mesh
    conversions = []

    def track(*, vert_properties, tri_verts):
        if np.array_equal(vert_properties, blocker.vertices):
            conversions.append(True)
        return mesh_type(vert_properties=vert_properties, tri_verts=tri_verts)

    monkeypatch.setattr(md, "Mesh", track)
    trial = audit_assembly([moving, blocker])
    paths = [row for row in trial["tested_directions"] if row["group"] == 1]
    assert sum(row["blockers"]["2"] == "clear_swept_envelope" for row in paths) > 1
    assert len(conversions) == 1


@pytest.mark.parametrize("stage", ["allocation", "post_trim", "seated", "sampled"])
def test_assembly_refuses_nonfinite_overlap(monkeypatch, stage):
    from colorsplit import assembly_audit

    first = box([2, 2, 2], [0, 0, 0])
    second = box([2, 2, 2], [3, 0, 0])

    def measure(a, b):
        if stage == "allocation" and a is second:
            return float("nan")
        if stage == "post_trim" and a is first:
            return float("nan")
        if stage == "seated" and a is first:
            return float("nan")
        if stage == "sampled" and a is not first:
            return float("nan")
        return 0.0

    monkeypatch.setattr(assembly_audit, "_intersect", measure)
    with pytest.raises(ValueError, match="nonfinite overlap"):
        if stage in ("allocation", "post_trim"):
            trim_overlaps([first, second])
        else:
            _path_test(first, second, np.array([1., 0., 0.]), 6., lambda: None)


@pytest.mark.parametrize("all_failing", [False, True])
def test_assembly_isolates_failed_path_measurements(monkeypatch, all_failing):
    from colorsplit import assembly_audit

    first = box([2, 2, 2], [0, 0, 0])
    second = box([2, 2, 2], [3, 0, 0])
    intersect = assembly_audit._intersect
    sample_attempts = 0

    def measure(moving, fixed):
        nonlocal sample_attempts
        if moving is not first and moving is not second:
            sample_attempts += 1
            if sample_attempts == 1 or all_failing:
                raise RuntimeError("Injected sampled overlap failure")
        return intersect(moving, fixed)

    if all_failing:
        monkeypatch.setattr(assembly_audit, "_separate", lambda *args: False)
    monkeypatch.setattr(assembly_audit, "_intersect", measure)
    report = audit_assembly([first, second])
    paths = report["tested_directions"]
    assert len(paths) == 12
    assert paths[0]["blockers"] == {"2": "path_measurement_unavailable"}
    if all_failing:
        assert report["certified_digital_extraction_order"] is None
        assert report["sampled_extraction_order_not_certified"] is None
    else:
        assert report["certified_digital_extraction_order"]



def test_allocation_retries_when_collision_free_trim_removes_surface():
    host = box([40, 40, 10], [0, 0, 0])
    insert = box([8, 8, 8], [18, 0, 0])
    _, pairs = trim_overlaps([host, insert])
    assert pairs[0]["intersection_mm3"] < 1e-6

    trial = audit_assembly([host, insert])

    assert trial["priority_order"] == [2, 1]
    failed_insert = trial["allocation_failures"][0]["shape_deviation"][1]
    assert failed_insert["source_to_trimmed_p95_mm"] > 1.5
    assert all(row["source_to_trimmed_p95_mm"] <= 1.5
               and row["trimmed_to_source_p95_mm"] <= 1.5
               for row in trial["shape_deviation"])


def test_allocation_refuses_extraction_when_both_orders_damage_surface():
    meshes = [box([10, 10, 10], [x, 0, 0]) for x in (0, 4)]

    trial = audit_assembly(meshes)

    assert len(trial["allocation_failures"]) == 2
    assert trial["shape_limit_mm"] == 1.5
    assert "tested_directions" not in trial
    assert trial["certified_digital_extraction_order"] is None


def test_allocation_checks_repaired_geometry_against_source_without_overlap():
    source = box([20, 20, 20], [0, 0, 0])
    repaired = box([10, 10, 10], [0, 0, 0])
    neighbor = box([10, 10, 10], [30, 0, 0])

    trial = audit_assembly([repaired, neighbor], sources=[source, neighbor])

    assert "tested_directions" not in trial
    directions = trial["allocation_failures"][0]["shape_deviation"][0]
    assert directions["source_to_trimmed_p95_mm"] > 1.5
    assert directions["trimmed_to_source_p95_mm"] > 1.5


@pytest.mark.parametrize("mode", ["nonfinite", "failed"])
def test_allocation_refuses_unavailable_shape_measurement(monkeypatch, mode):
    from colorsplit import assembly_audit

    def measure(mesh, points):
        if mode == "failed":
            raise RuntimeError("Distance measurement failed")
        return np.full(len(points), np.nan), None

    monkeypatch.setattr(assembly_audit, "_closest", measure)
    meshes = [box([10, 10, 10], [x, 0, 0]) for x in (0, 9)]

    trial = audit_assembly(meshes)

    assert "tested_directions" not in trial
    failed = trial["allocation_failures"][0]["shape_deviation"][1]
    assert failed["source_to_trimmed_p95_mm"] is None
    assert failed["trimmed_to_source_p95_mm"] is None
