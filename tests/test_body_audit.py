import json
import subprocess
import sys

import numpy as np
import pytest
import trimesh

from colorsplit.body_audit import audit


def test_audit_glb_distinguishes_scene_instances_and_reports_overlap(tmp_path):
    scene = trimesh.Scene()
    box = trimesh.creation.box(extents=[.01,.01,.01])
    scene.add_geometry(box, geom_name="box", node_name="first")
    shift = np.eye(4)
    shift[0,3] = .005
    scene.graph.update(frame_to="second", geometry="box", matrix=shift)
    path = tmp_path / "synthetic.glb"
    path.write_bytes(scene.export(file_type="glb"))

    run = subprocess.run([sys.executable, "-m", "colorsplit", "inspect", str(path),
                          "--size", "15"], check=True, capture_output=True, text=True)
    rep = json.loads(run.stdout)
    assert rep["status"] == "diagnostic_only"
    assert rep["color_checked"] is rep["assembly_checked"] is rep["print_files_exported"] is False
    assert len(rep["source_groups"]) == 2
    for g in rep["source_groups"]:
        assert g["islands"] == g["watertight_islands"] == 1
        assert g["open_edges"] == 0
        assert g["volume_method"] == "weld_manifold"
        assert g["extent_mm"] == pytest.approx([10,10,10])
        assert g["source_to_candidate_p95_mm"] < 1e-5
        assert g["source_deviation"]["above_threshold_samples"] == 0
        assert g["source_deviation"]["islands"] == []
        assert g["candidate_deviation"]["above_threshold_samples"] == 0
        assert g["candidate_deviation"]["sample_count"] == 1200
        assert "visibility" not in g["source_deviation"]
    assert rep["candidate_pair_intersections"] == [
        {"groups":[1,2],"intersection_mm3":pytest.approx(500.,rel=1e-5)}]
    assert list(tmp_path.iterdir()) == [path]


def test_open_stl_not_silently_counted_as_closed(tmp_path):
    cube = trimesh.creation.box()
    cube.update_faces(np.arange(12) != 0)
    path = tmp_path / "open.stl"
    cube.export(path)
    rep = audit(path)
    g, = rep["source_groups"]
    assert g["islands"] == 1 and g["watertight_islands"] == 0
    assert g["open_edges"] == 3
    assert g["volume_method"] == "single_volume_required"
    assert "candidate_volume_mm3" not in g
    assert not rep["candidate_pair_intersections"]


def test_inspect_validates_scale_and_pitch(tmp_path):
    with pytest.raises(ValueError,match="Audit size"):
        audit(tmp_path / "unused",target_mm=float("nan"))
    with pytest.raises(ValueError,match="Audit repair pitch"):
        audit(tmp_path / "unused",repair_pitch_mm=.01)


def test_multi_primitive_glb_keeps_one_source_group(tmp_path):
    import struct

    cube = trimesh.creation.box(extents=[.01,.01,.01])
    half = np.arange(len(cube.faces)) < len(cube.faces) // 2
    a = cube.copy()
    b = cube.copy()
    a.update_faces(half)
    b.update_faces(~half)
    scene = trimesh.Scene([a, b])
    blob = scene.export(file_type="glb")
    json_size = struct.unpack_from("<I",blob,12)[0]
    doc = json.loads(blob[20:20 + json_size])
    doc["meshes"][0]["primitives"].extend(doc["meshes"][1]["primitives"])
    doc["nodes"] = [{"mesh": 0}]
    doc["scenes"] = [{"nodes": [0]}]
    doc["scene"] = 0
    payload = json.dumps(doc).encode()
    payload += b" " * (-len(payload) % 4)
    rest = blob[20 + json_size:]
    path = tmp_path / "synthetic-multi.glb"
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,20 + len(payload) + len(rest),
                                len(payload),b"JSON") + payload + rest)
    g, = audit(path)["source_groups"]
    assert g["faces"] == 12 and g["islands"] == 1
    assert g["volume_method"] == "weld_manifold"


