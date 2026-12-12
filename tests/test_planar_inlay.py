import importlib.util
import io
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import pytest
import trimesh as tr

from colorsplit.engine import _intersect
from colorsplit.io import load_model
from colorsplit.planar_inlay import InlayConfig, planar_inlays

spec=importlib.util.spec_from_file_location("run_planar_inlay",Path(__file__).parents[1]/"benchmarks"/"run_planar_inlay.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)


def model(path, **kw):
    p=path/"fixture.ply"
    p.write_bytes(mod.fixture_bytes(**kw))
    return load_model(p)


@pytest.mark.parametrize("gap",[.1,.25,.4])
def test_two_colors_same_layer_with_open_top_paths(tmp_path,gap):
    parts,r=planar_inlays(model(tmp_path),InlayConfig(gap_mm=gap))
    assert len(parts)==3 and len(set(p.color for p in parts))==3
    assert all(p.mesh.is_watertight and p.mesh.is_volume for p in parts)
    assert all(x["checked_poses"]==21 and x["max_overlap_mm3"]<1e-4 for x in r["insert_evidence"])
    for i,p in enumerate(parts):
        for other in parts[i+1:]:
            assert _intersect(p.mesh,other.mesh)<1e-4
    for p in parts[1:]:
        assert np.isclose(p.mesh.bounds[1,2],r["top_mm"])
    data=mod._zip_bytes(parts,r)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None
        for p in parts:
            m=tr.load(io.BytesIO(z.read("print/"+p.name+".stl")),file_type="stl")
            assert m.is_volume and abs(m.bounds[0,2])<1e-8
        with zipfile.ZipFile(io.BytesIO(z.read("assembly.3mf"))) as assembly:
            root=ET.fromstring(assembly.read("3D/3dmodel.model"))
            assert len(root.findall(".//{*}item"))==3


def test_reject_edge_unsupported_and_shallow(tmp_path):
    with pytest.raises(ValueError,match="wall"):
        planar_inlays(model(tmp_path,edge_patch=True))
    with pytest.raises(ValueError,match="depth"):
        planar_inlays(model(tmp_path,thickness=2.2))


def test_no_silent_recoloring_side_or_uncolored_mesh(tmp_path):
    m=model(tmp_path)
    idx=np.argmin(m.mesh.triangles_center[:,2])
    m.face_rgb[idx]=[53,135,238]
    with pytest.raises(ValueError,match="non-top"):
        planar_inlays(m)
    m.face_rgb=None
    with pytest.raises(ValueError,match="no complete"):
        planar_inlays(m)


def test_rectangular_patch_can_have_more_than_two_faces(tmp_path):
    parts,r=planar_inlays(model(tmp_path,subdivisions=2))
    assert len(parts)==3
    assert [x["source_triangles"] for x in r["insert_evidence"]]==[32,32]
    assert all(x["path_envelope_residual_mm3"]<1e-4 for x in r["insert_evidence"])
    assert sorted(p.mesh.volume for p in parts[1:])==[160.0,200.0]


def test_coverage_refuses_duplicate_that_masks_missing_area():
    from colorsplit.planar_inlay import _rectangle_union
    t=np.array([[[0.,0.],[8.,0.],[0.,8.]],[[0.,0.],[8.,0.],[0.,8.]]])
    with pytest.raises(ValueError,match="overlap"):
        _rectangle_union(t)


def test_coverage_refuses_internal_hole_and_sheared_shape():
    from colorsplit.planar_inlay import _rectangle_union
    pieces=[]
    for x in range(3):
        for y in range(3):
            if (x,y)!=(1,1):
                pieces.extend([[(x,y),(x+1,y),(x+1,y+1)],[(x,y),(x+1,y+1),(x,y+1)]])
    with pytest.raises(ValueError,match="holes"):
        _rectangle_union(np.array(pieces,dtype=float))
    with pytest.raises(ValueError,match="axis-aligned"):
        _rectangle_union(np.array([[(0,0),(2,0),(3,1)],[(0,0),(3,1),(1,1)]],dtype=float))


def test_coverage_accepts_irregular_valid_fan():
    from colorsplit.planar_inlay import _rectangle_union
    contour=np.array([[0,0],[1,0],[9,0],[9,6],[4,6],[0,6]],dtype=float)
    tris=np.array([[p,q,[1.3,1.8]] for p,q in zip(contour,np.roll(contour,-1,axis=0))])
    lo,hi=_rectangle_union(tris)
    assert np.array_equal(lo,[0.,0.]) and np.array_equal(hi,[9.,6.])
