from pathlib import Path
import sys

import numpy as np
import pytest
import trimesh as tr

BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"
sys.path.insert(0, str(BENCHMARKS))
try:
    from audit_voxel_isolevel import evaluate, surface
finally:
    sys.path.remove(str(BENCHMARKS))


def test_midpoint_matches_reference_and_offset_moves_both_sides():
    mask = np.ones((3, 4, 5), dtype=bool)
    origin = np.array([4.5, 6, 8])
    pitch = .6
    reference = tr.voxel.ops.matrix_to_marching_cubes(mask, pitch)
    reference.apply_translation(origin)
    baseline = surface(mask, pitch, origin, .5)
    inset = surface(mask, pitch, origin, .75)
    for result in (baseline, inset):
        assert result.is_volume and len(result.split()) == 1
    assert np.allclose(reference.bounds, baseline.bounds)
    assert baseline.volume == pytest.approx(reference.volume)
    assert np.allclose(inset.bounds[0], baseline.bounds[0] + .15)
    assert np.allclose(inset.bounds[1], baseline.bounds[1] - .15)
    assert inset.volume < baseline.volume


def test_closed_mesh_bypasses_alternate_reconstruction():
    assert evaluate(tr.creation.box()) == {"status": "single_solid_control"}


def test_thin_rib_shrinks_despite_retaining_positive_single_solid():
    sys.path.insert(0, str(BENCHMARKS))
    try:
        from measure_isolevel_rib import measure
    finally:
        sys.path.remove(str(BENCHMARKS))
    for voxels, widths in ((1, (.6, .24, .12)), (2, (1.2, .84, .72))):
        for level, width in zip((.50, .80, .90), widths):
            result = measure(voxels, level)
            assert result["positive_single_solid"]
            assert result["cross_section_width_mm"] == pytest.approx(width, abs=1e-5)
