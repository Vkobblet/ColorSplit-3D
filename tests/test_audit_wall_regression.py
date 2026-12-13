from pathlib import Path
import sys

import pytest
import trimesh as tr

BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"
sys.path.insert(0, str(BENCHMARKS))
try:
    from audit_wall_regression import compare
    from measure_isolevel_rib import control
finally:
    sys.path.remove(str(BENCHMARKS))


def test_new_thin_patch_distinguishes_nominal_widths_in_sampled_rib():
    stable = control(1, .50)
    at_quarter = control(1, .80)
    at_tenth = control(1, .90)
    for width, candidate, status in (
        (.4, at_quarter, "new_thin_patch"), (.2, at_quarter, "no_flag_in_samples"),
        (.4, at_tenth, "new_thin_patch"), (.2, at_tenth, "new_thin_patch"),
    ):
        result = compare(stable, candidate, width)
        assert result["status"] == status
        assert result["compared_sections"] == 16


def test_identical_thin_and_gently_shrunk_wide_mesh_do_not_flag():
    thin = control(1, .90)
    assert compare(thin, thin, .4)["status"] == "no_flag_in_samples"
    broad = tr.creation.box(extents=[10., 8., 20.])
    smaller = tr.creation.box(extents=[9.4, 7.4, 20.])
    assert compare(broad, smaller, .4)["status"] == "no_flag_in_samples"


def test_invalid_or_nonoverlapping_slices_not_a_clean_comparison():
    a = tr.creation.box()
    shifted = a.copy().apply_translation([0, 0, 2])
    assert compare(a, shifted, .4)["status"] == "incomplete_no_flag"
    with pytest.raises(ValueError):
        compare(a, tr.util.concatenate([a, shifted]), .4)


def test_total_removal_is_explicitly_out_of_scope():
    baseline = control(1, .50)
    # Wide body alone: all of the distal rib is absent, not a narrow patch.
    body = tr.creation.box(extents=[5.8, 8., 20.])
    body.apply_translation([4.5, 0., 10.])
    result = compare(baseline, body, .4)
    assert result["status"] in {"no_flag_in_samples", "incomplete_no_flag"}
    assert result["totally_removed_patches_not_checked"]
