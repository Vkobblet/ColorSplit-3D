"""Generate the original two-tone stepped robot, upright or inverted."""
import argparse
from pathlib import Path
import numpy as np
import trimesh as tr

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--inverted", action="store_true",
                        help="Reflect the shape vertically and preserve each face color.")
    parser.add_argument("--collar-mm", default=0.0, type=float,
                        help="Extend the wide section's color above the step.")
    args = parser.parse_args()
    collar = args.collar_mm
    if not 0 <= collar <= 5:
        parser.error("--collar-mm must be 0–5")
    rings = [(32, 22, 0), (32, 22, 30), (24, 18, 30)]
    if collar:
        rings.append((24, 18, 30 + collar))
    rings.append((24, 18, 48))
    last_layer = len(rings)-2
    xyz = np.array([(x*w/2, y*d/2, z) for w,d,z in rings
                    for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]], dtype=float)
    faces = [[0,2,1],[0,3,2]]
    labels = [0,0]
    for layer in range(len(rings)-1):
        for k in range(4):
            a=4*layer+k; b=4*layer+(k+1)%4; c=b+4; d=a+4
            faces += [[a,b,c],[a,c,d]]
            labels += [int(layer==last_layer)]*2
    n = 4*(len(rings)-1)
    faces += [[n,n+1,n+2],[n,n+2,n+3]]
    labels += [1,1]
    if args.inverted:
        xyz[:, 2] = 48 - xyz[:, 2]
    m=tr.Trimesh(xyz,faces,process=False)
    m.fix_normals()
    assert m.is_volume and len(m.split())==1
    # Engine imports glTF in metres and converts Y-up into Z-up.
    gltf_xyz=m.vertices[:,[0,2,1]].copy()/1000
    gltf_xyz[:,2]*=-1
    scene=tr.Scene()
    for i, rgba in enumerate(([235,47,64,255],[35,92,235,255])):
        part=tr.Trimesh(gltf_xyz,m.faces[np.array(labels)==i],process=False)
        mat=tr.visual.material.PBRMaterial(baseColorFactor=rgba)
        part.visual=tr.visual.TextureVisuals(material=mat)
        scene.add_geometry(part)
    args.output.write_bytes(scene.export(file_type="glb"))

if __name__=="__main__":
    main()
