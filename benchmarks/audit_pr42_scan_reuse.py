"""Profile/replay only completed PR 42 footprint streams. QA code, not product code."""

import argparse
import atexit
from functools import wraps
from hashlib import file_digest
import json
from pathlib import Path
import resource
import runpy
import statistics
import struct
import subprocess
import sys
import time

from audit_pr42_coalesced import payload_signatures
from audit_pr42_repeat_atlas import NEW, PATCH, fixture, pin, source
from pr42_extrema import Extrema, GroupLimit


def worker(mode, asset, output, profile):
    from colorsplit import engine, io, texture_samples as ts

    native = ts._footprints
    if mode in ("native-cap","extrema-native-cap"):
        raw = native

        def capped(model, source_model):
            # Fault injection models a partial native footprint scan.
            for index,record in enumerate(raw(model,source_model)):
                if index == 40:
                    raise ts.TextureAuditUnavailable("texel_budget")
                yield record
        native = capped
    cut_stages = {}
    footprints = []
    stage = ""
    saved = None
    limit = {"baseline":0, "reuse":8*1024*1024, "low-cap":32*1024,
             "extrema":0, "low-groups":0, "native-cap":0, "extrema-native-cap":0}[mode]
    group_limit = {"extrema":4096,"low-groups":4,"extrema-native-cap":4096}.get(mode,0)
    snapshot = None
    original_audit = ts.audit_print_texture

    def count_bytes(record):
        face, polygon, color, texel = record
        # The PR yields owned NumPy outputs; count object sizes, list allowance,
        # and conservatively include even shared small integers.
        return (sys.getsizeof(record)+sys.getsizeof(face)+sys.getsizeof(polygon)
                +sys.getsizeof(color)+sys.getsizeof(texel)+sum(map(sys.getsizeof,texel))+16)

    def scan(model, source_model):
        nonlocal saved,snapshot
        replay = (stage == "paint_audit" and saved is not None
                  and saved[0] is model and saved[1] is source_model)
        records = iter(saved[2]) if replay else iter(native(model,source_model))
        buffer = [] if stage=="boundary_search" and limit else None
        ext = Extrema(group_limit) if stage=="boundary_search" and group_limit else None
        captured = 0
        count = 0
        over_budget = False
        state = "not_exhausted"
        t0 = time.perf_counter()
        try:
            for record in records:
                count += 1
                if buffer is not None:
                    new_size = captured+count_bytes(record)
                    if new_size <= limit:
                        captured = new_size
                        buffer.append(record)
                    else:
                        buffer = None
                        captured = 0
                        over_budget = True
                if ext is not None:
                    try:
                        ext.append(record)
                    except GroupLimit:
                        ext = None
                        over_budget = True
                yield record
            state = "complete"
            if ext is not None:
                snapshot = (model,source_model,ext)
            if buffer is not None:
                saved = (model,source_model,buffer)
        except ts.TextureAuditUnavailable as e:
            state = str(e)
            raise
        finally:
            # Partial scans and native budget exceptions cannot seed the cache.
            if hasattr(records,"close"):
                records.close()
            footprints.append(dict(stage=stage,state=state,emitted=count,
                                   replay=bool(replay),buffer_overflow=over_budget,
                                   cached_bytes=captured if state=="complete" else 0,
                                   cached_groups=len(ext.groups) if ext is not None and state=="complete" else 0,
                                   seconds=round(time.perf_counter()-t0,5)))

    def audit(model, source_model, axis, cut, colors):
        if snapshot is None or snapshot[0] is not model or snapshot[1] is not source_model:
            return original_audit(model,source_model,axis,cut,colors)
        t0 = time.perf_counter()
        summary = snapshot[2]
        result = summary.evaluate(source_model,axis,cut,colors)
        footprints.append(dict(stage=stage,state="summary",emitted=0,replay=True,
                               cached_groups=len(summary.groups), buffer_overflow=False,
                               cached_bytes=0,seconds=round(time.perf_counter()-t0,5)))
        return result

    def measure(f, name):
        @wraps(f)
        def timed(*args, **kwargs):
            nonlocal stage
            prev = stage
            stage = name
            start = time.perf_counter()
            try:
                return f(*args,**kwargs)
            finally:
                cut_stages[name] = round(time.perf_counter()-start,5)
                stage = prev
        return timed

    ts._footprints = scan
    ts.texture_boundary_planes = measure(ts.texture_boundary_planes,"boundary_search")
    ts.audit_print_texture = measure(audit,"paint_audit")
    io.load_model = measure(io.load_model,"load")
    engine._prepared = measure(engine._prepared,"prepare_shape")
    engine._fit = measure(engine._fit,"choose_and_validate_cut")
    atexit.register(lambda: Path(profile).write_text(json.dumps(dict(stages=cut_stages,
                    scans=footprints, rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    cache_limit_bytes=limit,group_limit=group_limit)),encoding="utf-8"))
    sys.argv = ["colorsplit","split",asset,"-o",output]
    runpy.run_module("colorsplit",run_name="__main__",alter_sys=True)