def test_inspect_localizes_deviation_hidden_by_group_percentile(tmp_path):
    outer = trimesh.creation.box(extents=[.01] * 3)
    inner = trimesh.creation.box(extents=[.001] * 3)
    path = tmp_path / "nested-shells.stl"
    trimesh.util.concatenate([outer, inner]).export(path)

    run = subprocess.run([sys.executable, "-m", "colorsplit", "inspect", str(path),
                          "--size", "65", "--repair-pitch", "0.85", "--check-visible-deviation",
                          "--check-deviation-surface"],
                         check=True, capture_output=True, text=True)
    group, = json.loads(run.stdout)["source_groups"]
    assert group["islands"] == group["watertight_islands"] == 2
    assert group["source_to_candidate_p95_mm"] < 1.5
    deviation = group["source_deviation"]
    assert deviation["threshold_mm"] == 1.5
    assert deviation["sample_count"] == 1200
    assert deviation["islands_with_deviation"] == 1
    island, = deviation["islands"]
    assert island["first_clean_face"] == 12
    assert island["above_threshold_samples"] == island["sample_count"] > 0
    assert deviation["above_threshold_samples"] == island["above_threshold_samples"]
    assert island["surface_area_fractions"] == pytest.approx({
        "buried": 1, "within_limit": 0, "outside_limit": 0, "unresolved": 0,
    })
    assert island["max_distance_mm"] > 25
    assert island["first_hit_samples"] == 0
    assert deviation["visibility"] == {
        "status": "measured", "directions": 26, "first_hit_samples": 0,
    }
    assert group["candidate_deviation"]["visibility"] == {
        "status": "measured", "directions": 26, "first_hit_samples": 0,
    }
    reverse_area = group["candidate_deviation"]["surface_area_fractions"]
    assert reverse_area["above_limit"] == 0
    assert sum(reverse_area.values()) == pytest.approx(1)
    assert list(tmp_path.iterdir()) == [path]

def test_visible_deviation_counts_exposed_sample_only_once():
    from colorsplit.body_audit import _first_hit_samples

    outer = trimesh.creation.box(extents=[10.] * 3)
    inner = trimesh.creation.box(extents=[2.] * 3)
    source = trimesh.util.concatenate([outer, inner])
    points = np.array([[5., .4, .3], [1., .4, .3], [12., 12., 12.]])
    assert _first_hit_samples(source, points).tolist() == [True, False, False]


def test_candidate_deviation_counts_only_above_limit_first_hits(monkeypatch):
    from colorsplit import body_audit

    outer = trimesh.creation.box(extents=[10.] * 3)
    inner = trimesh.creation.box(extents=[2.] * 3)
    candidate = trimesh.util.concatenate([outer, inner])
    points = np.array([[5., .4, .3], [1., .4, .3], [-5., .4, .3]])
    args = (points, np.array([4, 16, 0]), np.array([2., 3., 1.5]), 1.5)

    report = body_audit._reverse_deviation(*args, visibility_mesh=candidate)
    assert report["visibility"]["first_hit_samples"] == 1
    assert [row["first_hit"] for row in report["witnesses"]] == [False, True]

    monkeypatch.setattr(body_audit, "_MAX_VISIBILITY_FACE_SAMPLES", 47)
    report = body_audit._reverse_deviation(*args, visibility_mesh=candidate)
    assert report["visibility"] == {"status": "ray_budget_exceeded"}
    assert all("first_hit" not in row for row in report["witnesses"])


def test_solid_occupancy_cancels_opposing_contact_surfaces():
    from colorsplit.body_audit import _solid_occupancy

    left = trimesh.creation.box().apply_translation([-0.5, 0, 0])
    right = trimesh.creation.box().apply_translation([0.5, 0, 0])
    touching = trimesh.util.concatenate([left, right])
    points = np.array([[-0.6, 0.13, 0.27], [0.6, 0.13, 0.27], [1.2, 0.13, 0.27]])
    assert _solid_occupancy(touching, points).tolist() == [1, 1, -1]

    overlap = trimesh.util.concatenate([left, right.copy().apply_translation([-0.25, 0, 0])])
    assert _solid_occupancy(overlap, np.array([[-0.1, 0.13, 0.27]])).tolist() == [0]
    cavity = trimesh.creation.box(extents=[0.2, 0.2, 0.2]).apply_translation([-0.5, 0, 0])
    cavity.invert()
    hollow = trimesh.util.concatenate([left, cavity])
    assert _solid_occupancy(hollow, np.array([[-0.5, 0, 0]])).tolist() == [-1]
    left.update_faces(np.arange(len(left.faces)) != 0)
    assert _solid_occupancy(left, points).tolist() == [0, 0, 0]


@pytest.mark.parametrize("count", [5, 6, 7])
def test_inspect_bounds_straight_extraction_to_six_groups(tmp_path, count):
    scene = trimesh.Scene()
    for index in range(count):
        mesh = trimesh.creation.box(extents=[.01] * 3)
        scene.add_geometry(mesh.apply_translation([.02 * index, 0, 0]))
    path = tmp_path / "assembly.glb"
    path.write_bytes(scene.export(file_type="glb"))

    run = subprocess.run([sys.executable, "-m", "colorsplit", "inspect", str(path),
                          "--size", "65", "--check-assembly"],
                         check=True, capture_output=True, text=True)
    report = json.loads(run.stdout)
    assert len(report["source_groups"]) == count
    assert report["assembly_checked"] is (count <= 6)
    if count == 7:
        assert "assembly_trial" not in report
        assert "2–6 solid candidates" in report["assembly_diagnostic_warning"]
        return
    trial = report["assembly_trial"]
    assert len(trial["trimmed_pair_intersections"]) == count * (count - 1) // 2
    assert len(trial["tested_directions"]) == 6 * count
    assert {step["group"] for step in trial["certified_digital_extraction_order"]} == set(range(1, count + 1))
    assert trial["sampled_extraction_order_not_certified"] is None
    assert trial["mounting_clearance_verified"] is trial["physical_fit_verified"] is False
    assert list(tmp_path.iterdir()) == [path]


