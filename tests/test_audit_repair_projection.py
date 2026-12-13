from pathlib import Path
import sys

import pytest
import trimesh as tr

BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"
sys.path.insert(0, str(BENCHMARKS))
try:
    from audit_repair_projection import projected_delta
finally:
    sys.path.remove(str(BENCHMARKS))


def test_buried_shell_does_not_change_opaque_projection():
    outside = tr.creation.box(extents=[4, 4, 4])
    inside = tr.creation.box(extents=[2, 2, 2])
    report = projected_delta(tr.util.concatenate([outside, inside]), outside, pitch=.25)
    assert report["source_depth_match"] == report["silhouette_iou"] == 1
    assert report["missing"] == report["extra"] == report["common_depth_p95_mm"] == 0


def test_registration_counts_lost_and_added_silhouettes():
    source = tr.creation.box(extents=[4, 4, 4])
    shifted = source.copy().apply_translation([1, 0, 0])
    result = projected_delta(source, shifted, pitch=.25)
    assert result["missing"] == result["extra"] == 256
    assert result["common_depth_p95_mm"] == pytest.approx(1)
    assert result["source_depth_match"] == pytest.approx(.5)
    assert result["silhouette_iou"] == pytest.approx(5/7)
