"""Offline Bambu Studio A1 one-color jobs from the verified beveled fixtures."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy.spatial import cKDTree
import trimesh

from audit_curved_pocket_orientation import from_sliced, solid_witness
from audit_exported_linear_seam import NAMES, read_output
from audit_shallow_pocket_bambu import slice_host
from audit_shallow_pocket_orientation import orient_host
from colorsplit.a1_evidence import inspect_slice

CASES=("beveled_straight","beveled_offset_seam")
REORDER=[2,0,1]


def digest(raw):
    return sha256(raw).hexdigest()


def mesh_of(part):
    _,v,f=part
    return trimesh.Trimesh(np.asarray(v,float),np.asarray(f),process=False)


def print_transform(assembly,printed):
    pose=np.eye(4)
    pose[:3,:3]=np.eye(3)[REORDER]
    p=assembly.copy().apply_transform(pose)
    pose[:3,3]=[-p.bounds.mean(axis=0)[0],-p.bounds.mean(axis=0)[1],-p.bounds[0,2]]
    p.apply_translation(pose[:3,3])
    err=max(cKDTree(p.vertices).query(printed.vertices)[0].max(),
            cKDTree(printed.vertices).query(p.vertices)[0].max())
    if not (err<1e-5 and len(p.faces)==len(printed.faces) and printed.is_volume):
        raise ValueError(f"Unable to register exported print STL to assembly geometry, error={err}")
    return pose,float(err)


def inner_peg(report, meshes):
    assert report["insert_axis"]=="Y"
    j=report["joints"]
    x,z=j["xy_in_local_cut_frame_mm"][::-1]
    y=report["cut_coordinate_mm"]
    radius=j["diameter_mm"]/2-.03
    depth=j["length_mm"]-.12
    # Assembly world cut normal is +Y. A 0.06 mm axial and 0.03 mm
    # radial inset avoids testing nominal boundary contact.
    cyl=trimesh.creation.cylinder(radius=radius,height=depth,sections=48)
    cyl.apply_transform(trimesh.geometry.align_vectors([0,0,1],[0,1,0]))
    cyl.apply_translation([x,y+.06+depth/2,z])
    assert meshes[0].contains(cyl.vertices).all()
    assert not meshes[1].contains(cyl.vertices).any()
    return cyl


def support_sample(target,stl,pose,peg, *, archive_name="A1.gcode.3mf"):
    arcs={"support":[],"model":[]}
    paths=from_sliced(target,stl,np.linalg.inv(pose),archive_name=archive_name,arc_sink=arcs)
    result={}
    for role,linear in paths.items():
        arc=arcs[role]
        chords=np.concatenate(arc) if arc else np.empty((0,2,3))
        linear_hits=solid_witness(linear,peg)
        chord_hits=solid_witness(chords,peg)
        result.update({
            f"{role}_linear_segments":len(linear), f"{role}_arc_chords":len(chords),
            f"{role}_in_peg_core":linear_hits+chord_hits,
            f"{role}_arc_chords_in_peg_core":chord_hits})
    return result


def run(args):
    args.work.mkdir()
    raw=(args.fixtures/"result.json").read_bytes()
    source=json.loads(raw)
    out=dict(physical_print_verified=False,source_benchmark_sha256=digest(raw),
             profiles={p.name:digest(p.read_bytes()) for p in sorted(args.presets.glob("*.json"))},
             rows=[])
    for case in CASES:
        root=args.fixtures/case
        bundle=root/"clean-9729.zip"
        report,parts=read_output(bundle)
        meshes=[mesh_of(parts[name]) for name in NAMES]
        peg=inner_peg(report,meshes)
        staging=args.work/case
        staging.mkdir()
        for i,name in enumerate(NAMES):
            filename=f"print/{name}.stl"
            with zipfile.ZipFile(bundle) as z, zipfile.ZipFile(root/"marked-9729.zip") as marked:
                b=z.read(filename)
                assert b==marked.read(filename)
            sha=digest(b)
            assert sha==source[case]["payload_hashes"][filename]
            m=trimesh.load(BytesIO(b),file_type="stl",force="mesh")
            original,err=print_transform(meshes[i],m)
            variants=[("exported",b,original)]
            if i==1:
                fresh,restore,_,_=orient_host(m,[0,0,-1])
                variants.append(("socket_up",fresh,np.linalg.inv(restore)@original))
            for orientation,payload,pose in variants:
                stl=staging/f"{name}-{orientation}.stl"
                stl.write_bytes(payload)
                for nozzle in (.2,.4):
                    for supports in (False,True):
                        target=staging/f"{name}-{orientation}-{nozzle}-{int(supports)}"
                        result=slice_host(args.bambu,args.presets,stl,target,nozzle,supports=supports)
                        row=dict(case=case,part=name,rgb=list(parts[name][0]),orientation=orientation,
                                 nozzle_mm=nozzle,supports=supports,exported_stl_sha256=sha,
                                 stl_to_assembly_error_mm=err,**result)
                        if result["status"]!="refused":
                            evidence=inspect_slice(target,nozzle=nozzle,source=stl)
                            assert evidence["supports_enabled"]==supports
                            assert evidence["supplied_input_sha256"]==digest(payload)
                            row.update(toolpath_sha256=evidence["toolpath_sha256"],
                                       estimated_layers=evidence["layers"],filament_changes=evidence["changes"])
                            if i==1:
                                try:
                                    row.update(support_sample(target,stl,pose,peg))
                                except (ValueError, KeyError) as error:
                                    row["path_probe_blocker"]=str(error)
                        out["rows"].append(row)
                        print(case,name,orientation,nozzle,supports,
                              row["status"],row.get("support_in_peg_core"),
                              row.get("path_probe_blocker"),flush=True)
    with (args.work/"result.json").open("x") as f:
        json.dump(out,f,indent=2,sort_keys=True)
        f.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("bambu","presets","fixtures","work"):
        parser.add_argument("--"+key,type=Path,required=True)
    args=parser.parse_args()
    for key,value in vars(args).items():
        setattr(args,key,value.resolve())
    run(args)


if __name__=="__main__":
    main()
