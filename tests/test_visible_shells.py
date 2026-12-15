from pathlib import Path
import runpy
from types import SimpleNamespace

import trimesh


def load_audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_visible_shells.py"))


def test_visible_open_shell_and_hidden_positive_shell_are_not_interchangeable(monkeypatch):
    audit = load_audit(monkeypatch)["audit"]
    box = trimesh.creation.box(extents=[6, 6, 2])
    hidden = trimesh.creation.box(extents=[2, 2, 1])
    lid = trimesh.Trimesh([[-4, -4, 2], [4, -4, 2], [4, 4, 2], [-4, 4, 2]],
                         [[0, 1, 2], [0, 2, 3]], process=False)
    scene = trimesh.util.concatenate([box, hidden, lid])
    result = audit(SimpleNamespace(mesh=scene), size_mm=16., pitch=.8)
    assert result["shells"] == 3 and result["positive_shells"] == 2
    assert result["visible_shells"] == 2 and result["positive_visible_shells"] == 1
    assert all(0 < phase["positive_hits"] < phase["hits"] for phase in result["phases"])


def test_closed_positive_visible_shells_can_still_intersect(monkeypatch):
    audit = load_audit(monkeypatch)["audit"]
    a = trimesh.creation.box(extents=[4, 4, 4])
    b = a.copy().apply_translation([2, .5, .5])
    result = audit(SimpleNamespace(mesh=trimesh.util.concatenate([a, b])),
                   size_mm=12., pitch=.8)
    assert result["positive_visible_shells"] == 2
    assert result["overlap"]["positive_pairs"] == 1
    assert result["overlap"]["max_overlap_mm3"] > 0
    assert all(p["hits"] == p["positive_hits"] for p in result["phases"])
