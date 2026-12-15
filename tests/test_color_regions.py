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


@pytest.mark.parametrize("marked", [False, True])
def test_off_center_glb_texels_checked_before_export(tmp_path, marked):
    import numpy as np
    import trimesh
    from PIL import Image
    from trimesh.visual.material import PBRMaterial
    from trimesh.visual.texture import TextureVisuals

    controls = runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks/controls.py"))
    controls["generate"](tmp_path)
    mesh = load_model(tmp_path/"control__stacked-two.glb").mesh
    points = mesh.triangles.reshape(-1, 3)
    body = trimesh.Trimesh(points, np.arange(len(points)).reshape(-1,3), process=False)
    uv = np.tile([[.03,.1],[.47,.1],[.25,.95]], (len(mesh.faces),1))
    upper = mesh.triangles_center[:,1] < -17
    uv[np.repeat(upper,3),0] += .5
    image = np.empty((32,32,3),dtype=np.uint8)
    image[:,:16], image[:,16:] = [62,102,220], [248,61,72]
    if marked:
        image[23:29,2:7] = [249,235,50]
    body.visual = TextureVisuals(uv=uv, material=PBRMaterial(baseColorTexture=Image.fromarray(image)))
    path = tmp_path/"atlas.glb"
    path.write_bytes(trimesh.Scene(body).export(file_type="glb"))
    result = split(load_model(path))
    if marked:
        assert result.report["reason"] == "source_texture_color_lost"
        assert result.report["texture_probe"]["source_rgb"] == [249,235,50]
    else:
        assert result.report["status"] == "accepted"
        assert result.report["texture_probe"]["probes"] == 7 * len(mesh.faces)
        assert split(load_model(path, capture_uv=False)).report["reason"] == "texture_sampling_unavailable"
