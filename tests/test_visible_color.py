import json
import subprocess
import sys

import numpy as np
import pytest
import trimesh

from colorsplit.clearance_pocket import _frame
from colorsplit.io import Model
from colorsplit.visible_color import _patches, _raster, analyze


def fixture():
    shapes=[
        (trimesh.creation.box(extents=[16,12,4]),[20,40,170]),
        (trimesh.creation.box(extents=[4,4,.2]).apply_translation([-2,0,2.1]),[240,20,20]),
        (trimesh.creation.box(extents=[5,.36,.15]).apply_translation([4,1,2.075]),[20,230,20]),
        (trimesh.creation.box(extents=[2,2,1]).apply_translation([1,0,0]),[245,245,0]),
    ]
    mesh=trimesh.util.concatenate([m for m,_ in shapes])
    rgb=np.vstack([np.tile(c,(len(m.faces),1)) for m,c in shapes]).astype(np.uint8)
    return Model(mesh,rgb)


def test_zbuffer_hides_buried_geometry_and_handles_reverse_direction():
    m=fixture()
    top,_,_=_raster(m.mesh,_frame("+Z"),.4)
    bottom,_,_=_raster(m.mesh,_frame("-Z"),.4)
    assert np.count_nonzero(top>=12)>=100
    assert np.all(top<36) and np.all(bottom<12)
    assert np.count_nonzero(bottom>=0)==np.count_nonzero(top>=0)==1200


def test_one_pixel_face_retains_depth_tie_order_and_texture_weights():
    vertices = [
        (-2, -2, 1), (2, -2, 1), (0, 2, 1),
        (-.4, -.4, 2), (.4, -.4, 2), (0, .4, 2),
        (-2, -2, 2 + 5e-10), (2, -2, 2 + 5e-10), (0, 2, 2 + 5e-10),
    ]
    mesh = trimesh.Trimesh(vertices=vertices, faces=np.arange(9).reshape(3, 3), process=False)
    ids, depth, _, weights = _raster(mesh, np.eye(3), 1.,
                                   grid=(np.array([-2., -2.]), (5, 5)), corner_weights=True)
    assert ids[2, 2] == 1
    assert depth[2, 2] == 2
    assert weights[2, 2] == pytest.approx((.25, .25, .5))
    assert ids[1, 2] == 2


def test_reports_upper_accent_and_rejects_thin_nozzle_limited_strip():
    m=fixture()
    report=analyze(m,size=16,pitch=.4,bins=3,nozzle=.4)
    by_dir={r["direction"]:r for r in report["views"]}
    top=by_dir["+Z"]
    assert top["candidate_count"]==1
    assert top["top_candidates"][0]["projected_area_mm2"]==pytest.approx(16)
    assert top["rejected_by_first_reason"]["no_inset_core"]>=1
    assert by_dir["-Z"]["candidate_count"]==0
    assert [245,245,0] not in report["palette_rgb"]
    assert not report["physical_inserts_created"]


def test_relief_block_and_silhouette_are_not_flat_inlay_candidates():
    labels=np.zeros((20,20),dtype=int)
    labels[3:9,3:9]=1
    labels[11:19,0:4]=2
    depth=np.indices(labels.shape)[0].astype(float)
    _,c,reasons=_patches(labels,depth,np.zeros(2),.4,.4,0)
    assert not c
    assert reasons["deep_surface_relief"]==reasons["touches_silhouette"]==1


def test_cli_refuses_uncolored_source_without_emitting_artifacts(tmp_path):
    p=tmp_path/"no-color.stl"
    fixture().mesh.export(p)
    r=subprocess.run([sys.executable,"-m","colorsplit","color-patches",str(p)],
                     capture_output=True,text=True)
    assert r.returncode==1
    assert "complete source color map" in json.loads(r.stderr)["reason"]
    assert list(tmp_path.iterdir())==[p]
