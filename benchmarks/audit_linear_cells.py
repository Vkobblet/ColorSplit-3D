"""QA-only flat-color bound for explicit glTF LINEAR/LINEAR + REPEAT."""
import argparse
from fractions import Fraction as F
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import struct
import sys
import subprocess
import zipfile
import os
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

from audit_pr42_filter_scope import PALETTE, create_fixture, oracle, read_glb, source

SIMPLEX = [(F(0), F(0)), (F(1), F(0)), (F(0), F(1))]
EPS_RGB = 1e-8
TOL = 24


def affine(corners, p):
    s, t = p
    a, b, c = corners
    return a + s * (b-a) + t * (c-a)


def clip(poly, vals, threshold):
    """Clip with rational barycentric coordinates, even if UV has rank 0/1."""
    out = []
    for a, b in zip(poly[-1:] + poly[:-1], poly):
        x, y = affine(vals, a)-threshold, affine(vals, b)-threshold
        if (x >= 0) != (y >= 0):
            w = x / (x-y)
            out.append(tuple(i + w*(j-i) for i, j in zip(a, b)))
        if y >= 0:
            out.append(b)
    return out


def area2(poly):
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a, b in zip(poly, poly[1:]+poly[:1])))


def decode(rgb):
    x = np.asarray(rgb, dtype=float)/255
    return np.where(x <= .04045, x/12.92, ((x+.055)/1.055)**2.4)


def encode(x):
    return 255 * np.where(x <= .0031308, 12.92*x, 1.055*x**(1/2.4)-.055)


def lerp4(a, x, y):
    return (a[0]*(1-x)+a[1]*x)*(1-y) + (a[2]*(1-x)+a[3]*x)*y


def check(faces_uv, side_values, positions, image, palette, factor=(1, 1, 1), *, cap=6000, seam_band_mm=0., refine_depth=None, node_cap=0):
    """This does not predict lighting, mipmaps, or physically printed color."""
    if refine_depth is not None:
        from audit_adaptive_linear import subdivide
    nodes = 0
    open_patches = 0
    band = F(seam_band_mm)
    h, w = image.shape[:2]
    texture = decode(image) * np.asarray(factor)
    patches = cells = 0
    worst = 0.
    face_mm2 = np.linalg.norm(np.cross(positions[:,1]-positions[:,0],positions[:,2]-positions[:,0]),axis=1)/2
    inconclusive = False
    for face, (uv, signed, xyz) in enumerate(zip(faces_uv, side_values, positions, strict=True)):
        if not np.any(np.cross(xyz[1]-xyz[0], xyz[2]-xyz[0])):
            continue
        u = [F(float(p[0]))*w-F(1,2) for p in uv]
        v = [F(float(p[1]))*h-F(1,2) for p in uv]
        signed = tuple(F(float(x)) for x in signed)
        for side in (0,1):
            # For an exactly coplanar face, use the normal in the caller's cut axis.
            if not any(signed):
                raise ValueError("fixture has an unassigned coplanar face")
            s = (1 if side else -1)
            part = clip(SIMPLEX, [s*x for x in signed], band)
            if not area2(part):
                continue
            pu, pv = [[affine(a,p) for p in part] for a in (u,v)]
            col = range(min(pu).__floor__(), max(pu).__floor__()+1)
            row = range(min(pv).__floor__(), max(pv).__floor__()+1)
            if len(col)*len(row) > cap-cells:
                result = dict(status="unverified_budget", patches=patches, cells=cells)
                if refine_depth is not None:
                    result.update(nodes=nodes, budget_kind="cells")
                return result
            for i,j in product(col,row):
                cells += 1
                poly = part
                for a, b in ((u,i),(v,j),([-x for x in u],-(i+1)),([-x for x in v],-(j+1))):
                    poly = clip(poly,a,b)
                if not area2(poly):
                    continue
                patches += 1
                xy = [(affine(u,p)-i,affine(v,p)-j) for p in poly]
                xs, ys = zip(*xy)
                a = texture[[h-1-j%h]*2+[h-1-(j+1)%h]*2,[i%w,(i+1)%w]*2]
                if refine_depth is not None:
                    result = subdivide(poly, [x-i for x in u], [y-j for y in v], a,
                                       palette[side].astype(float), max_depth=refine_depth,
                                       max_nodes=node_cap-nodes, include_bary=True)
                    nodes += result["visited"]
                    state = result["status"]
                    if state == "unverified_budget":
                        return dict(status=state, budget_kind="nodes", patches=patches, cells=cells,
                                    nodes=nodes, pending_in_patch=result["pending"],
                                    finished_patches=patches-1-open_patches)
                    if state == "loss_witness":
                        x,y = result.pop("uv")
                        bary = result.pop("bary_exact")
                        return dict(status=state, patches=patches, cells=cells, nodes=nodes,
                                    face=face, side=side, cell=[i,j],
                                    patch_mm2=float(area2(poly))*float(face_mm2[face]),
                                    witness_from_cut_mm=float(affine(signed,bary)),
                                    uv=[(x+i+.5)/w,(y+j+.5)/h], **{
                                        k:v for k,v in result.items() if k != "status"})
                    open_patches += (state == "unverified_bound")
                    worst = max(worst,result["max_leaf_upper"])
                    continue
                rect = np.array([encode(lerp4(a,float(x),float(y))) for x,y in
                                 product((min(xs),max(xs)),(min(ys),max(ys)))])
                # All actual rounded bytes lie between these expanded, rounded extrema.
                lo = np.ceil(rect.min(axis=0)-.5-EPS_RGB)
                hi = np.floor(rect.max(axis=0)+.5+EPS_RGB)
                target = palette[side].astype(float)
                upper = float(np.linalg.norm(np.maximum(abs(lo-target),abs(hi-target))))
                worst = max(worst, upper)
                if upper <= TOL:
                    continue
                # Every tested point is in the actual polygon, not merely its box.
                # Convex averages lie in the convex patch; check rounded-byte norm
                # with a margin against a possible exact half-byte tie.
                p_mid = tuple(sum(p[k] for p in poly)/len(poly) for k in (0,1))
                for bary in [p_mid, *[tuple((a+b)/2 for a,b in zip(p,p_mid)) for p in poly]]:
                    x,y = affine(u,bary)-i,affine(v,bary)-j
                    z = encode(lerp4(a,float(x),float(y)))
                    near_lo = np.ceil(z-.5-EPS_RGB)
                    near_hi = np.floor(z+.5+EPS_RGB)
                    delta = np.maximum(0,np.maximum(near_lo-target,target-near_hi))
                    lower = float(np.linalg.norm(delta))
                    if lower > TOL:
                        return dict(status="loss_witness", patches=patches,cells=cells,
                                    face=face,side=side,uv=[float((x+i+F(1,2))/w),float((y+j+F(1,2))/h)],
                                    linear_rgb=np.rint(z).astype(int).tolist(),
                                    delta_lower=lower,
                                    patch_mm2=float(area2(poly))*float(face_mm2[face]),
                                    witness_from_cut_mm=float(affine(signed,bary)))
                inconclusive = True
    result = dict(status="unverified_bound" if inconclusive or open_patches or not patches else "bounded",
                  patches=patches,cells=cells,max_rgb_upper=worst)
    if refine_depth is not None:
        result.update(nodes=nodes, open_patches=open_patches)
    return result


