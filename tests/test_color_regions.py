"""An axial shell with a third stripe between the two dominant colors."""
from pathlib import Path
import runpy

import pytest

from colorsplit.engine import Config, split
from colorsplit.io import load_model


def stripe_model(directory, width):
    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    boxes = [((0,0,0),(35,30,17),0), ((0,0,17),(35,30,17+width),2),
             ((0,0,17+width),(35,30,40),1)]
    path = directory / "third-stripe.glb"
    controls["make_control"](path, boxes, controls["PALETTE"])
    return load_model(path)


@pytest.mark.parametrize("width", [.12, 1.0])
def test_third_stripe_cannot_disappear(tmp_path, width):
    result = split(stripe_model(tmp_path, width), Config())
    assert result.report["reason"] == "source_region_color_lost"
    assert not result.parts
    lost = result.report["lost_color_region"]
    assert lost["source_faces"] == 8
    assert lost["area_mm2"] > 0
    assert lost["rgb"] != result.report["palette"][0]
    assert lost["below_nozzle_axial_span"] == (width == .12)
