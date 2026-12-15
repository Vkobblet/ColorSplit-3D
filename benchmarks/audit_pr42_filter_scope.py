"""Reproduce glTF nearest/linear scope with independent raw-byte sampling."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from audit_pr42_coalesced import payload_signatures
from audit_pr42_repeat_atlas import NEW, OLD, pin, source


PALETTE = np.array([[62,102,220],[248,61,72]],dtype=np.uint8)
BETA_PUBLIC = "7f5e0d3c3dcfc8162bcc8700baa0dea28499110f"
BETA_LOCAL = "1761176f2df42431011613f45cd589df0fbbc9c9"
BETA_TREE = "1229b7605653e2ba61ec97bb41d6e5993b22c08f"
FIL = {"nearest":9728,"linear":9729,"mipmapped":9987}


def read_glb(raw):
    magic,version,total,length,typ = struct.unpack_from("<4sIII4s",raw)
    assert (magic,version,total,typ)==(b"glTF",2,len(raw),b"JSON")
    return json.loads(raw[20:20+length]),raw[20+length:]


def write_glb(path, document, other):
    js = json.dumps(document,separators=(",",":")).encode()
    js += b" " * (-len(js)%4)
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,20+len(js)+len(other),len(js),b"JSON")+js+other)


def geometry(mesh,axis,offset,dimension):
    xyz = mesh.triangles.reshape(-1,3)
    g = trimesh.Trimesh(xyz,np.arange(len(xyz)).reshape(-1,3),process=False)
    lower = mesh.triangles_center[:,axis]<mesh.bounds[:,axis].mean()
    u = .5+np.where(lower,-offset,offset)/dimension
    uv = np.stack((np.repeat(u,3),np.tile([.25,.25,.75],len(u))),axis=1)
    tex = np.empty((dimension,dimension,3),dtype=np.uint8)
    tex[:,:dimension//2],tex[:,dimension//2:] = PALETTE
    g.visual = TextureVisuals(uv=uv,material=PBRMaterial(baseColorTexture=Image.fromarray(tex)))
    return read_glb(trimesh.Scene(g).export(file_type="glb"))


def create_fixture(mesh,axis,work,offset,modes):
    document,other = geometry(mesh,axis,offset,32)
    paths = {}
    for mode in modes:
        d = json.loads(json.dumps(document))
        if mode=="omitted":
            d.pop("samplers",None)
            for t in d["textures"]:
                t.pop("sampler",None)
        else:
            filter_name = "nearest" if mode=="nearest-extra-linear" else mode
            d["samplers"] = [dict(wrapS=10497,wrapT=10497,
                                  minFilter=FIL[filter_name],magFilter=9729 if mode=="mipmapped" else FIL[filter_name])]
            for t in d["textures"]:
                t["sampler"] = 0
            if mode=="nearest-extra-linear":
                d["samplers"].append(dict(wrapS=10497,wrapT=10497,minFilter=9729,magFilter=9729))
                d["textures"].append({**d["textures"][0],"sampler":1})
                d["materials"][0]["pbrMetallicRoughness"]["metallicRoughnessTexture"] = {
                    "index":len(d["textures"])-1}
        path = work/f"{mode}-{'edge' if offset<.5 else 'interior'}.glb"
        write_glb(path,d,other)
        paths[mode] = path
    # Geometric/texture binary bytes remain identical within each configuration.
    assert len({sha256(read_glb(p.read_bytes())[1]).hexdigest() for p in paths.values()})==1
    return paths


def oracle(path):
    d,b = read_glb(path.read_bytes())
    size,chunk = struct.unpack_from("<I4s",b)
    assert (size,chunk)==(len(b)-8,b"BIN\0")
    binbytes = b[8:]
    assert len(d["meshes"])==1 and len(d["meshes"][0]["primitives"])==1
    p = d["meshes"][0]["primitives"][0]
    assert "COLOR_0" not in p["attributes"]
    material = d["materials"][p["material"]]["pbrMetallicRoughness"]
    assert material.get("baseColorFactor",[1.]*4)==[1.]*4
    ref = material["baseColorTexture"]
    assert ref.get("texCoord",0)==0 and not ref.get("extensions")
    tex = d["textures"][ref["index"]]
    image = d["images"][tex["source"]]

    def view(index):
        v=d["bufferViews"][index]
        assert v["buffer"]==0
        start=v.get("byteOffset",0)
        return memoryview(binbytes)[start:start+v["byteLength"]]

    rgb = np.asarray(Image.open(BytesIO(view(image["bufferView"]))).convert("RGB"))
    assert np.all(rgb==rgb[[0],:])  # V does not change this stripe fixture.
    a = d["accessors"][p["attributes"]["TEXCOORD_0"]]
    assert (a["componentType"],a["type"])==(5126,"VEC2")
    v = d["bufferViews"][a["bufferView"]]
    uv = {struct.unpack_from("<ff",view(a["bufferView"]),a.get("byteOffset",0)+i*v.get("byteStride",8))[0]
          for i in range(a["count"])}
    width = rgb.shape[1]

    def decode(s):
        x=np.asarray(s)/255.
        return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)

    def encode(l):
        x=np.where(l<=.0031308,12.92*l,1.055*l**(1/2.4)-.055)
        return np.rint(255*x).astype(int)

    samples = []
    for u in sorted(uv):
        nearest = rgb[0,int(np.floor(u*width))%width].astype(int)
        x = u*width-.5
        col = int(np.floor(x))
        frac = x-col
        a,b = rgb[0,[col%width,(col+1)%width]]
        linear = encode((1-frac)*decode(a)+frac*decode(b))
        byte_lerp = np.rint((1-frac)*a+frac*b).astype(int)
        samples.append(dict(u=u,nearest_rgb=nearest.tolist(),linear_light_rgb=linear.tolist(),
                            byte_lerp_rgb=byte_lerp.tolist(),
                            linear_delta_to_nearest=float(np.linalg.norm(linear-nearest)),
                            byte_lerp_delta=float(np.linalg.norm(byte_lerp-nearest)),
                            linear_min_delta_to_output=float(np.linalg.norm(PALETTE.astype(float)-linear,axis=1).min())))
    assert len(samples)==2 and {tuple(s["nearest_rgb"]) for s in samples}=={tuple(x) for x in PALETTE}
    sampler = d["samplers"][tex["sampler"]] if "sampler" in tex else None
    return dict(binary_chunk_sha256=sha256(binbytes).hexdigest(),
                sampler=sampler,texture_pixels=list(rgb.shape[:2]),samples=samples)


def scope_worker(asset, output):
    """Apply a conspicuous explicit-filter refusal using the existing gate."""
    import runpy
    from colorsplit import io
    d,_ = read_glb(Path(asset).read_bytes())
    original = io.load_model

    def checked(*args, **kwargs):
        m = original(*args,**kwargs)
        filter_pairs = []
        for mat in d["materials"]:
            ref = mat.get("pbrMetallicRoughness",{}).get("baseColorTexture")
            if ref is None:
                continue
            t = d["textures"][ref["index"]]
            s = d["samplers"][t["sampler"]] if "sampler" in t else {}
            filter_pairs.append((s.get("minFilter"),s.get("magFilter")))
        if any(f is not None and f!=9728 for pair in filter_pairs for f in pair):
            m.unchecked_texture = True
            m.texture_spans = []
            m.warnings.append("QA policy: explicit non-nearest base-color filter cannot be verified.")
        elif any(None in pair for pair in filter_pairs):
            m.warnings.append("QA policy: missing base-color filter metadata; result assumes nearest.")
        return m

    io.load_model = checked
    sys.argv = ["colorsplit","split",asset,"-o",output]
    runpy.run_module("colorsplit",run_name="__main__",alter_sys=True)


def run_cli(tree, asset, output, *, scoped=False):
    import os
    env = {**os.environ,"OPENBLAS_NUM_THREADS":"2","OMP_NUM_THREADS":"2","PYTHONPATH":str(tree/"src")}
    command = ([sys.executable,__file__,"--scope-worker",str(asset),str(output)] if scoped else
               [sys.executable,"-m","colorsplit","split",str(asset),"-o",str(output)])
    run = subprocess.run(command,env=env,capture_output=True,text=True,timeout=60)
    d = json.loads(run.stdout if run.stdout.strip() else run.stderr)
    ans = dict(exit=run.returncode,status=d["status"],reason=d.get("reason"),
               score=d.get("score"),warnings=d.get("warnings",[]),texture_probe=d.get("texture_probe"),
               zip_exists=output.is_file())
    if not output.is_file():
        return ans
    with zipfile.ZipFile(output) as package:
        assert package.testzip() is None
        with zipfile.ZipFile(BytesIO(package.read("assembly.3mf"))) as assembly:
            root = ET.fromstring(assembly.read("3D/3dmodel.model"))
            ans["output_material_rgb"] = sorted(e.get("displaycolor") for e in root.findall(".//{*}base"))
        ans["bundle_warnings"] = json.loads(package.read("report.json")).get("warnings",[])
    ans["payloads"] = payload_signatures(output)
    return ans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new",type=Path,required=True)
    parser.add_argument("--old",type=Path,required=True)
    parser.add_argument("--beta-tree",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    args = parser.parse_args()
    args.work.mkdir()
    roots = {"pr42_footprints":args.new.resolve(),"pr42_seven_probe":args.old.resolve(),
             "released_beta_source":args.beta_tree.resolve()}
    trees = {k:pin(v,{"pr42_footprints":NEW,"pr42_seven_probe":OLD,"released_beta_source":BETA_LOCAL}[k])
             for k,v in roots.items()}
    assert trees["released_beta_source"]==BETA_TREE
    mesh,axis = source(args.work)
    variants = create_fixture(mesh,axis,args.work,.125,("nearest","linear","mipmapped","omitted","nearest-extra-linear"))
    variants = {f"{k}-edge":p for k,p in variants.items()}
    variants["linear-interior"] = create_fixture(mesh,axis,args.work,.75,("linear",))["linear"]
    data = dict(trees=trees, commits={"pr42_footprints":NEW,"pr42_seven_probe":OLD,
                                     "released_beta_source":BETA_PUBLIC}, cases=[])
    for label,asset in variants.items():
        ref = oracle(asset)
        dims = [s["linear_min_delta_to_output"] for s in ref["samples"]]
        assert all(x>24 for x in dims) if label.endswith("-edge") else all(x==0 for x in dims)
        use = roots if label in ("nearest-edge","linear-edge") else {"pr42_footprints":roots["pr42_footprints"]}
        observed = {k:run_cli(v,asset,args.work/f"{label}-{k}.zip") for k,v in use.items()}
        for run in observed.values():
            if run["zip_exists"]:
                assert run["output_material_rgb"]==["#3E66DC","#F83D48"]
        observed["pr42_scope_guard_qa"] = run_cli(roots["pr42_footprints"],asset,
                                                 args.work/f"{label}-scope.zip",scoped=True)
        guarded = observed["pr42_scope_guard_qa"]
        if label.startswith(("linear","mipmapped")):
            assert guarded["reason"]=="texture_sampling_unavailable" and not guarded["zip_exists"]
            assert any("cannot be verified" in w for w in guarded["warnings"])
        elif label.startswith("nearest"):
            assert guarded["status"]=="accepted"
            assert guarded["payloads"]==observed["pr42_footprints"]["payloads"]
        else:
            assert any("assumes nearest" in w for w in guarded["warnings"])
        row = dict(case=label,input_sha256=sha256(asset.read_bytes()).hexdigest(),oracle=ref,runs=observed)
        data["cases"].append(row)
        print(json.dumps({**row,"runs":{k:{i:j for i,j in v.items() if i!="payloads"}
                           for k,v in observed.items()}}),flush=True)
    (args.work/"report.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--scope-worker":
        scope_worker(*sys.argv[2:])
    else:
        main()
