import importlib.util
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import pytest
import trimesh as tr

from colorsplit.cli import main
from colorsplit.engine import _intersect
from colorsplit.io import load_model
from colorsplit.planar_inlay import InlayConfig, planar_inlays, _polygon_union

spec=importlib.util.spec_from_file_location("run_polygon_inlays",Path(__file__).parents[1]/"benchmarks"/"run_polygon_inlays.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def make_model(path, **kw):
    p=path/"polygon.ply"
    p.write_bytes(mod.fixture_bytes(**kw))
    return p


def test_l_and_triangle_verify_continuous_vertical_paths(tmp_path):
    p=make_model(tmp_path)
    with pytest.raises(ValueError,match="axis-aligned"):
        planar_inlays(load_model(p))
    parts,r=planar_inlays(load_model(p),InlayConfig(allow_polygon=True))
    assert r["strategy"]=="polygonal-top-inlays-experimental"
    assert not r["physical_printed"] and not r["actual_slicing_performed"]
    assert sorted(e["footprint_area_mm2"] for e in r["insert_evidence"]) == [64.,72.]
    assert sorted(len(e["footprint_xy_mm"]) for e in r["insert_evidence"]) == [3,6]
    for e in r["insert_evidence"]:
        assert e["checked_poses"]==21 and e["certified_planar_side_gap_mm"]>=.25-1e-8
        assert e["max_overlap_mm3"]<1e-4 and e["path_envelope_residual_mm3"]<1e-4
    for i,part in enumerate(parts):
        assert part.mesh.is_volume and np.isclose(part.mesh.bounds[1,2],5)
        for other in parts[i+1:]:
            assert _intersect(part.mesh,other.mesh)<1e-4


def test_polygon_unsupported_edge_hole_thin_neck(tmp_path):
    option=InlayConfig(allow_polygon=True)
    with pytest.raises(ValueError,match="solid wall"):
        planar_inlays(load_model(make_model(tmp_path,edge_patch=True)),option)
    with pytest.raises(ValueError,match="depth"):
        planar_inlays(load_model(make_model(tmp_path,thickness=2.2)),option)
    ring=[]
    for i in range(3):
        for j in range(3):
            if (i,j)!=(1,1):
                a=(i,j);b=(i+1,j);c=(i+1,j+1);d=(i,j+1)
                ring.extend([(a,b,c),(a,c,d)])
    with pytest.raises(ValueError,match="holes"):
        _polygon_union(np.array(ring,float),1.6)
    neck=np.array([[[0,0],[4,0],[4,4]],[[0,0],[4,4],[0,4]],[[4,0],[9,0],[9,.6]],[[4,0],[9,.6],[4,.6]]],float)
    with pytest.raises(ValueError,match="narrow"):
        _polygon_union(neck,1.6)
    with pytest.raises(ValueError,match="acute"):
        _polygon_union(np.array([[(0,0),(12,0),(0,3)]],float),1.6)


def test_cli_optin_export_never_overwrites(tmp_path):
    p=make_model(tmp_path)
    out=tmp_path/"polygon.zip"
    args=["split",str(p),"--allow-polygon","--inlay-depth","2","-o",str(out)]
    assert main(args)==0
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        r=json.loads(z.read("report.json"))
        assert r["status"]=="accepted_geometry" and not r["physical_printed"]
        for n in ("base","inlay-01","inlay-02"):
            m=tr.load_mesh(io.BytesIO(z.read(f"print/{n}.stl")),file_type="stl")
            assert m.is_volume and abs(m.bounds[0,2])<1e-8
    original=out.read_bytes()
    assert main(args)==1
    assert out.read_bytes()==original
    no_out=tmp_path/"never.zip"
    assert main(["split",str(p),"--allow-polygon","--repair","-o",str(no_out)])==1
    assert not no_out.exists()


def test_ring_keeps_opening_and_solid_post(tmp_path):
    p=make_model(tmp_path,ring=True)
    with pytest.raises(ValueError,match="holes"):
        planar_inlays(load_model(p),InlayConfig(allow_polygon=True))
    parts,r=planar_inlays(load_model(p),InlayConfig(allow_polygon=True,allow_holes=True))
    ring=next(x for x in r["insert_evidence"] if "holes_xy_mm" in x)
    assert ring["footprint_area_mm2"]==160
    assert ring["post_area_mm2"]==26.25
    assert ring["verified_post_volume_mm3"]==pytest.approx(73.5,abs=1e-5)
    assert ring["checked_poses"]==21 and ring["max_overlap_mm3"]<1e-4
    assert ring["path_envelope_residual_mm3"]<1e-4
    assert all(p.mesh.is_volume for p in parts)
    out=tmp_path/"ring.zip"
    assert main(["split",str(p),"--allow-hole-inlays","-o",str(out)])==0
    assert zipfile.is_zipfile(out)


def test_too_narrow_post_is_refused(tmp_path):
    p=make_model(tmp_path,ring=True,narrow_post=True)
    with pytest.raises(ValueError,match="post is too narrow"):
        planar_inlays(load_model(p),InlayConfig(allow_polygon=True,allow_holes=True))
