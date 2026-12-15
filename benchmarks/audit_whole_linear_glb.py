"""Reproduce patch-level refinement on actual closed GLB test files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from audit_linear_cells import check, cut_from_cli, decode, encode, fixture_data
from audit_pr42_coalesced import payload_signatures
from audit_pr42_filter_scope import PALETTE, read_glb, write_glb, source
from audit_pr42_repeat_atlas import NEW, pin


def make_fixtures(root, mesh, axis, marked):
    # Every sample on blue side picks column 15 under nearest. Linear sees
    # column 14 at 37.5% weight, varying with V (including rank-one UV triangles).
    xyz = mesh.triangles.reshape(-1,3)
    soup = trimesh.Trimesh(xyz,np.arange(len(xyz)).reshape(-1,3),process=False)
    blue = mesh.triangles_center[:,axis]<mesh.bounds[:,axis].mean()
    u = np.where(blue,15.125,17.0)/32
    uv = np.stack((np.repeat(u,3),np.tile([.25,.25,.75],len(u))),axis=1)
    pixels = np.empty((32,32,3),dtype=np.uint8)
    pixels[:,:16],pixels[:,16:] = PALETTE
    pixels[::2,14] = [110,102,220]
    pixels[1::2,14] = [62,151,220]
    if marked:
        pixels[15,14] = [248,61,72]
    soup.visual = TextureVisuals(uv=uv,material=PBRMaterial(baseColorTexture=Image.fromarray(pixels)))
    doc,data=read_glb(trimesh.Scene(soup).export(file_type="glb"))
    for mode in (9728,9729):
        doc["samplers"]=[dict(minFilter=mode,magFilter=mode,wrapS=10497,wrapT=10497)]
        for t in doc["textures"]:
            t["sampler"]=0
        write_glb(root/f'{"marked" if marked else "clean"}-{mode}.glb',doc,data)


def run(root, tree):
    mesh,axis=source(root)
    welded = mesh.copy()
    welded.visual = trimesh.visual.ColorVisuals(welded)
    welded.merge_vertices(merge_tex=True,merge_norm=True)
    welded.fix_normals(multibody=True)
    assert welded.is_volume
    expect_payload=None
    rows={}
    for marked in (False,True):
        make_fixtures(root,mesh,axis,marked)
        base="marked" if marked else "clean"
        paths=[root/f"{base}-{n}.glb" for n in (9728,9729)]
        assert read_glb(paths[0].read_bytes())[1]==read_glb(paths[1].read_bytes())[1]
        cut={}
        for path in paths:
            cut_axis, cut_mm, side_palette = cut_from_cli(tree,path)
            assert {*map(tuple,side_palette)}=={*map(tuple,PALETTE)}
            payload=payload_signatures(path.with_suffix(".zip"))
            if expect_payload is None:
                expect_payload=payload
            assert payload==expect_payload
            cut[path.stem]=[cut_axis,cut_mm,side_palette.tolist()]
        assert list(cut.values())[0]==list(cut.values())[1]
        inputs=fixture_data(paths[1],cut_axis,cut_mm,side_palette)
        # Match the previous optional seam band. Exact cut analyzed separately.
        b=1e-10
        result={}
        opts=dict(seam_band_mm=b,refine_depth=8,node_cap=6000)
        result["coarse"]=check(*inputs,seam_band_mm=b)
        result["refined"]=check(*inputs,**opts)
        result["with_exact_reported_cut"]=check(*inputs,**{**opts,"seam_band_mm":0.})
        result["cut_axis"],result["reported_cut_mm"]=cut_axis,cut_mm
        result["stl_and_3mf_payload_hashes"]=payload
        result["same_binary_nearest_and_linear"]=True
        result["source_binary_sha256"]=sha256(read_glb(paths[1].read_bytes())[1]).hexdigest()
        if marked:
            assert result["refined"]["status"]=="loss_witness"
            assert result["refined"]["witness_lower"]>24
            assert abs(result["refined"]["witness_from_cut_mm"])>1
        else:
            assert result["coarse"]["status"]=="unverified_bound"
            assert result["refined"]["status"]=="bounded"
            exact=result["with_exact_reported_cut"]
            assert exact["status"]=="loss_witness" and abs(exact["witness_from_cut_mm"])<b
            n=result["refined"]["nodes"]
            result["caps"]=[check(*inputs,**{**opts,"node_cap":c}) for c in (0,1,n-1,n)]
            assert [r["status"] for r in result["caps"]]==["unverified_budget"]*3+["bounded"]
            assert result["caps"][2]["finished_patches"]==result["refined"]["patches"]-1
            result["outer_cell_cap"]=check(*inputs,**opts,cap=1)
            assert result["outer_cell_cap"]["budget_kind"]=="cells"
            # Independent V sweep across all rows: sample the same two-column
            # interpolation manually and verify the largest byte-RGB difference.
            px=inputs[3]
            y=np.linspace(0,32,65537)
            a=np.floor(y).astype(int)
            f=(y-a)[:,None]
            pair=.375*decode(px[:,14])+.625*decode(px[:,15])
            rgb=np.rint(encode((1-f)*pair[a%32]+f*pair[(a+1)%32]))
            result["independent_blue_65537_samples_max"]=float(np.linalg.norm(rgb-PALETTE[0],axis=1).max())
            assert result["independent_blue_65537_samples_max"]<=result["refined"]["max_rgb_upper"]<=24
        rows[base]=result
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    arg=parser.parse_args()
    pin(arg.source_tree,NEW)
    arg.work.mkdir()
    with (arg.work/"result.json").open("x") as f:
        out=run(arg.work,arg.source_tree)
        json.dump(out,f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps({tag:{k:v for k,v in values.items() if k!="stl_and_3mf_payload_hashes"} for tag,values in out.items()},sort_keys=True))


if __name__=="__main__":
    main()