def attempt(work, label, asset, mode, rep, *, timeout=60):
    stem = f"{label}_{mode}_{rep}"
    output = work/f"{stem}.zip"
    profile = work/f"{stem}.json"
    start = time.perf_counter()
    command = [sys.executable,__file__,"--worker",mode,str(asset),str(output),str(profile)]
    try:
        job = subprocess.run(command,capture_output=True,timeout=timeout,text=True)
    except subprocess.TimeoutExpired:
        if timeout==60:
            raise
        return dict(mode=mode,rep=rep,status="timeout",wall_s=timeout,zip_exists=output.is_file())
    t = round(time.perf_counter()-start,3)
    raw = json.loads(job.stdout if job.stdout.strip() else job.stderr)
    sig = payload_signatures(output) if output.is_file() else None
    return dict(mode=mode,rep=rep,wall_s=t,exit=job.returncode,status=raw["status"],
                reason=raw.get("reason"),score=raw.get("score"),
                probe=raw.get("texture_probe"),payloads=sig,**json.loads(profile.read_text()))


def summary(rows):
    by_mode = {}
    for mode in sorted({r["mode"] for r in rows}):
        matched = [r for r in rows if r["mode"]==mode]
        by_mode[mode] = dict(n=len(matched),
            median_wall_s=statistics.median(r["wall_s"] for r in matched),
            worst_wall_s=max(r["wall_s"] for r in matched),
            max_rss_kib=max(r["rss_kib"] for r in matched),
            replays=sum(any(s["replay"] for s in r["scans"]) for r in matched))
    return by_mode


def run_case(work, label, asset, modes, reps, check):
    with asset.open("rb") as f:
        sha = file_digest(f,"sha256").hexdigest()
    rows = []
    for rep in range(1,reps+1):
        for mode in (modes if rep%2 else modes[::-1]):
            r = attempt(work,label,asset,mode,rep)
            print(label,json.dumps({k:v for k,v in r.items() if k!="payloads"}),flush=True)
            rows.append(r)
    first = rows[0]
    for r in rows:
        for key in ("exit","status","reason","score","probe","payloads"):
            assert r[key]==first[key],(label,key)
        check(r)
    signatures = first["payloads"]
    for r in rows:
        del r["payloads"]
    return dict(case=label,input_sha256=sha,inputs=rows,summary=summary(rows),
                matched_payloads=signatures)


def run_filter_scope(work, path):
    with path.open("rb") as f:
        header = f.read(20)
        document = json.loads(f.read(struct.unpack_from("<I",header,12)[0]))
    samplers = document.get("samplers",[])
    assert samplers and any(s.get("magFilter")!=9728 or s.get("minFilter")!=9728 for s in samplers)

    def verify(r):
        # This fixture is scope evidence, not a nearest-sampling positive.
        assert "prepare_shape" in r["stages"]
        assert r["reason"] != "single_volume_required"
        assert not r["payloads"]
    result = run_case(work,path.stem,path,["baseline","reuse"],1,verify)
    result["samplers"] = samplers
    return result


def run_wide_control(work, mesh, axis):
    a = work/"repeat-64-clean.glb"
    fixture(mesh,axis,64,False,a)

    def verify(r):
        assert r["status"]=="accepted" and r["payloads"]
        assert [s["state"] for s in r["scans"]]==["complete","complete"]
        assert not any(s["replay"] or s["cached_bytes"] for s in r["scans"])
        assert r["scans"][0]["buffer_overflow"]==(r["mode"]=="reuse")
    return run_case(work,"wide-64",a,["baseline","reuse"],1,verify)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--cat",type=Path,required=True)
    parser.add_argument("--reps",type=int,default=3)
    parser.add_argument("--wide",action="store_true")
    parser.add_argument("--filter-scope",type=Path,action="append",default=[])
    args = parser.parse_args()
    args.work.mkdir()
    report = dict(pinned_commit=NEW,pinned_tree=pin(args.new,NEW),cases=[])
    mesh,axis = source(args.work)

    def clean(r):
        assert r["status"]=="accepted" and r["payloads"]
        assert [s["state"] for s in r["scans"]]==["complete","complete"]
        assert r["scans"][1]["replay"]==(r["mode"]=="reuse")
        if r["mode"]=="low-cap":
            assert r["scans"][0]["buffer_overflow"] and not r["scans"][0]["cached_bytes"]

    def marked(r):
        assert r["reason"]=="source_texture_color_lost" and not r["payloads"]
        assert r["probe"]["source_rgb"]==PATCH and r["probe"]["texel"]==list(target)
        assert [s["state"] for s in r["scans"]]==["not_exhausted","not_exhausted"]
        assert not any(s["replay"] or s["cached_bytes"] for s in r["scans"])

    def cat(r):
        assert r["reason"]=="single_volume_required" and not r["scans"] and not r["payloads"]

    a = args.work/"repeat-32-clean.glb"
    fixture(mesh,axis,32,False,a)
    b = args.work/"repeat-64-marked.glb"
    target = fixture(mesh,axis,64,True,b)
    for label, asset, modes, reps, check in [
        ("repeat-32",a,["baseline","reuse"],args.reps,clean),
        ("low-cap-32",a,["baseline","low-cap"],1,clean),
        ("repeat-64-marked",b,["baseline","reuse"],args.reps,marked),
        ("raw-CC0-cat",args.cat,["baseline","reuse"],1,cat),
    ]:
        report["cases"].append(run_case(args.work,label,asset,modes,reps,check))
        (args.work/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",
                                            encoding="utf-8")
    if args.wide:
        report["cases"].append(run_wide_control(args.work,mesh,axis))
    report["filter_scope_controls"] = [run_filter_scope(args.work,p) for p in args.filter_scope]
    (args.work/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",
                                        encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        worker(*sys.argv[2:])
    else:
        main()