def fixture_data(path, cut_axis, cut_mm, side_palette):
    d,b = read_glb(path.read_bytes())
    size, tag = struct.unpack_from("<I4s",b)
    assert (size,tag)==(len(b)-8,b"BIN\0")
    assert len(d["meshes"])==1 and len(d["meshes"][0]["primitives"])==1
    assert not d.get("extensionsUsed")
    p = d["meshes"][0]["primitives"][0]
    assert p.get("mode",4)==4 and "COLOR_0" not in p["attributes"]
    mat = d["materials"][p["material"]]
    assert mat.get("alphaMode","OPAQUE")=="OPAQUE"
    m = mat["pbrMetallicRoughness"]
    ref = m["baseColorTexture"]
    assert ref.get("texCoord",0)==0 and not ref.get("extensions")
    tex = d["textures"][ref["index"]]
    smp = d["samplers"][tex["sampler"]]
    assert smp == dict(wrapS=10497,wrapT=10497,minFilter=9729,magFilter=9729)

    def view(index):
        v=d["bufferViews"][index]
        assert v["buffer"]==0
        start=8+v.get("byteOffset",0)
        return b[start:start+v["byteLength"]],v

    def accessor(index, fmt, sem, comp):
        a=d["accessors"][index]
        assert a["type"]==sem and a["componentType"]==comp and not a.get("sparse")
        data,v = view(a["bufferView"])
        return np.array([struct.unpack_from("<"+fmt,data,a.get("byteOffset",0)+i*v.get("byteStride",struct.calcsize("<"+fmt))) for i in range(a["count"])])

    ia = d["accessors"][p["indices"]]["componentType"]
    ind = accessor(p["indices"],{5121:"B",5123:"H",5125:"I"}[ia],"SCALAR",ia).reshape(-1,3)
    xyz = accessor(p["attributes"]["POSITION"],"fff","VEC3",5126)[ind]
    uv = accessor(p["attributes"]["TEXCOORD_0"],"ff","VEC2",5126)[ind]
    data,_ = view(d["images"][tex["source"]]["bufferView"])
    image = np.asarray(Image.open(BytesIO(data)).convert("RGB"))
    assert all(not set(n).intersection({"matrix","translation","rotation","scale"}) for n in d["nodes"])
    uv[...,1] = 1-uv[...,1]
    xyz = xyz[..., [0,2,1]] * [1000,-1000,1000]
    flat = xyz.reshape(-1,3)
    bottom,top = flat.min(axis=0),flat.max(axis=0)
    xyz = (xyz - np.r_[((bottom+top)/2)[:2],bottom[2]]) * (65 / max(top-bottom))
    vals = xyz[:,:,cut_axis]-cut_mm
    return uv,vals,xyz,image,side_palette,m.get("baseColorFactor",[1.]*4)[:3]


