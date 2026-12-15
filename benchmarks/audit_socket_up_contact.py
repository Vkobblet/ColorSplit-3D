"""Negative controls for a global socket-up recommendation; never prints."""
import argparse
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy.spatial import ConvexHull
import trimesh

from audit_beveled_a1_slices import (
    NAMES, digest, inner_peg, mesh_of, orient_host, read_output,
    support_sample,
)
from audit_beveled_exterior_seam import RING
from audit_linear_cells import cut_from_cli
from audit_pr42_repeat_atlas import NEW, pin
from audit_shallow_pocket_bambu import slice_host
from audit_shallow_inlay_slices import slice_part
from audit_whole_linear_glb import make_fixtures
from colorsplit.a1_evidence import inspect_slice
from verify_print_stl_pose import read_print_stl, register_pose, verify_axial_print_stl

CASES={"broad_cap":(.9,0.),"narrow_offset_cap":(.1,.009),"pointed_tip":(0.,.007)}


def fixture(cap_scale,offset):
    n=len(RING)
    cap=[(x*cap_scale/1000+offset,y*cap_scale/1000,-.023) for x,y in RING] if cap_scale else [(offset,0.,-.023)]
    verts=[(x/1000,y/1000,z) for z in (.023,0.) for x,y in RING]+cap
    faces=[]
    for base in (0,n):
        for i in range(n):
            j=(i+1)%n
            if base==n and not cap_scale:
                faces.append((base+i,base+j,2*n))
            else:
                faces.extend(((base+i,base+j,base+j+n),(base+i,base+j+n,base+i+n)))
    for i in range(1,n-1):
        faces.append((0,i+1,i))
        if cap_scale:
            faces.append((2*n,2*n+i,2*n+i+1))
    m=trimesh.Trimesh(verts,faces,process=False)
    m.fix_normals()
    assert m.is_volume and m.euler_number==2 and len(m.split())==1
    return m


def plate_evidence(m):
    if not m.is_volume or abs(m.bounds[0,2])>1e-5:
        raise ValueError("Expected registered closed bed-normalized STL")
    contact=np.all(abs(m.triangles[:,:,2]) <= 1e-5,axis=1)
    area=float(m.area_faces[contact].sum())
    hull_margin=None
    if area>0.:
        vertices=np.unique(m.triangles[contact,:,:2].reshape(-1,2),axis=0)
        hull=ConvexHull(vertices)
        # Convex hull is a necessary-condition support polygon for a uniform
        # rigid solid, not a contact/adhesion or partially printed mass model.
        hull_margin=float(-max(hull.equations[:,:2] @ m.center_mass[:2]+hull.equations[:,2]))
    return dict(planar_contact_mm2=area,solid_mass_projection_hull_margin_mm=hull_margin,
                part_height_mm=float(m.extents[2]))


def diagnostics(lower,upper):
    a=lower["planar_contact_mm2"]
    b=upper["planar_contact_mm2"]
    if not a:
        raise ValueError("Missing intended baseline bed face")
    if not b:
        return "no_planar_contact"
    if upper["solid_mass_projection_hull_margin_mm"]<=0:
        return "solid_mass_projection_outside_contact_hull"
    if b < a*.75:
        return "substantial_planar_contact_loss"
    return "candidate_for_slice_review"


