from pathlib import Path
import runpy

import pytest


@pytest.mark.parametrize("edge, reason", [(None, "nominal_only"), (0, "single_cut_refused"),
                                          (2, "static_overlap")])
def test_blind_directions_do_not_authorize_an_unsafe_corner(monkeypatch, tmp_path, edge, reason):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    a = runpy.run_path(str(folder / "audit_blind_edge_inlay_pair.py"))
    path = tmp_path / "blind-edge.glb"
    a["generate"](path, 0, shear_deg=25, edge_texels=edge)
    row = a["probe"](path, .4)
    assert row["reason"] == reason
    assert row["proposals"] == 2
    if reason == "nominal_only":
        assert row["motions"] == 4 and row["bound_mm3"] == 0
    elif reason == "static_overlap":
        assert row["cuts"] == 2 and row["insert_overlap_mm3"] > .05