def test_assembly_and_joint_name_the_unreconstructed_source_group(tmp_path):
    closed = trimesh.creation.box()
    opened = closed.copy().apply_translation([2, 0, 0])
    opened.update_faces(np.arange(len(opened.faces)) != 0)
    path = tmp_path / "mixed.glb"
    path.write_bytes(trimesh.Scene([closed, opened]).export(file_type="glb"))

    report = audit(path, check_assembly=True)
    opened_group, = [g["group"] for g in report["source_groups"] if g["open_edges"]]
    reason = f"{opened_group} (single_volume_required)"
    assert reason in report["assembly_diagnostic_warning"]
    assert not report["assembly_checked"]
    assert "assembly_trial" not in report

    with pytest.raises(ValueError) as error:
        audit(path, joint=(1, 2))
    assert reason in str(error.value)


@pytest.mark.parametrize("unavailable", ["source", "candidate"])
@pytest.mark.parametrize("error", [None, ValueError, RuntimeError])
def test_body_audit_reports_unavailable_surface_distance(tmp_path, monkeypatch, unavailable, error):
    from colorsplit import body_audit

    path = tmp_path / "box.glb"
    trimesh.Scene(trimesh.creation.box(extents=[.01, .01, .01])).export(path)
    closest = body_audit._closest
    calls = 0

    def measure(mesh, points):
        nonlocal calls
        calls += 1
        invalid = calls == (1 if unavailable == "source" else 2)
        if invalid and error is not None:
            raise error("Injected proximity failure")
        distances, indices = closest(mesh, points)
        if invalid:
            distances[0] = np.nan
        return distances, indices

    monkeypatch.setattr(body_audit, "_closest", measure)
    report = audit(path, target_mm=15)
    group, = report["source_groups"]
    assert group["candidate_volume_mm3"] == pytest.approx(15 ** 3)
    if unavailable == "source":
        assert group["source_to_candidate_p95_mm"] is None
        assert group["source_deviation"] is None
        assert group["candidate_to_source_p95_mm"] == pytest.approx(0)
    else:
        assert group["candidate_to_source_p95_mm"] is None
        assert group["source_to_candidate_p95_mm"] == pytest.approx(0)
        assert group["source_deviation"]["above_threshold_samples"] == 0
    json.dumps(report, allow_nan=False)


def test_surface_deviation_detects_exposed_area_with_interior_centroid():
    from colorsplit.body_audit import _bound_deviation_surface

    box = trimesh.creation.box(extents=[2, 2, 2])
    triangle = np.array([[[-2., -.5, 0.], [-2., .5, 0.], [4., 0., 0.]]])
    assert box.contains(triangle.mean(axis=1)).all()
    result = _bound_deviation_surface(box, triangle, .5, budget=4096)
    assert result["buried"] > 0
    assert result["outside_limit"] > 0
    assert result["within_limit"] > 0
    assert sum(result.values()) == pytest.approx(1)


def test_reverse_area_certifies_large_parallel_patch_and_preserves_budget_uncertainty():
    from colorsplit.body_audit import _bound_reverse_area

    triangle = np.array([[0., 0., 0.], [10., 0., 0.], [0., 10., 0.]])
    source = trimesh.Trimesh(vertices=triangle, faces=[[0, 1, 2]], process=False)
    near = triangle + [0, 0, .5]
    far = triangle + [0, 0, 10.]
    patches = np.stack((near, far))

    assert _bound_reverse_area(source, patches, 1.5, budget=8) == pytest.approx({
        "within_limit": .5, "above_limit": .5, "unresolved": 0,
    })
    assert _bound_reverse_area(source, patches, 1.5, budget=4) == pytest.approx({
        "within_limit": .5, "above_limit": 0, "unresolved": .5,
    })



def test_reverse_deviation_preserves_count_and_ranks_bounded_witnesses():
    from colorsplit.body_audit import _reverse_deviation

    points = np.column_stack((np.arange(12), np.zeros((12, 2))))
    distances = np.array([0., 1.5, 3., 4., 2., 5., 6., 7., 8., 8., 9., 10.])
    report = _reverse_deviation(points, np.arange(100, 112), distances, 1.5)

    assert report["sample_count"] == 12
    assert report["above_threshold_samples"] == 10
    assert [row["candidate_face"] for row in report["witnesses"]] == [111, 110, 108, 109, 107, 106, 105, 103]
    assert report["witnesses"][0]["position_mm"] == [11., 0., 0.]
    assert report["witnesses"][0]["distance_mm"] == 10.
