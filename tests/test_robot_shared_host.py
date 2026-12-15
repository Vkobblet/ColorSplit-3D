from pathlib import Path
import runpy

import pytest
import trimesh


def _module(monkeypatch):
    bench = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(bench))
    return runpy.run_path(str(bench / "robot_shared_host.py"))


def test_overlapping_cutters_subtract_shared_material_once(monkeypatch):
    mod = _module(monkeypatch)
    host = trimesh.creation.box(extents=[4, 4, 4])
    a = trimesh.creation.box().apply_translation([1.75, 0, 0])
    b = a.copy().apply_translation([0, .25, 0])
    kept, result = mod["trim"](host, [a, b])
    assert result == {"status": "connected", "removed_pct": 1.46484}
    assert kept.volume == pytest.approx(63.0625)


def test_shared_host_rejects_nonshared_edges(monkeypatch):
    mod = _module(monkeypatch)
    edges = [dict(pair=["a", "b"], overlap_mm3=2.), dict(pair=["d", "c"], overlap_mm3=1.)]
    with pytest.raises(ValueError, match="share one host"):
        mod["shared_top_two"](edges)
    edges[1]["pair"] = ["a", "c"]
    assert mod["shared_top_two"](edges) == ("a", ["b", "c"])


def test_other_installed_part_blocks_withdrawal(monkeypatch):
    mod = _module(monkeypatch)
    mover = trimesh.creation.box()
    blocker = mover.copy().apply_translation([2, 0, 0])
    scene = trimesh.util.concatenate([mover, blocker])
    screen = {row["direction"]: (row, cutter) for row, _, cutter in
              mod["directions"](scene, mover, {"other":blocker}, {}, .1)}
    assert screen["+X"][0]["status"] == "blocked" and screen["+X"][1] is None
    assert screen["-X"][0]["status"] == "clear_in_model" and screen["-X"][1] is not None
