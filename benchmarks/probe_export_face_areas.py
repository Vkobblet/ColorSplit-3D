"""Audit whether the exporter retains tiny positive faces and rejects exact degeneracy."""
import io
import json
from pathlib import Path
import tempfile

import numpy as np
import trimesh

from colorsplit.engine import Part
from colorsplit.export import verified_part_payload
from colorsplit.io import load_model


def min_face_area(m):
    xyz=np.asarray(m.vertices)[m.faces]
    v=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    return float(np.hypot(np.hypot(v[:,0], v[:,1]), v[:,2]).min()/2)


def split_face(delta, offset):
    """Replace one of an original tetrahedron's faces with three coplanar faces."""
    # Use exactly represented corners and bounds.
    # This avoids accidental nonzero rounding of an exact collinear face.
    v=np.array([[0,0,0],[4,0,0],[0,3,0],[0,0,5]],dtype=float)
    f=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
    m=trimesh.Trimesh(vertices=v,faces=f,process=False)
    area=np.vstack([v,[1,delta,0]])+[offset,offset,0.]
    t=trimesh.Trimesh(vertices=area,faces=np.vstack([f[1:],[[0,2,4],[2,1,4],[1,0,4]]]),process=False)
    assert m.is_volume and t.is_volume
    assert np.allclose(m.volume,t.volume)
    return t


def check(m, title):
    row={"case": title, "source_area":min_face_area(m),"source_faces":len(m.faces)}
    try:
        fmt,data,report=verified_part_payload(Part(m,(17,55,117),"fixture"))
    except ValueError as exc:
        return dict(row, status="refused",reason=str(exc))
    if fmt=="stl":
        reopened=trimesh.load_mesh(io.BytesIO(data),file_type=fmt)
    else:
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"part.3mf"
            p.write_bytes(data)
            reopened=load_model(p).mesh
    return dict(row,status="exported",format=fmt,reopened_area=min_face_area(reopened),
                reopened_faces=len(reopened.faces), report=report)


def run():
    rows=[]
    for dx in (0., 4096.):
        for d in (0.,2**-24,2**-15,2**-8):
            rows.append(check(split_face(d,dx),f"offset_{dx:g}_height_{d:g}"))
    return rows


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
