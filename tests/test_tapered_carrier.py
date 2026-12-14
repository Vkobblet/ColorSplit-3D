from pathlib import Path
import runpy

import pytest


@pytest.mark.parametrize("width", (2., 5.))
def test_four_part_carrier_only_accepts_the_clear_order(width, tmp_path, monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    module = runpy.run_path(str(folder / "audit_tapered_carrier.py"))
    path = tmp_path / "source.3mf"
    module["fixture"](path, width)
    row = module["verify_and_stage"](module["load_model"](path), width, tmp_path / "parts")
    assert row["meshes"] == 4 and row["reference_rgb_count"] == 3
    assert row["original_surface_probes"] == 3072 and row["color_sample_max_distance_mm"] < 1e-4
    assert row["static_overlap_mm3"] < 1e-4
    assert all(row[field] < 1e-4 for field in
               ("ring_sweep_bound_mm3", "cap_sweep_bound_mm3", "carrier_sweep_bound_mm3"))
    assert row["ring_first_collision_mm3"] > 80 and row["tight_ring_overlap_mm3"] > 1
