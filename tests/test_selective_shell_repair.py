from pathlib import Path
import runpy

import numpy as np
import trimesh


def load_audit(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    return runpy.run_path(str(folder / "audit_selective_shell_repair.py"))


def test_selective_repair_retains_closed_body_and_never_omits_refused_shell(monkeypatch):
    audit = load_audit(monkeypatch)
    engine = audit["engine"]
    body = trimesh.creation.box(extents=[6., 4., 2.])
    sheet = trimesh.Trimesh([[10, 0, 0], [12, 0, 0], [10, 2, 0]],
                           [[0, 1, 2]], process=False)
    mesh = trimesh.util.concatenate([body, sheet])
    parts, methods = audit["generate_parts"](mesh, engine.Config(repair=True))
    assert len(parts) == 2
    assert {m["method"] for m in methods} == {"preserved_closed", "too_few_faces_refused"}
    kept, = [part for part in parts if part is not None]
    assert np.array_equal(np.sort(kept.vertices, axis=0), np.sort(body.vertices, axis=0))
    assert kept.volume == body.volume


def test_selective_repair_refuses_to_fill_an_inward_cavity(monkeypatch):
    audit = load_audit(monkeypatch)
    base = trimesh.creation.box(extents=[6, 6, 6])
    cavity = trimesh.creation.box(extents=[2, 2, 2])
    cavity.invert()
    parts, methods = audit["generate_parts"](trimesh.util.concatenate([base, cavity]),
                                               audit["engine"].Config(repair=True))
    assert sum(part is None for part in parts) == 1
    assert {m["method"] for m in methods} == {"preserved_closed", "closed_nonpositive_refused"}
