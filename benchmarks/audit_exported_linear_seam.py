"""Audit color-boundary placement on planar exterior faces in a generated 3MF."""
import argparse
from fractions import Fraction as F
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

from audit_linear_cells import fixture_data
from audit_pr42_coalesced import payload_signatures
from audit_whole_linear_glb import run as make_glb_runs
from audit_pr42_repeat_atlas import NEW, pin

NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
def Q(tag):
    return f"{{{NS}}}{tag}"

PANEL_TOL = F(1,100000)
STRIP_WIDTHS = (F(1,1000000), F(1,1000), F(1,100), F(1,2))
NAMES = ("01-base", "02-upper")


def read_output(path):
    with zipfile.ZipFile(path) as z:
        report=json.loads(z.read("report.json"))
        with zipfile.ZipFile(BytesIO(z.read("assembly.3mf"))) as assembly:
            root=ET.fromstring(assembly.read("3D/3dmodel.model"))
    assert root.tag==Q("model") and root.get("unit")=="millimeter"
    res=root.find(Q("resources"))
    build=root.find(Q("build"))
    pools={t.attrib["id"]:t.findall(Q("base")) for t in res.findall(Q("basematerials"))}
    objects={t.attrib["id"]:t for t in res.findall(Q("object"))}
    assert len(pools)==1 and len(objects)==2 and len(build)==2
    parts={}
    consumed=set()
    for item in build:
        assert item.tag==Q("item") and "transform" not in item.attrib
        key=item.attrib["objectid"]
        assert key not in consumed
        consumed.add(key)
        o=objects[key]
        name,pid,idx=(o.attrib[k] for k in ("name","pid","pindex"))
        base=pools[pid][int(idx)]
        assert base.get("name")==name and len(base.attrib["displaycolor"])==7
        rgb=tuple(bytes.fromhex(base.attrib["displaycolor"][1:]))
        m=o.find(Q("mesh"))
        vertices=[tuple(F(v.attrib[k]) for k in "xyz") for v in m.find(Q("vertices"))]
        faces=[]
        for t in m.find(Q("triangles")):
            assert t.get("pid",pid)==pid and all(t.get(k,t.get("p1",idx))==idx for k in ("p1","p2","p3"))
            faces.append(tuple(int(t.attrib[k]) for k in ("v1","v2","v3")))
        parts[name]=(rgb,vertices,faces)
    assert set(parts)==set(NAMES)
    return report,parts


def edges(poly):
    return zip(poly[-1:]+poly[:-1],poly)


def cross(o,a,b):
    return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])


def area2(poly):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in edges(poly))


def area(poly):
    return abs(area2(poly))/2


def halfspace(poly, boundary):
    ans=[]
    for a,b in edges(poly):
        u,v=boundary(a),boundary(b)
        if (u>=0)!=(v>=0):
            s=u/(u-v)
            ans.append(tuple(x+s*(y-x) for x,y in zip(a,b)))
        if v>=0:
            ans.append(b)
    return ans


def intersection(a,b):
    if not b:
        return []
    orientation=1 if area2(b)>0 else -1
    for p,q in edges(b):
        a=halfspace(a,lambda v: orientation*cross(p,q,v))
        if not a:
            break
    return a


def patch_rows(rows, normal, at, seam, halfwidth=None):
    """Retain exterior coplanar triangles only, projected to (Y,t)."""
    t=2 if normal==0 else 0
    ans=[]
    for tri in rows:
        if not all(abs(v[normal]-at)<=PANEL_TOL for v in tri):
            continue
        poly=[(v[1],v[t]) for v in tri]
        if halfwidth is not None:
            poly=halfspace(poly,lambda p:p[0]-seam+halfwidth)
            poly=halfspace(poly,lambda p:seam+halfwidth-p[0])
        if area(poly):
            ans.append(poly)
    return ans


def intersections(a,b):
    result=[]
    for x in a:
        for y in b:
            p=intersection(x,y)
            if area(p):
                result.append(p)
    return result


def total(polys):
    return sum(map(area,polys),F(0))


def assert_partition(a):
    assert all(not area(intersection(x,y)) for x,y in combinations(a,2))


def projected_metrics(src,out):
    for side in (*src,*out):
        assert_partition(side)
    assert not intersections(*src), "source colors overlap in projection"
    wanted=[*src[0],*src[1]]
    both_planes=intersections(*out)
    both_inside=total(intersections(both_planes,wanted))
    coverage=sum(total(intersections(rows,wanted)) for rows in out)-both_inside
    expected=total(wanted)
    assert 0<=coverage<=expected
    wrong=sum(total(intersections(out[i],src[1-i])) for i in (0,1))
    over=total(out[0])+total(out[1])-total(both_planes)-coverage
    return dict(reference_mm2=float(expected),off_color_label_mm2=float(wrong),
                uncovered_mm2=float(expected-coverage),
                ambiguous_overlap_mm2=float(both_inside),outside_reference_mm2=float(over))


