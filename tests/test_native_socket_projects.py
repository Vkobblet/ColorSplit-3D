import csv
from pathlib import Path
import runpy

import numpy as np
import pytest


def test_native_project_measurements_distinguish_part_geometry_and_poses(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    module = runpy.run_path(str(folder / "audit_native_socket_projects.py"))
    with (folder / "native_socket_project_results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len({(r["case"], r["slicer"], r["arrange"]) for r in rows}) == 8
    for row in rows:
        assert row["closed_meshes"] == "2"
        assert float(row["max_centered_vertex_delta_mm"]) < 2e-5
        assert float(row["relative_dz_mm"]) == pytest.approx(-3.35)
        assert row["exact_source_rgb_matches"] == "0"
        assert row["beta_native_refusal"] == "Cross-file 3MF components are unsupported"
        assert float(row["saved_overlap_mm3"]) == (0. if row["arrange"] == "True" else 48.)
    matrix = module["transform"]("1 0 0 0 1 0 0 0 1 3 4 5")
    assert np.allclose(matrix @ [0., 0., 0., 1.], [3., 4., 5., 1.])
    with pytest.raises(ValueError, match="translation-only"):
        module["transform"]("0 1 0 -1 0 0 0 0 1 3 4 5")
