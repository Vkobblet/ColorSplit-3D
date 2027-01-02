import numpy as np
import pytest
import trimesh

from benchmarks.ownership_bound import interior_ownership_bound


def test_ownership_bound_distinguishes_interior_depth_and_exterior_distance():
    solid = trimesh.creation.box(extents=[4, 4, 4])
    triangle = np.array([[0, 0, .55], [.02, 0, .55], [0, .02, .55]])
    vertices = np.vstack((triangle, triangle + [8, 0, 0]))
    source = trimesh.Trimesh(vertices, [[0, 1, 2], [3, 4, 5]], process=False)
    with_gap = interior_ownership_bound(source, solid, gap=.10, budget=100)
    assert with_gap["interior_conflict_fraction"] == pytest.approx(.5)
    assert with_gap["excluded_from_bound_fraction"] == pytest.approx(.5)
    assert with_gap["unresolved_fraction"] == pytest.approx(0.)
    no_gap = interior_ownership_bound(source, solid, gap=0., budget=100)
    assert no_gap["interior_conflict_fraction"] == 0
    assert no_gap["excluded_from_bound_fraction"] == 1


def test_ownership_bound_rejects_open_obstructions():
    solid = trimesh.creation.box()
    source = solid.copy()
    solid.update_faces(np.arange(len(solid.faces)) > 0)
    with pytest.raises(ValueError, match="closed"):
        interior_ownership_bound(source, solid)
