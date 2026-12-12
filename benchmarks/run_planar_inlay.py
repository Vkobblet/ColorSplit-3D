#!/usr/bin/env python3
"""Read colored face meshes and create an experimental planar inlay sample ZIP."""
import argparse
import io
import json
from pathlib import Path
import struct
import zipfile

import numpy as np


from colorsplit.export import assembly_3mf
from colorsplit.io import load_model
from colorsplit.planar_inlay import InlayConfig, planar_inlays

BASE=(70,78,94)
COLORS=((237,75,73),(53,135,238))


def fixture_bytes(thickness=5., edge_patch=False, subdivisions=0):
    """Original, watertight 40x24 mm sample with two colored regions, binary PLY."""
    xx=(-20.,-13.,-5.,4.,14.,20.)
    yy=(-12.,-5.,5.,12.)
    verts=[]; faces=[]; rgb=[]
    def quad(vertices, color):
        j=len(verts); verts.extend(vertices)
        faces.extend([(j,j+1,j+2),(j,j+2,j+3)]);rgb.extend([color,color])
    for i,(a,b) in enumerate(zip(xx,xx[1:])):
        for j,(c,d) in enumerate(zip(yy,yy[1:])):
            tags={(0 if edge_patch else 1,1):COLORS[0],(3,1):COLORS[1]}
            quad([(a,c,thickness),(b,c,thickness),(b,d,thickness),(a,d,thickness)],tags.get((i,j),BASE))
            quad([(a,d,0),(b,d,0),(b,c,0),(a,c,0)],BASE)
        quad([(a,-12,0),(b,-12,0),(b,-12,thickness),(a,-12,thickness)],BASE)
        quad([(b,12,0),(a,12,0),(a,12,thickness),(b,12,thickness)],BASE)
    for c,d in zip(yy,yy[1:]):
        quad([(20,c,0),(20,d,0),(20,d,thickness),(20,c,thickness)],BASE)
        quad([(-20,d,0),(-20,c,0),(-20,c,thickness),(-20,d,thickness)],BASE)
    if not 0<=subdivisions<=3:
        raise ValueError("Expected 0–3 subdivision rounds.")
    for _ in range(subdivisions):
        newv=[];newf=[];newrgb=[]
        for (ia,ib,ic),color in zip(faces,rgb):
            a,b,c=np.array([verts[ia],verts[ib],verts[ic]])
            i=len(newv)
            newv.extend([a,b,c,(a+b)/2,(b+c)/2,(c+a)/2])
            newf.extend([(i,i+3,i+5),(i+3,i+1,i+4),(i+5,i+4,i+2),(i+3,i+4,i+5)])
            newrgb.extend([color]*4)
        verts,faces,rgb=newv,newf,newrgb
    header=("ply\nformat binary_little_endian 1.0\n"
            f"element vertex {len(verts)}\nproperty float x\nproperty float y\nproperty float z\n"
            f"element face {len(faces)}\nproperty list uchar int vertex_indices\n"
            "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
    return (header.encode()+b"".join(struct.pack("<fff",*v) for v in verts)
            +b"".join(struct.pack("<BiiiBBB",3,*f,*c) for f,c in zip(faces,rgb)))


def _zip_bytes(parts,report):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("assembly.3mf",assembly_3mf(parts))
        z.writestr("report.json",json.dumps(report,indent=2,allow_nan=False))
        z.writestr("README.txt","Separate PLA colors, 1 part per job. Use assembly.3mf as position reference. "
                  "Insert parts from above (+Z). Physical fit was not verified. Do not send assembly.3mf as a single-color job.\n")
        for p in parts:
            m=p.mesh.copy().apply_translation([0,0,-p.mesh.bounds[0,2]])
            z.writestr("print/"+p.name+".stl",m.export(file_type="stl"))
    return b.getvalue()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--make-fixture",action="store_true",help="write an original colored PLY to INPUT first")
    parser.add_argument("--subdivisions",type=int,choices=(0,1,2,3),default=0,help="subdivide fixture faces before exporting")
    parser.add_argument("--gap",type=float,default=.25)
    parser.add_argument("--nozzle",type=float,choices=(.2,.4),default=.4)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.make_fixture:
        with args.input.open("xb") as f:f.write(fixture_bytes(subdivisions=args.subdivisions))
    parts,report=planar_inlays(load_model(args.input),InlayConfig(gap_mm=args.gap,nozzle_mm=args.nozzle))
    with args.output.open("xb") as f:f.write(_zip_bytes(parts,report))
    print(json.dumps(report,allow_nan=False))


if __name__=="__main__":
    main()
