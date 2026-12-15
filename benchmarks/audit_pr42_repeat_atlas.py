"""Independent matched CLI test: hidden texels and texture-budget scaling."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import time
import zipfile

import numpy as np
from PIL import Image
import trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

HERE = Path(__file__).resolve().parent
OLD = "be3a8d3147ad0cbaab908be66316fae0c4547b90"
NEW = "2fa71f405bcfc213de0d4e01d859d5eb378e8852"
PATCH = [249, 235, 50]
SIZES = (32, 64, 96, 128, 256)


def source(root):
    controls = runpy.run_path(str(HERE / "controls.py"))
    controls["generate"](root)
    scene = trimesh.load_scene(root / "control__stacked-two.glb", process=False)
    mesh = scene.to_mesh()
    # Generator is Z-up in print coordinates; glTF loads Y-up. Use its
    # height axis directly and do not call either release's loader here.
    along = np.argmax(mesh.extents)
    return mesh, along


def nearest_cell(uv, n):
    return tuple((np.floor(np.asarray(uv)*n).astype(int) % n).tolist())


def fixture(mesh, axis, n, marked, path, *, rgb_jitter=0):
    xyz = mesh.triangles.reshape(-1,3)
    body = trimesh.Trimesh(xyz,np.arange(len(xyz)).reshape(-1,3),process=False)
    lower = mesh.triangles_center[:,axis] < mesh.bounds[:,axis].mean()
    uv = np.tile([[.44,-.34],[.04,.41],[.26,1.18]], (len(mesh.faces),1)).reshape(-1,3,2)
    uv[lower,:,0] -= 1.
    uv[~lower,:,0] += 1.5
    pixels = np.empty((n,n,3),dtype=np.uint8)
    pixels[:,:n//2],pixels[:,n//2:] = [62,102,220],[248,61,72]
    if rgb_jitter:
        # Keep high-entropy colors within the 24-byte acceptance tolerance.
        noise = np.random.default_rng(20261215).integers(
            -rgb_jitter,rgb_jitter+1,pixels.shape,dtype=np.int16)
        pixels = np.clip(pixels.astype(np.int16)+noise,0,255).astype(np.uint8)
    old = [[1/3]*3]
    for w in (.5,.75):
        old.extend(np.roll([w,(1-w)/2,(1-w)/2],k) for k in range(3))
    avoided = {nearest_cell(np.asarray(b) @ t,n) for b in old for t in uv}
    points = [[i/25,j/25,1-(i+j)/25] for i in range(3,19) for j in range(3,20-i)]
    candidates = [b for b in points if np.min(np.abs((np.asarray(b) @ uv[lower][0]*n) % 1.-.5))<.2]
    selected = next((nearest_cell(np.asarray(b) @ uv[lower][0],n) for b in candidates
                     if nearest_cell(np.asarray(b) @ uv[lower][0],n) not in avoided),None)
    if marked:
        if selected is None:
            raise ValueError("No independent marked texel")
        x,y = selected
        pixels[n-1-y,x] = PATCH
    body.visual = TextureVisuals(uv=uv.reshape(-1,2),material=PBRMaterial(baseColorTexture=Image.fromarray(pixels)))
    b = trimesh.Scene(body).export(file_type="glb")
    # Explicit repeat + nearest removes any glTF filter assumption.
    count = struct.unpack_from("<I",b,12)[0]
    doc = json.loads(b[20:20+count])
    doc["samplers"] = [dict(wrapS=10497,wrapT=10497,minFilter=9728,magFilter=9728)]
    for texture in doc["textures"]:
        texture["sampler"] = 0
    j = json.dumps(doc,separators=(",",":")).encode()
    j += b" " * (-len(j)%4)
    remaining = b[20+count:]
    path.write_bytes(b"glTF"+struct.pack("<II",2,20+len(j)+len(remaining))
                     +struct.pack("<I",len(j))+b"JSON"+j+remaining)
    return selected if marked else None


def pin(path, expected):
    git = ["git","-C",str(path)]
    sha = subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip()
    if sha!=expected or subprocess.check_output([*git,"status","--porcelain"]):
        raise ValueError("Comparison requires exact clean commits")
    return subprocess.check_output([*git,"rev-parse","HEAD^{tree}"],text=True).strip()


def cli(path, work, case, label, *, coalesced=False):
    output = work/f"{case}-{label}.zip"
    stamp = work/f"{case}-{label}.time"
    env = {**os.environ,"PYTHONPATH":str(path/"src"),"OPENBLAS_NUM_THREADS":"2","OMP_NUM_THREADS":"2"}
    worker = ("import atexit,resource,runpy,sys; from pathlib import Path; "
              "path=Path(sys.argv.pop(1)); atexit.register(lambda: "
              "path.write_text(str(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))); "
              "runpy.run_module('colorsplit',run_name='__main__',alter_sys=True)")
    if coalesced:
        env["PYTHONPATH"] += os.pathsep + str(HERE)
        worker = ("from colorsplit import texture_samples; "
                  "from pr42_coalesced_footprints import coalesced; "
                  "texture_samples._footprints=coalesced; " + worker)
    command = [sys.executable,"-c",worker,str(stamp),"split",str(work/f"{case}.glb"),"-o",str(output)]
    start = time.perf_counter()
    try:
        job = subprocess.run(command,env=env,capture_output=True,text=True,timeout=60)
    except subprocess.TimeoutExpired:
        return dict(status="timeout",zip_exists=output.exists())
    wall = round(time.perf_counter()-start,3)
    rss = int(stamp.read_text())
    report = json.loads(job.stdout if job.stdout.strip() else job.stderr)
    members = []
    if output.exists():
        with zipfile.ZipFile(output) as bundle:
            if bundle.testzip() is not None:
                raise ValueError("Broken exported ZIP")
            members = sorted(bundle.namelist())
    return dict(exit=job.returncode,status=report["status"],reason=report.get("reason"),
                score=report.get("score"),probe=report.get("texture_probe"),wall_s=wall,
                peak_RSS_KiB=rss,zip_exists=output.exists(),zip_entries=members)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old",type=Path,required=True)
    parser.add_argument("--new",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    args = parser.parse_args()
    args.work.mkdir()
    roots = {"old":args.old.resolve(),"new":args.new.resolve()}
    trees = {k:pin(v,{"old":OLD,"new":NEW}[k]) for k,v in roots.items()}
    mesh,axis = source(args.work)
    results = []
    for n,marked in [(n,False) for n in SIZES]+[(64,True)]:
        case = f"repeat-{n}-{'marked' if marked else 'clean'}"
        path = args.work/f"{case}.glb"
        texel = fixture(mesh,axis,n,marked,path)
        with path.open("rb") as stream:
            sha = file_digest(stream,"sha256").hexdigest()
        row = dict(case=case,input_sha256=sha,marked_texel_uv_row=texel,dimension=n,
                   runs={k:cli(v,args.work,case,k) for k,v in roots.items()})
        results.append(row)
        print(json.dumps(row,ensure_ascii=True),flush=True)
    (args.work/"report.json").write_text(json.dumps(dict(old=OLD,new=NEW,trees=trees,cases=results),
                                                          indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
