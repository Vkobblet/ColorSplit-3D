import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from verify_print_stl_pose import read_print_stl, register_pose, verify_axial_print_stl


def exported_box(axis):
    m = trimesh.creation.box(extents=[7.031, 11.051, 13.113])
    m.apply_translation([3.71, 2.92, -7.43])
    i = "XYZ".index(axis)
    pose = np.eye(4)
    pose[:3, :3] = np.eye(3)[[(i+1) % 3, (i+2) % 3, i]]
    dst = m.copy().apply_transform(pose)
    dst.apply_translation([-dst.bounds.mean(axis=0)[0], -dst.bounds.mean(axis=0)[1],
                           -dst.bounds[0, 2]])
    return m, dst


@pytest.mark.parametrize("axis", ["X", "Y", "Z"])
def test_accepts_rounded_stl_reordered_triangles_and_cyclic_faces(axis):
    m, dst = exported_box(axis)
    dst.faces = np.roll(dst.faces[::-1], 1, axis=1)
    pose, err = verify_axial_print_stl(m, dst.export(file_type="stl"), axis)
    assert np.linalg.det(pose[:3, :3]) == 1
    assert 0 < err < 1e-5


def test_rejects_closed_equal_vertex_set_with_a_different_diagonal():
    m, dst = exported_box("Z")
    # Re-triangulate one quad. Vertex locations, count, volume, and normals
    # are all unchanged, so a nearest-vertex test would accept this input.
    for a, (i, j, k) in enumerate(dst.faces):
        for b, f in enumerate(dst.faces):
            if a != b and set((i, j)) <= set(f) and np.allclose(dst.face_normals[a], dst.face_normals[b]):
                w = next(v for v in f if v not in (i, j))
                faces = dst.faces.copy()
                faces[a] = (k, i, w)
                faces[b] = (k, w, j)
                shifted = trimesh.Trimesh(vertices=dst.vertices, faces=faces, process=False)
                assert shifted.is_volume and np.isclose(shifted.volume, dst.volume)
                with pytest.raises(ValueError, match="Triangle connectivity"):
                    verify_axial_print_stl(m, shifted.export(file_type="stl"), "Z")
                return
    pytest.fail("No shared directed edge found")


def test_rejects_improper_transform_wrong_axis_reversed_winding_and_bad_blob():
    m, dst = exported_box("Z")
    with pytest.raises(ValueError, match="proper rigid"):
        register_pose(m, dst, np.diag([-1, 1, 1]))
    blob = dst.export(file_type="stl")
    with pytest.raises(ValueError, match="bijection"):
        verify_axial_print_stl(m, blob, "Y")
    dst.invert()
    with pytest.raises(ValueError, match="positive"):
        verify_axial_print_stl(m, dst.export(file_type="stl"), "Z")
    with pytest.raises(ValueError, match="binary STL"):
        read_print_stl(blob + b"\x00")


def test_rejects_ambiguous_near_coincident_positions():
    m = trimesh.util.concatenate([
        trimesh.creation.box(),
        trimesh.creation.box().apply_translation([1 + 3e-6, 0, 0]),
    ])
    dst = m.copy().apply_translation([-m.bounds.mean(axis=0)[0], 0, .5])
    with pytest.raises(ValueError, match="ambiguous"):
        verify_axial_print_stl(m, dst.export(file_type="stl"), "Z")
