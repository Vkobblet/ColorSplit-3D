"""Create original four-texel GLB controls for stage-level comparisons."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
import trimesh
from trimesh.visual.texture import TextureVisuals
from trimesh.visual.material import PBRMaterial


def make_fixture(tmp_path, solid=False):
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
    p=tmp_path/("triangle.glb" if solid else "flat-triangle.glb")
    p.write_bytes(trimesh.Scene(m).export(file_type="glb"))
    return p



if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    p=parser.parse_args().destination
    p.mkdir(parents=True,exist_ok=True)
    for solid in (False,True):
        print(make_fixture(p,solid))
