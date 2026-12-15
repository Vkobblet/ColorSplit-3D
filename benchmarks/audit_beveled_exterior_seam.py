"""Hold out eight-facet and sheared closed prisms for assembly-color QA."""
import argparse
from fractions import Fraction as F
import json
from math import hypot
from pathlib import Path

import numpy as np
import trimesh

from audit_exported_linear_seam import (
    NAMES, PANEL_TOL, area, edges, halfspace, projected_metrics, read_output,
)
from audit_linear_cells import check, cut_from_cli, fixture_data
from audit_pr42_coalesced import payload_signatures
from audit_pr42_filter_scope import PALETTE, read_glb
from audit_pr42_repeat_atlas import NEW, pin
from audit_whole_linear_glb import make_fixtures

RING = [(-14,-8),(-9,-13),(10,-13),(15,-7),(15,6),(8,13),(-8,13),(-14,6)]
SHAPES = {
    "beveled_straight": ((F(0),F(0)), 0.),
    "beveled_sheared": ((F(1,8),F(-1,16)), 0.),
    "beveled_offset_seam": ((F(1,8),F(-1,16)), .003),
}
BAND = F(1,1000)
WIDTHS = (F(1,1000000), F(1,1000), F(1,2))
MODES = {"actual":(0,0),"shift":(BAND,BAND),"gap":(-BAND,BAND),"overlap":(BAND,-BAND)}


def prism(shear,middle):
    # Three rings around the cut axis with no duplicate internal faces.
    sx,sz=map(float,shear)
    v=[(x/1000+sx*z,y/1000+sz*z,z) for z in (-.023,middle,.023) for x,y in RING]
    n=len(RING)
    faces=[]
    for base in (0,n):
        for i in range(n):
            j=(i+1)%n
            faces.extend(((base+i,base+j,base+j+n),(base+i,base+j+n,base+i+n)))
    for i in range(1,n-1):
        faces.extend(((0,i+1,i),(2*n,2*n+i,2*n+i+1)))
    mesh=trimesh.Trimesh(v,faces,process=False)
    assert mesh.is_volume and mesh.euler_number==2 and len(mesh.split())==1
    return mesh


def plane_coeffs(a,b,shear):
    nx,nz=b[1]-a[1],a[0]-b[0]
    k=nx*shear[0]+nz*shear[1]
    normal=hypot(hypot(nx,nz),float(k))
    # (Y,T=-nz*X+nx*Z) -> surface area. Includes the normal component
    # of shear, not the tangential component of shear.
    jac=normal/(nx*nx+nz*nz)
    return nx,nz,k,F(float(normal))*PANEL_TOL,jac


def plane_coord(p,nx,nz,k):
    return nx*p[0]+nz*p[2]+k*p[1]


def project(rows,panel,at,seam,width):
    nx,nz,k,tol,_=panel
    polys=[]
    for tri in rows:
        if not all(abs(plane_coord(p,nx,nz,k)-at)<=tol for p in tri):
            continue
        yz=[(p[1],-nz*p[0]+nx*p[2]) for p in tri]
        yz=halfspace(yz,lambda p:p[0]-seam+width)
        yz=halfspace(yz,lambda p:seam+width-p[0])
        if area(yz):
            polys.append(yz)
    return polys


