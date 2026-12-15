from pathlib import Path
import runpy

import numpy as np


def test_independent_repeat_oracle_handles_color_and_boundary():
    path = Path(__file__).resolve().parents[1] / "benchmarks" / "check_uv_transform_reference.py"
    oracle = runpy.run_path(str(path))
    image = np.array([[[255,0,0],[0,255,0]],[[0,0,255],[255,255,0]]],np.uint8)
    uv = np.tile([[.125,.125],[.625,.125],[.250,.125]], (3,1,1))
    w = np.eye(3)
    rgb, boundary = oracle["reference_pixels"](uv, w, {"offset":[-.25,0]}, image, [1,1,1])
    assert rgb.tolist() == [[0,255,0],[255,0,0],[255,0,0]]
    assert boundary.tolist() == [False,False,True]
    assert oracle["difference"](rgb, rgb, boundary)["exact_interior"] == 2


def test_exact_factor_and_quantized_factor_can_disagree():
    path = Path(__file__).resolve().parents[1] / "benchmarks" / "check_uv_transform_reference.py"
    oracle = runpy.run_path(str(path))
    uv = np.full((1,3,2), .125)
    w = np.full((1,3), 1/3)
    white = np.full((2,2,3), 255, np.uint8)
    raw = np.array([.14,.07,.01])
    true, boundary = oracle["reference_pixels"](uv, w, {}, white, raw)
    rounded, _ = oracle["reference_pixels"](uv, w, {}, white, np.rint(raw*255)/255)
    assert not boundary[0]
    assert true[0,2] < rounded[0,2]
    assert oracle["difference"](true, rounded, boundary)["max_interior_byte_delta"] == 3
