import numpy as np
import pytest
import trimesh

from benchmarks.conforming_overlay import conform_overlay

pytest.importorskip("shapely", minversion="2.1")


def test_color_boundary_splits_the_neighbor_edge_without_opening_the_mesh():
    host = trimesh.creation.box()
    a, b, c = host.triangles[0]
    midpoint = (a + b) / 2
    fragments = np.array([[a, midpoint, c], [midpoint, b, c]])

    mesh, colors, skipped = conform_overlay(host, fragments, [0, 0], [5, 7])

    assert mesh.is_volume and not len(skipped)
    assert np.all(np.bincount(mesh.edges_unique_inverse) == 2)
    assert np.any(np.all(mesh.vertices == midpoint, axis=1))
    for color in (5, 7):
        assert mesh.area_faces[colors == color].sum() == pytest.approx(host.area_faces[0] / 2)
    assert mesh.volume == pytest.approx(host.volume)


def test_overlapping_swatches_stay_unassigned():
    host = trimesh.creation.box()
    a, b, c = host.triangles[0]
    half = [a, (a + b) / 2, c]

    mesh, colors, skipped = conform_overlay(host, [host.triangles[0], half], [0, 0], [5, 7])

    assert mesh.is_volume and not len(skipped)
    assert mesh.area_faces[colors == 5].sum() == pytest.approx(host.area_faces[0] / 2)
    assert 7 not in colors
    assert mesh.area_faces[colors < 0].sum() == pytest.approx(host.area - host.area_faces[0] / 2)