def audit_panels(xyz, uv, parts, cut, shear):
    sx,sz=shear
    src=[[t for t,lower in zip(xyz,(uv[...,0]>.5).all(axis=1)) if lower==bool(1-i)]
         for i in (0,1)]
    assert sum(map(len,src))==len(xyz) and all(np.ptp(uv[...,0],axis=1)==0)
    seam=max(p[1] for tri in src[0] for p in tri)
    assert seam==min(p[1] for tri in src[1] for p in tri)
    panels=[]
    for a,b in edges(RING):
        c=plane_coeffs(a,b,shear)
        at=max(plane_coord(p,*c[:3]) for tri in xyz for p in tri)
        panels.append((c,at))
    total={}
    actual_edges=[]
    for label,offset in MODES.items():
        out=[]
        for i,name in enumerate(NAMES):
            _,v,f=parts[name]
            dy=offset[i]
            w=[(x-sx*dy,y+dy,z-sz*dy) if abs(y-cut)<F(1,1000000) else (x,y,z) for x,y,z in v]
            out.append([[w[j] for j in face] for face in f])
        report={}
        for width in WIDTHS:
            each=[]
            for j,(panel,at) in enumerate(panels):
                ref=[project(t,panel,at,seam,width) for t in src]
                got=[project(t,panel,at,seam,width) for t in out]
                assert all(ref), f"Missing source facet {j}"
                m=projected_metrics(ref,got)
                m={k:v*panel[-1] for k,v in m.items()}
                each.append(dict(facet=j,**m))
                if label=="actual" and width==WIDTHS[-1]:
                    lo=max(p[0] for q in got[0] for p in q)
                    hi=min(p[0] for q in got[1] for p in q)
                    actual_edges.append([float(lo-seam),float(hi-seam)])
            report[str(float(width))]=each
        total[label]=report
    return float(seam),actual_edges,total


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    arg=parser.parse_args()
    pin(arg.source_tree,NEW)
    arg.work.mkdir()
    out={}
    for name,(shear,middle) in SHAPES.items():
        root=arg.work/name
        root.mkdir()
        mesh=prism(shear,middle)
        payload=None
        cases={}
        for marked in (False,True):
            make_fixtures(root,mesh,2,marked)
            prefix="marked" if marked else "clean"
            files=[root/f"{prefix}-{filter_id}.glb" for filter_id in (9728,9729)]
            assert read_glb(files[0].read_bytes())[1]==read_glb(files[1].read_bytes())[1]
            for glb in files:
                axis,cut,colors=cut_from_cli(arg.source_tree,glb)
                assert axis==1 and (colors==PALETTE[::-1]).all()
                z=glb.with_suffix(".zip")
                signatures=payload_signatures(z)
                if payload is None:
                    payload=signatures
                assert signatures==payload
            inputs=fixture_data(files[1],axis,cut,colors)
            # Tiny plane-coordinate artifacts are audited independently against
            # exported geometry below; not included in the texture band test.
            test=check(*inputs,seam_band_mm=1e-10,refine_depth=8,node_cap=8000)
            assert test["status"]==("loss_witness" if marked else "bounded")
            cases[prefix]=test
        _,parts=read_output(root/"clean-9729.zip")
        xyz=[list(map(lambda v:tuple(F(x) for x in v),tri)) for tri in inputs[2].tolist()]
        seam,edge_offsets,bands=audit_panels(xyz,inputs[0],parts,F(cut),shear)
        assert len(edge_offsets)==8
        actual=bands["actual"]["0.5"]
        assert max(abs(x) for pair in edge_offsets for x in pair)<1e-5
        assert max(max(m[k] for k in ("off_color_label_mm2","uncovered_mm2","ambiguous_overlap_mm2")) for m in actual)<.001
        for key,label,ratio in (("shift","off_color_label_mm2",.001),
                                ("gap","uncovered_mm2",.002),
                                ("overlap","ambiguous_overlap_mm2",.002)):
            assert all(abs(m[label]/m["reference_mm2"]-ratio)<1e-5 for m in bands[key]["0.5"])
        if middle:
            assert max(abs(x) for pair in edge_offsets for x in pair)>1e-9
        else:
            assert not any(x for pair in edge_offsets for x in pair)
        out[name]=dict(raw_source_seam_m=middle,shear=[float(x) for x in shear],source_faces=len(mesh.faces),cut_mm=cut,
                       source_seam_mm=seam,exported_edge_offsets_mm=edge_offsets,
                       texture_checks=cases,bands_by_facet=bands,payload_hashes=payload)
    with (arg.work/"result.json").open("x") as f:
        json.dump(out,f,indent=2,sort_keys=True)
        f.write("\n")
    for name,r in out.items():
        print(name,r["source_faces"],r["cut_mm"],r["source_seam_mm"],r["exported_edge_offsets_mm"],r["texture_checks"])


if __name__=="__main__":
    main()
