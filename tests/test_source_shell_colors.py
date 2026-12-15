from pathlib import Path
import runpy

import numpy as np
import trimesh

from colorsplit.io import Model


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def _audit(monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH))
    return runpy.run_path(str(BENCH / "audit_source_shell_colors.py"))


def test_incompatible_pairs_require_strict_separation(monkeypatch):
    witness = _audit(monkeypatch)["incompatible_pairs"]
    assert witness(np.array([[0, 0, 0], [48, 0, 0]])) == 0
    assert witness(np.array([[0, 0, 0], [49, 0, 0]])) == 1
    assert witness(np.array([[0, 0, 0], [60, 60, 60], [65, 65, 65]])) == 1
    assert witness(np.array([[0, 0, 0], [1, 0, 0], [254, 0, 0], [255, 0, 0]])) == 2


def test_same_colors_distinguish_separate_shells_from_painted_single_solid(monkeypatch):
    audit = _audit(monkeypatch)["audit"]
    box = trimesh.creation.box(extents=(8., 8., 8.))
    separate = trimesh.util.concatenate([box, box.copy().apply_translation([11., 0., 0.])])
    color_a, color_b = [235, 87, 52], [32, 132, 218]
    multi = Model(separate, np.vstack([np.tile(c, (12, 1)) for c in (color_a, color_b)]))
    for row in audit(multi, size_mm=20., pitch=1.):
        assert row["positive_shells"] == 2 and row["positive_pairs"] == 0
        assert row["positive_hits"] == row["sampled_hits"]
        assert row["uv_forced_mismatches"] == 0
    mixed = np.where(box.face_normals[:, :1] > .9, color_a, color_b)
    for row in audit(Model(box, mixed.astype(np.uint8)), size_mm=20., pitch=1.):
        assert row["positive_shells"] == 1 and row["positive_hits"] == row["sampled_hits"]
        assert row["uv_forced_mismatches"] == row["uv_positive_forced_mismatches"] > 0
        assert row["one_color_per_shell_ceiling_pct"] < 90
