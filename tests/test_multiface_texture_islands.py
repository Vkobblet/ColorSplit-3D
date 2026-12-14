from pathlib import Path
import runpy

import pytest


@pytest.mark.parametrize("tilt", [0, 45])
def test_per_insert_axes_on_adjacent_textured_faces(monkeypatch, tmp_path, tilt):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    audit = runpy.run_path(str(folder / "audit_multiface_texture_islands.py"))
    path = tmp_path / "adjacent.glb"
    audit["generate"](path, tilt)
    row = audit["probe"](path, .4, align=True)
    assert row["reason"] == "digital_only"
    assert set(row["directions"].split()) == {"+Y:1", "+Z:1"}
    assert row["common_sample_mm3"] > 1
    assert row["per_part_sample_mm3"] == 0
    assert row["per_part_mm3"] == 0
