"""Paired default CLI impact audit of strict sampler handling on public assets."""

import argparse
from base64 import b64encode
from hashlib import file_digest
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

from audit_pr42_coalesced import payload_signatures
from audit_pr42_filter_scope import create_fixture, read_glb, source
from audit_pr42_repeat_atlas import pin


BASE = "63455db023b6141e12e7cc16efa9ad286c50b49c"
GUARD_LOCAL = "ec975d49df743b6ec5b958e4ac61569635365f2c"
GUARD_REMOTE = "2cd0783fd215400e8fcd8a3c0140e3af6f39bf4b"
TREES = ("fb865b16c3981c890f10122ecce0295786dea96b", "ddfd2112592c2c0179d2f3446aef28ce0b4c2481")


def apply(tree, path, output, repair):
    child = {**os.environ,"OPENBLAS_NUM_THREADS":"2","OMP_NUM_THREADS":"2","PYTHONPATH":str(tree/"src")}
    command = [sys.executable,"-m","colorsplit","split",str(path),"-o",str(output)]
    if repair:
        command.append("--repair")
    start = time.perf_counter()
    try:
        job = subprocess.run(command,env=child,capture_output=True,text=True,timeout=60)
    except subprocess.TimeoutExpired:
        return dict(status="timeout",zip_exists=output.is_file(),wall_s=60)
    raw = job.stdout if job.stdout.strip() else job.stderr
    try:
        report = json.loads(raw)
    except json.JSONDecodeError:
        # Keep the original program error kind, but no local paths or tracebacks
        # in published results. Unexpected output is visible, not a pass.
        return dict(status="non_json_output",exit=job.returncode,zip_exists=output.is_file(),
                    wall_s=round(time.perf_counter()-start,3))
    return dict(status=report.get("status"),reason=report.get("reason"),
                exit=job.returncode,zip_exists=output.is_file(),score=report.get("score"),
                filter_scope=report.get("base_color_filter"),warnings=report.get("warnings",[]),
                normalization=report.get("normalization_method"),
                shape_p95_mm=report.get("shape_p95_mm"),
                texture_probed="texture_probe" in report,
                wall_s=round(time.perf_counter()-start,3))


def paired(work, roots, path, case, repair=False):
    mode = "repair" if repair else "default"
    with path.open("rb") as f:
        digest=file_digest(f,"sha256").hexdigest()
    outputs = {k:work/f"{path.stem}-{mode}-{k}.zip" for k in roots}
    rows = {k:apply(v,path,outputs[k],repair) for k,v in roots.items()}
    old,new = rows["base"],rows["guard"]
    outcome = "same_outcome"
    hashes = None
    if old["zip_exists"] and new["zip_exists"]:
        before,after = (payload_signatures(outputs[k]) for k in ("base","guard"))
        assert before==after, path.name
        hashes=after
        outcome="same_payloads"
    elif old["zip_exists"]!=new["zip_exists"]:
        outcome="changed_export"
    elif (old.get("status"),old.get("reason"))!=(new.get("status"),new.get("reason")):
        outcome="changed_refusal"
    if new.get("filter_scope")=="unsupported":
        assert new["reason"]=="texture_sampling_unavailable" and not new["zip_exists"] and new["score"] is None
        assert any("nearest-only audit" in w for w in new["warnings"])
    if new.get("filter_scope")=="nearest_assumed":
        assert any("assumes nearest" in w for w in new["warnings"])
    result=dict(input=path.name,sha256=digest,source_kind=case,mode=mode,comparison=outcome,runs=rows,
                matching_payloads=hashes)
    print(json.dumps({k:v for k,v in result.items() if k!="matching_payloads"}),flush=True)
    return result


def pack_gltf(glb,output):
    document,chunk = read_glb(glb.read_bytes())
    length,typ = struct.unpack_from("<I4s",chunk)
    assert length==len(chunk)-8 and typ==b"BIN\0" and len(document["buffers"])==1
    document["buffers"][0]["uri"] = "data:application/octet-stream;base64,"+b64encode(chunk[8:]).decode()
    output.write_text(json.dumps(document,separators=(",",":")),encoding="utf-8")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base",type=Path,required=True)
    parser.add_argument("--guard",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--repair-asset",action="append",type=Path,default=[])
    parser.add_argument("assets",type=Path,nargs="+")
    args = parser.parse_args()
    args.work.mkdir()
    roots={"base":args.base.resolve(),"guard":args.guard.resolve()}
    trees = pin(roots["base"],BASE),pin(roots["guard"],GUARD_LOCAL)
    assert trees==TREES
    mesh,axis = source(args.work)
    controls=create_fixture(mesh,axis,args.work,.125,("nearest","linear","omitted"))
    ext = pack_gltf(controls["linear"],args.work/"linear-embedded.gltf")
    # Keep one untextured control so a change in general exporting does not
    # masquerade as an effect of reading sampler metadata.
    synthetic=[args.work/"control__stacked-two.glb",*controls.values(),ext]
    report = dict(commits={"base":BASE,"guard":GUARD_REMOTE},trees=trees,cases=[])
    for files,kind,repair in ((synthetic,"generated",False),(args.assets,"public",False),
                              (args.repair_asset,"public",True)):
        for path in files:
            r=paired(args.work,roots,path,kind,repair)
            report["cases"].append(r)
    (args.work/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