def run(args):
    args.work.mkdir()
    out=dict(physical_print_verified=False,rows=[],classification={})
    for name,p in CASES.items():
        case=args.work/name
        case.mkdir()
        geom=fixture(*p)
        make_fixtures(case,geom,2,False)
        glb=case/"clean-9728.glb"
        axis,_,_=cut_from_cli(args.source_tree,glb)
        assert axis==1
        bundle=glb.with_suffix(".zip")
        report,parts=read_output(bundle)
        meshes=[mesh_of(parts[n]) for n in NAMES]
        peg=inner_peg(report,meshes)
        with zipfile.ZipFile(bundle) as z:
            payload=z.read("print/02-upper.stl")
        baseline=read_print_stl(payload)
        base_pose,err=verify_axial_print_stl(meshes[1],payload,report["insert_axis"])
        alternative,restore,posed,contact=orient_host(baseline,[0,0,-1])
        verified_flip,_=register_pose(baseline,read_print_stl(alternative),np.diag([1.,-1.,-1.]))
        assert np.allclose(verified_flip,np.linalg.inv(restore),rtol=0.,atol=1e-5)
        ref,alt=map(plate_evidence,(baseline,posed))
        assert np.isclose(alt["planar_contact_mm2"],contact)
        assert ref["solid_mass_projection_hull_margin_mm"]>0
        decision=diagnostics(ref,alt)
        out["classification"][name]=decision
        assert decision == {"broad_cap":"candidate_for_slice_review",
                            "pointed_tip":"no_planar_contact",
                            "narrow_offset_cap":"solid_mass_projection_outside_contact_hull"}[name]
        for label,blob,pose,geometry in (
            ("exported",payload,base_pose,ref),
            ("socket_up",alternative,np.linalg.inv(restore)@base_pose,alt),
        ):
            stl=case/f"{label}.stl"
            stl.write_bytes(blob)
            expected=1 if label=="socket_up" else -1
            assert np.allclose(-pose[:3,1],[0.,0.,expected],atol=1e-10)
            target=case/f"sliced-{label}"
            sliced=slice_host(args.bambu,args.presets,stl,target,.4,supports=True)
            row=dict(slicer="bambu",case=name,source_faces=len(geom.faces),source_glb_sha256=digest(glb.read_bytes()),
                     original_stl_sha256=digest(payload),orientation=label,
                     nozzle_mm=.4,supports=True,stl_to_assembly_error_mm=err,**geometry,**sliced)
            if sliced["status"]!="refused":
                evidence=inspect_slice(target,nozzle=.4,source=stl)
                assert evidence["supports_enabled"] and evidence["supplied_input_sha256"]==digest(blob)
                row.update(filament_changes=evidence["changes"],layers=evidence["layers"])
                try:
                    row.update(support_sample(target,stl,pose,peg))
                except (ValueError, KeyError) as error:
                    row["path_probe_blocker"]=str(error)
            out["rows"].append(row)
            print("bambu",name,label,decision,geometry,row["status"],
                  row.get("warning"),row.get("support_in_peg_core"),row.get("path_probe_blocker"),flush=True)
            if args.orca is not None:
                target=case/f"orca-{label}"
                sliced=slice_part(args.orca,args.orca_presets,stl,target,nozzle=.4,supports=True)
                xr=dict({k:row[k] for k in ("case","source_faces","source_glb_sha256","original_stl_sha256",
                                           "orientation","nozzle_mm","supports","stl_to_assembly_error_mm")},
                        slicer="orca",**geometry,**sliced)
                if sliced["status"]!="refused":
                    assert sliced["monochrome_toolpath"] and sliced["supplied_input_sha256"]==digest(blob)
                    try:
                        xr.update(support_sample(target,stl,pose,peg,archive_name="a1.gcode.3mf"))
                    except (ValueError, KeyError) as error:
                        xr["path_probe_blocker"]=str(error)
                out["rows"].append(xr)
                print("orca",name,label,decision,xr["status"], xr.get("support_in_peg_core"),
                      xr.get("plate_warning"),xr.get("error"),flush=True)
    with (args.work/"result.json").open("x") as f:
        json.dump(out,f,indent=2,sort_keys=True)
        f.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("bambu","presets","source-tree","work"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--orca",type=Path)
    parser.add_argument("--orca-presets",type=Path)
    args=parser.parse_args()
    if (args.orca is None)!=(args.orca_presets is None):
        parser.error("--orca and --orca-presets must be provided together")
    for key,value in vars(args).items():
        if value is not None:
            setattr(args,key,value.resolve())
    pin(args.source_tree,NEW)
    run(args)


if __name__=="__main__":
    main()