def cut_from_cli(source_tree, path):
    env={**os.environ,"PYTHONPATH":str(source_tree.resolve()/"src")}
    bundle=path.with_suffix(".zip")
    subprocess.run([sys.executable,"-m","colorsplit","split",str(path),"-o",str(bundle)],
                   env=env,check=True,capture_output=True,timeout=60)
    with zipfile.ZipFile(bundle) as z:
        report=json.loads(z.read("report.json"))
        with zipfile.ZipFile(BytesIO(z.read("assembly.3mf"))) as assembly:
            root=ET.fromstring(assembly.read("3D/3dmodel.model"))
    bases={e.get("name"):e.get("displaycolor") for e in root.findall(".//{*}base")}
    colors=np.array([list(bytes.fromhex(bases[k][1:])) for k in ("01-base","02-upper")])
    assert report["status"]=="accepted" and report["score"]==1
    return "XYZ".index(report["insert_axis"]),report["cut_coordinate_mm"],colors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--source-tree",type=Path,required=True)
    arg=parser.parse_args()
    from audit_pr42_repeat_atlas import NEW, pin
    pin(arg.source_tree,NEW)
    arg.work.mkdir()
    mesh,axis=source(arg.work)
    results={}
    for offset in (.125,.75):
        path=create_fixture(mesh,axis,arg.work,offset,("linear",))["linear"]
        cut_axis, cut_mm, colors = cut_from_cli(arg.source_tree,path)
        data=fixture_data(path,cut_axis,cut_mm,colors)
        result=check(*data)
        old=oracle(path)
        tol=next(r["linear_delta_to_nearest"] for r in old["samples"] if r["nearest_rgb"]==colors[result.get("side",0)].tolist())
        if offset < .5:
            assert result["status"]=="loss_witness"
            assert abs(result["delta_lower"]-tol)<1e-8
        else:
            assert result["status"]=="loss_witness" and result["patch_mm2"]<1e-4
            results["linear-interior-outside-seam-band"]=check(*data,seam_band_mm=1e-10)
            assert results["linear-interior-outside-seam-band"]["status"]=="bounded"
            uv,signed,xyz,tex,palette,factor=data
            top_face_seam = xyz[:,:,cut_axis].ravel()
            cut_on_seam = float(top_face_seam[np.argmin(abs(top_face_seam-cut_mm))])
            assert abs(cut_mm-cut_on_seam)<1e-5
            new_signed = xyz[:,:,cut_axis]-cut_on_seam
            data=(uv,new_signed,xyz,tex,palette,factor)
            results["linear-interior-exact-seam"]=check(*data)
            assert results["linear-interior-exact-seam"]["status"]=="bounded"
            assert results["linear-interior-exact-seam"]["max_rgb_upper"]==0
            assert check(*data,cap=1)["status"]=="unverified_budget"
            result["cli_cut_mm"]=cut_mm
            result["exact_source_seam_mm"]=cut_on_seam
        results[path.stem]=result
    results["limited"]=check(*data,cap=1)

    xyz = np.array([[[0,0,0],[1,0,0],[0,1,0]]])
    s = np.array([[1,1,1]])
    # Rank-one UV on the main diagonal: all triangle vertices are black;
    # interior samples blend the white opposite corners into gray.
    uv = np.array([[[.25,.25],[.75,.75],[.25,.25]]])
    white = [[255]*3,[0]*3]
    black = [[0]*3,[255]*3]
    tex = np.array([white,black])
    colors = np.array([[0,0,0],[0,0,0]])
    results["interior_peak"] = check(uv,s,xyz,tex,colors)
    assert results["interior_peak"]["status"]=="loss_witness"

    # Rank-one anti-correlation: independent per-channel bounds exceed 24
    # although every actual point is within 24 (two channels oppose).
    uv = np.array([[[.25,.25],[.75,.25],[.25,.25]]])
    tex = np.array([[[122,100,100],[100,122,100]]]*2)
    colors = np.array([[100,100,100],[100,100,100]])
    results["bound_without_witness"] = check(uv,s,xyz,tex,colors)
    assert results["bound_without_witness"]["status"]=="unverified_bound"
    t=np.linspace(0,1,10001)[:,None]
    dense=np.rint(encode((1-t)*decode(tex[0,0])+t*decode(tex[0,1])))
    results["bound_without_witness"]["dense_max_rgb"]=float(np.linalg.norm(dense-colors[1],axis=1).max())
    assert results["bound_without_witness"]["dense_max_rgb"]<=TOL

    # Physical cut traverses triangle. At an exact repeat boundary the
    # interpolation crosses between last and first texels.
    uv = np.array([[[0,.25],[0,.25],[0,.25]]])
    results["repeat_and_cut"] = check(uv,np.array([[-1,1,1]]),xyz,
                                      np.array([PALETTE,PALETTE]),PALETTE)
    assert results["repeat_and_cut"]["status"]=="loss_witness"
    with (arg.work/"result.json").open("x") as f:
        json.dump(results,f,indent=2,sort_keys=True)
        f.write("\n")
    print(json.dumps(results,sort_keys=True))


if __name__=="__main__":
    main()
