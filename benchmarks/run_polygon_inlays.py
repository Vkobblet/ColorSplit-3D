#!/usr/bin/env python3
"""Write a synthetic watertight L-and-triangle inlay fixture in binary PLY."""
import argparse
from pathlib import Path
import struct
from shapely import Point, Polygon

BASE=(70,78,94)
COLORS=((237,75,73),(53,135,238))


def fixture_bytes(thickness=5., edge_patch=False, ring=False, narrow_post=False):
    xx=tuple(float(i) for i in range(-20,21,4))
    yy=tuple(float(i) for i in range(-12,13,4))
    lshape=[(-12,-8),(-4,-8),(-4,-4),(-8,-4),(-8,4),(-12,4)]
    if edge_patch:
        lshape=[(x-8,y) for x,y in lshape]
    red=Polygon(lshape)
    if ring:
        inner=[(-12,-4),(-8,-4),(-8,4),(-12,4)]
        if narrow_post:
            xx=tuple(sorted(set(xx)|{-10.5,-9.5}))
            inner=[(-10.5,-4),(-9.5,-4),(-9.5,4),(-10.5,4)]
        red=Polygon([(-16,-8),(-4,-8),(-4,8),(-16,8)],[inner])
    painted=[(red,COLORS[0]),(Polygon([(4,-4),(16,-4),(16,8)]),COLORS[1])]
    verts=[]; faces=[]; rgb=[]
    def quad(vertices, check_color=False):
        j=len(verts); verts.extend(vertices)
        for ia,ib,ic in ((0,1,2),(0,2,3)):
            face=[j+ia,j+ib,j+ic];faces.append(face)
            c=BASE
            if check_color:
                cent=Point(*[sum(verts[k][i] for k in face)/3 for i in (0,1)])
                c=next((v for patch,v in painted if patch.covers(cent)),BASE)
            rgb.append(c)
    for a,b in zip(xx,xx[1:]):
        for c,d in zip(yy,yy[1:]):
            quad([(a,c,thickness),(b,c,thickness),(b,d,thickness),(a,d,thickness)],True)
            quad([(a,d,0),(b,d,0),(b,c,0),(a,c,0)])
        quad([(a,-12,0),(b,-12,0),(b,-12,thickness),(a,-12,thickness)])
        quad([(b,12,0),(a,12,0),(a,12,thickness),(b,12,thickness)])
    for c,d in zip(yy,yy[1:]):
        quad([(20,c,0),(20,d,0),(20,d,thickness),(20,c,thickness)])
        quad([(-20,d,0),(-20,c,0),(-20,c,thickness),(-20,d,thickness)])
    header=("ply\nformat binary_little_endian 1.0\n"
            f"element vertex {len(verts)}\nproperty float x\nproperty float y\nproperty float z\n"
            f"element face {len(faces)}\nproperty list uchar int vertex_indices\n"
            "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
    return (header.encode()+b"".join(struct.pack("<fff",*v) for v in verts)
            +b"".join(struct.pack("<BiiiBBB",3,*f,*c) for f,c in zip(faces,rgb)))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--ring",action="store_true")
    args=parser.parse_args()
    with args.output.open("xb") as file:
        file.write(fixture_bytes(ring=args.ring))
