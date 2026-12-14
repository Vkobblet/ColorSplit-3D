import csv
from pathlib import Path
import runpy

import numpy as np


def test_core_grouping_changes_graph_not_original_mesh(monkeypatch, tmp_path):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    module = runpy.run_path(str(folder / "audit_grouped_socket_projects.py"))
    fixtures = runpy.run_path(str(folder / "audit_authored_color_parts.py"))
    source, grouped = tmp_path / "source.3mf", tmp_path / "grouped.3mf"
    fixtures["author"](source, fixtures["fixture"]("open_025"))
    module["grouped_core"](source, grouped)
    original, nested = (module["load_model"](p) for p in (source, grouped))
    assert np.array_equal(original.mesh.vertices, nested.mesh.vertices)
    assert np.array_equal(original.mesh.faces, nested.mesh.faces)
    assert np.array_equal(original.face_rgb, nested.face_rgb)


def test_native_grouped_preserves_relative_pose_but_not_original_rgb():
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    with (folder / "grouped_socket_project_results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len({(r["case"], r["slicer"], r["arrange"]) for r in rows}) == 8
    for row in rows:
        assert row["closed_meshes"] == "2"
        assert all(abs(float(row[f"relative_d{axis}_mm"])) < 2e-5 for axis in "xyz")
        assert float(row["saved_overlap_mm3"]) == 0.
        assert row["saved_axial_overlap_mm3"] == row["source_axial_overlap_mm3"]
        assert float(row["saved_axial_overlap_mm3"]) == (0. if row["case"] == "open_025" else 48.)
        assert row["saved_host_slot"] == row["saved_insert_slot"] == "1"
        assert row["exact_source_rgb_matches"] == "0"
        assert row["beta_core_split_reason"] == "single_volume_required"
        assert row["beta_native_refusal"] == "Cross-file 3MF components are unsupported"
