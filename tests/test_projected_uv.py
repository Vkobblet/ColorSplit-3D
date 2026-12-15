import numpy as np
from PIL import Image
import trimesh
from trimesh.visual.texture import TextureVisuals
from trimesh.visual.material import PBRMaterial

from colorsplit.clearance_pocket import _frame
from colorsplit.texture_samples import gather
from colorsplit.io import load_model
from colorsplit.visible_color import _raster, analyze


def fixture(tmp_path, solid=False):
    im=Image.fromarray(np.array([[[255,0,0],[0,255,0]],[[0,0,255],[240,240,240]]],dtype=np.uint8))
    # XY in source glTF is horizontal in its own space. The importer rotates
    # the scene but the -Y projected cylinder still samples the same triangle.
    v=[[0,0,0],[.01,0,0],[0,.01,0]]
    f=[[0,1,2]]
    uv=[[.02,.02],[.98,.02],[.02,.98]]
    if solid:
        v.append([0,0,-.006])
        f.extend([[1,0,3],[2,1,3],[0,2,3]])
        uv.append([.02,.02])
    m=trimesh.Trimesh(vertices=v,faces=f,process=False)
    m.visual=TextureVisuals(uv=uv,material=PBRMaterial(baseColorTexture=im))
    p=tmp_path/"triangle.glb"
    p.write_bytes(trimesh.Scene(m).export(file_type="glb"))
    return p


def test_inside_one_glb_triangle_resolves_three_color_bins(tmp_path):
    p=fixture(tmp_path)
    ordinary=load_model(p,capture_uv=False)
    rich=load_model(p,capture_uv=True)
    assert not ordinary.texture_spans and len(rich.texture_spans)==1
    assert len(np.unique(ordinary.face_rgb,axis=0))==1
    ids,_,_,bary=_raster(rich.mesh,_frame("-Y"),.5,corner_weights=True)
    rgb=gather(rich,ids[ids>=0],bary[ids>=0],{})
    assert {(255,0,0),(0,0,255),(240,240,240)} <= set(map(tuple,rgb))
    report=analyze(load_model(fixture(tmp_path,solid=True),capture_uv=True),
                   size=10,pitch=.5,bins=3,sample_uv=True)
    assert len({tuple(c) for c in report["palette_rgb"]})==3
    assert not report["physical_inserts_created"]


def test_explicit_identity_uv_extension_is_supported_without_ignoring_transforms():
    from colorsplit.texture_samples import identity_texture_info
    assert identity_texture_info({"extensions":{"KHR_texture_transform":{"texCoord":0}}})
    assert not identity_texture_info({"extensions":{"KHR_texture_transform":{"offset":[.2,0]}}})
    assert not identity_texture_info({"extensions":{"KHR_texture_transform":{"texCoord":1}}})