def analyze(glb,zip_path):
    report,parts=read_output(zip_path)
    assert report["status"]=="accepted" and report["insert_axis"]=="Y"
    declared=F(report["cut_coordinate_mm"])
    colors=np.array([parts[n][0] for n in NAMES])
    uv,_,xyz,_,_,_=fixture_data(glb,1,float(declared),colors)
    # This original two-color fixture uses disjoint U coordinates by design;
    # palette labels here are independent of cut location.
    from audit_pr42_filter_scope import PALETTE
    hi=(uv[... ,0] < .5).all(axis=1)
    assert np.all(hi | (uv[...,0]>.5).all(axis=1)) and (colors == PALETTE[::-1]).all()
    xyz=[[tuple(F(x) for x in v) for v in tri] for tri in xyz.tolist()]
    src=[[t for t,is_high in zip(xyz,hi) if is_high==bool(i)] for i in (0,1)]
    source_edges=(max(v[1] for tri in src[0] for v in tri), min(v[1] for tri in src[1] for v in tri))
    assert source_edges[0]==source_edges[1]
    seam=source_edges[0]
    walls=[(k,edge(v[k] for tri in xyz for v in tri)) for k in (0,2) for edge in (min,max)]
    cases={}
    move=F(1,5)
    for label,offset in (("exported",(0,0)),("shift",(move,move)),
                         ("gap",(-move,move)),("overlap",(move,-move))):
        out=[]
        for i,name in enumerate(NAMES):
            _,v,f=parts[name]
            close=F(1,1000000)
            moved=[(x,y+offset[i],z) if abs(y-declared)<close else (x,y,z) for x,y,z in v]
            out.append([[moved[j] for j in face] for face in f])
        bands={}
        found=[]
        for width in STRIP_WIDTHS:
            each=[]
            for normal,at in walls:
                reference=[patch_rows(t,normal,at,seam,width) for t in src]
                if not all(map(total,reference)):
                    continue
                actual=[patch_rows(t,normal,at,seam,width) for t in out]
                each.append(dict(axis="XYZ"[normal],wall_mm=float(at),**projected_metrics(reference,actual)))
                if label=="exported" and width==STRIP_WIDTHS[-1]:
                    printed_edges=(max(p[0] for q in actual[0] for p in q),
                                   min(p[0] for q in actual[1] for p in q))
                    found.append(dict(axis="XYZ"[normal],wall_mm=float(at),
                                      exported_edges_mm=[float(a) for a in printed_edges],
                                      offsets_from_source_mm=[float(a-seam) for a in printed_edges]))
            assert each
            bands[str(float(width))]=each
        cases[label]=bands
        if found:
            cases["reported_exterior_edges"]=found
    return dict(source_seam_mm=float(seam),report_cut_mm=float(declared),
                report_offset_from_source_mm=float(declared-seam),cases=cases)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree",type=Path,required=True)
    parser.add_argument("--from-fixtures",type=Path)
    parser.add_argument("--work",type=Path,required=True)
    arg=parser.parse_args()
    pin(arg.source_tree,NEW)
    arg.work.mkdir()
    root=arg.from_fixtures
    if root is None:
        root=arg.work
        make_glb_runs(root,arg.source_tree)
    clean=root/"clean-9729.zip"
    marked=root/"marked-9729.zip"
    assert payload_signatures(clean)==payload_signatures(marked)
    out=analyze(clean.with_suffix(".glb"),clean)
    # Marked fixture intentionally changes color *within* the same part.
    # This audit must not conflate an identical geometry with equal textures.
    assert out==analyze(marked.with_suffix(".glb"),marked)
    c=out["cases"]
    for wall in c["exported"]["0.5"]:
        assert max(wall[k] for k in ("off_color_label_mm2","uncovered_mm2","ambiguous_overlap_mm2"))<.001
    for label,key,fraction in (("shift","off_color_label_mm2",.2),
                               ("gap","uncovered_mm2",.4),
                               ("overlap","ambiguous_overlap_mm2",.4)):
        assert all(abs(w[key]/w["reference_mm2"]-fraction)<1e-6 for w in c[label]["0.5"])
    for wall in c["reported_exterior_edges"]:
        assert all(1e-7<x<1e-6 for x in wall["offsets_from_source_mm"])
    with (arg.work/"result.json").open("x") as f:
        json.dump(out,f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps({tag:val["0.5"] if isinstance(val,dict) else val for tag,val in c.items()},sort_keys=True))


if __name__=="__main__":
    main()
