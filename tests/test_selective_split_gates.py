from pathlib import Path
import runpy

import trimesh


def load_audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_selective_split_gates.py"))


def test_disjoint_selective_union_never_reaches_single_volume_split(monkeypatch):
    audit = load_audit(monkeypatch)
    first = trimesh.creation.box(extents=[6, 6, 6])
    second = first.copy().apply_translation([10, 0, 0])
    mesh = trimesh.util.concatenate([first, second])
    candidate, reason = audit["connected_candidate"](mesh, audit["engine"].Config(repair=True))
    assert candidate is None
    assert reason == "qa_union_not_connected"


def test_fixed_palette_ceiling_is_not_nearest_label_agreement(monkeypatch):
    audit = load_audit(monkeypatch)
    colors = [[0, 0, 0], [255, 0, 0]]
    samples = [[24, 0, 0], [25, 0, 0], [254, 2, 0], [0, 180, 0]]
    assert audit["rgb_within24"](samples, colors).tolist() == [True, False, True, False]
