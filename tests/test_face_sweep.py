import numpy as np
import pytest
import trimesh

from benchmarks.planar_color_shell import planar_color_shell
from benchmarks.register_planar_panel import fit_panel_registration
from colorsplit.clearance_pocket import _frame, fit_pocket
from colorsplit.engine import _bool
from colorsplit.face_sweep import _gap_vertices, boolean64, boolean64_with_sources, face_envelope


def box(extents, at=(0,0,0)):
    return trimesh.creation.box(extents=extents).apply_translation(at)


def u_shape():
    return _bool("union",box([2,8,2],[-3,0,0]),box([2,8,2],[3,0,0]),
                 box([8,2,2],[0,-3,0]))


def test_preserves_stock_in_concavity_while_protecting_continuous_gap():
    u=u_shape()
    base=box([16,16,6],[0,0,-2])
    old,_=fit_pocket(base,u,"+Z",removal_budget=.15)
    new,host=fit_pocket(base,u,"+Z",removal_budget=.15,nonconvex=True)
    assert old["passed"] and new["passed"], (old,new)
    assert new["removed_host_mm3"]<.75*old["removed_host_mm3"]
    bridge=box([2,2,2],[0,1.5,-.5])
    assert boolean64("intersection",host,bridge).volume==pytest.approx(bridge.volume)
    for dz in np.linspace(0,new["extraction_travel_mm"],17):
        moved=u.copy().apply_translation([0,.25,dz])
        assert abs(float(boolean64("intersection",host,moved).volume))<1e-5


@pytest.mark.parametrize("profile", ["box", "rounded"])
def test_sweep_catches_thin_midpath_obstruction_on_rotated_axis(profile):
    moving=box([2,2,2])
    obstacle=box([.03,.4,.4],[-3.1,0,0])
    assert abs(float(boolean64("intersection",moving,obstacle).volume))<1e-5
    e=face_envelope(moving,_frame("-X"),10.,.25,gap_profile=profile)
    assert boolean64("intersection",e,obstacle).volume>0
    assert abs(float(boolean64("intersection",moving.copy().apply_translation([-8,0,0]),obstacle).volume))<1e-5


def test_rounded_gap_hull_contains_the_unit_ball_and_fits_within_the_cube():
    vertices = _gap_vertices("rounded")
    hull = trimesh.convex.convex_hull(vertices)
    plane_offsets = np.einsum("ij,ij->i", hull.face_normals, hull.triangles[:, 0])
    assert plane_offsets.min() == pytest.approx(1.)
    assert np.abs(vertices).max() == pytest.approx(1.)
    assert hull.volume < 8.


def test_excess_triangle_count_cannot_silently_return_loose_envelope():
    with pytest.raises(ValueError,match="triangle budget"):
        face_envelope(u_shape(),_frame("+Z"),10.,.25,max_faces=1)


@pytest.mark.parametrize("frame", [np.diag([.5, .5, 1.]), np.diag([-1., 1., 1.])])
def test_face_sweep_refuses_frames_that_shrink_or_reflect_the_envelope(frame):
    with pytest.raises(ValueError, match="right-handed orthonormal frame"):
        face_envelope(box([2, 2, 2]), frame, 4., .25)


def test_face_sweep_rejects_an_infinite_top_plane():
    with pytest.raises(ValueError, match="top must be finite"):
        face_envelope(box([2, 2, 2]), np.eye(3), np.inf, .25)


def test_boolean_sources_distinguish_stock_from_inverted_cut_faces():
    stock = box([4, 4, 4])
    cutter = box([2, 2, 4], at=(.5, 0, 1))
    result, operands, faces = boolean64_with_sources("difference", stock, cutter)
    assert result.is_volume
    assert result.volume == pytest.approx(boolean64("difference", stock, cutter).volume)
    assert set(operands) == {0, 1}
    for operand, mesh, sign in ((0, stock, 1), (1, cutter, -1)):
        selected = operands == operand
        normals = mesh.face_normals[faces[selected]]
        offsets = result.triangles[selected] - mesh.triangles[faces[selected], :1]
        assert np.allclose(np.einsum("fvi,fi->fv", offsets, normals), 0)
        assert np.allclose(result.face_normals[selected], sign * normals)


def test_empty_boolean_preserves_empty_source_arrays():
    stock = box([2, 2, 2])
    result, operands, faces = boolean64_with_sources("difference", stock, stock)
    assert len(result.faces) == len(operands) == len(faces) == 0


def test_planar_color_shell_closes_inward_and_stays_inside_stock():
    stock = box([2, 3, 4])
    face_ids = np.flatnonzero(stock.face_normals[:, 2] > .99)
    shell, direction = planar_color_shell(stock, face_ids, .6)
    assert shell.is_volume
    assert tuple(direction) == (0, 0, 1)
    assert shell.bounds[:, 2] == pytest.approx((1.4, 2))
    assert shell.volume == pytest.approx(3.6)
    with pytest.raises(ValueError, match="protrudes"):
        planar_color_shell(stock, face_ids, 4.1)


def test_panel_registration_preserves_exterior_and_checks_key_attachment():
    stock = box([6, 6, 5])
    top = np.flatnonzero(stock.face_normals[:, 2] > .99)
    panel, _ = planar_color_shell(stock, top, .6)
    keyed, retained, _, report = fit_panel_registration(stock, panel, "+Z", [[0, 0, 1, 1, .6]])
    assert keyed.is_volume and retained.is_volume
    assert keyed.bounds[1, 2] == pytest.approx(panel.bounds[1, 2])
    assert keyed.volume == pytest.approx(panel.volume + .6)
    assert report["seated_overlap_mm3"] == pytest.approx(0, abs=1e-9)
    assert report["sweep_host_mm3"] == pytest.approx(0, abs=1e-9)
    with pytest.raises(ValueError, match="beyond the panel back"):
        fit_panel_registration(stock, panel, "+Z", [[3, 0, 1, 1, .6]])
