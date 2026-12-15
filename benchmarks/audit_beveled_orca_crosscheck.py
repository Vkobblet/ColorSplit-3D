"""Replicate beveled peg support interference with OrcaSlicer on exact STLs."""
import argparse
import json
from pathlib import Path
import zipfile

import numpy as np
import trimesh

from audit_beveled_a1_slices import (
    CASES, NAMES, digest, inner_peg, mesh_of, orient_host, print_transform,
    read_output, support_sample,
)
from audit_shallow_inlay_slices import slice_part


def bed_geometry(stl_mesh, pose, expected):
    opening=(-pose[:3,1]).tolist()
    assert np.allclose(opening,[0.,0.,expected],atol=1e-10)
    bottom=stl_mesh.triangles[:,:,2]
    faces=np.all(abs(bottom-stl_mesh.bounds[0,2])<1e-5,axis=1)
    contact=float(stl_mesh.area_faces[faces].sum())
    assert contact>0. and abs(stl_mesh.bounds[0,2])<1e-6
    return dict(socket_opening_z=int(expected),bed_contact_area_mm2=contact,
                part_height_mm=float(stl_mesh.extents[2]))


def archive_settings(target):
    with zipfile.ZipFile(target/"a1.gcode.3mf") as packed:
        p=json.loads(packed.read("Metadata/project_settings.config"))
    keys=("support_type","support_threshold_angle","bridge_no_support","wall_generator")
    row={k:str(p[k]) for k in keys}
    assert row==dict(support_type="normal(auto)",support_threshold_angle="30",
                     bridge_no_support="0",wall_generator="arachne")
    return row


def run(args):
    args.work.mkdir()
    raw=(args.bambu_results/"result.json").read_bytes()
    prior=json.loads(raw)
    out=dict(physical_print_verified=False,source_bambu_json_sha256=digest(raw),
             profiles={p.name:digest(p.read_bytes()) for p in sorted(args.presets.glob("*.json"))},
             rows=[])
    for case in CASES:
        ref=args.bambu_results/case
        source=args.fixtures/case/"clean-9729.zip"
        report,parts=read_output(source)
        meshes=[mesh_of(parts[name]) for name in NAMES]
        peg=inner_peg(report,meshes)
        original_mesh=trimesh.load_mesh(ref/"02-upper-exported.stl")
        original,err=print_transform(meshes[1],original_mesh)
        alternative,restore,_,_=orient_host(original_mesh,[0,0,-1])
        for orientation,pose,z in (("exported",original,-1),("socket_up",np.linalg.inv(restore)@original,1)):
            stl=ref/f"02-upper-{orientation}.stl"
            actual=stl.read_bytes()
            if orientation=="socket_up":
                assert actual==alternative
            else:
                with zipfile.ZipFile(source) as bundle:
                    assert actual==bundle.read("print/02-upper.stl")
            h=digest(actual)
            print_pose=bed_geometry(trimesh.load_mesh(stl),pose,z)
            for nozzle in (.2,.4):
                bambu,=(r for r in prior["rows"] if r["case"]==case and r["part"]=="02-upper"
                        and r["orientation"]==orientation and r["nozzle_mm"]==nozzle
                        and r["supports"])
                assert h==bambu["supplied_input_sha256"]
                target=args.work/f"{case}-{orientation}-{nozzle}"
                sliced=slice_part(args.orca,args.presets,stl,target,nozzle=nozzle,supports=True)
                row=dict(case=case,part="02-upper",nozzle_mm=nozzle,orientation=orientation,
                         stl_to_assembly_error_mm=err,**print_pose,**sliced,
                         bambu_status=bambu["status"],
                         bambu_support_in_peg_core=bambu["support_in_peg_core"])
                if sliced["status"]!="refused":
                    assert sliced["supplied_input_sha256"]==h and sliced["monochrome_toolpath"] is True
                    row.update(**archive_settings(target))
                    try:
                        path=support_sample(target,stl,pose,peg,archive_name="a1.gcode.3mf")
                        row.update(path, support_classification_matches_bambu=(
                            (path["support_in_peg_core"]>0)==(bambu["support_in_peg_core"]>0)))
                    except (ValueError, KeyError) as error:
                        row["path_probe_blocker"]=str(error)
                out["rows"].append(row)
                print(case,orientation,nozzle,row["status"],
                      row.get("support_in_peg_core"),row.get("path_probe_blocker"),flush=True)
    with (args.work/"result.json").open("x") as f:
        json.dump(out,f,indent=2,sort_keys=True)
        f.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("orca","presets","bambu-results","fixtures","work"):
        parser.add_argument("--"+key,type=Path,required=True)
    args=parser.parse_args()
    for key,value in vars(args).items():
        setattr(args,key,value.resolve())
    run(args)


if __name__=="__main__":
    main()
