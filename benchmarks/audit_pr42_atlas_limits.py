"""QA-only paired tests for a rectangle-sweep footprint prototype."""

import argparse
from dataclasses import replace
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace
import zipfile

import numpy as np
from PIL import Image

from audit_pr42_coalesced import payload_signatures
from audit_pr42_repeat_atlas import NEW, fixture, pin, source
from pr42_coalesced_footprints import coalesced, coalesced_adaptive, rectangles


PATCH = np.array([249, 235, 50])
BODY = np.array([62, 102, 220])


def slivers():
    from colorsplit.texture_samples import _footprints, audit_print_texture
    atlas = np.tile(BODY, (4, 4, 1)).astype(np.uint8)
    atlas[:, -1] = PATCH
    source = SimpleNamespace(triangles=np.eye(3)[None], face_normals=np.ones((1, 3)))
    results = []
    for delta in [4e-8, 5e-8, 6e-8, 7e-8, 8e-8, 9e-8, 1e-7, 1.1e-7, 2e-7]:
        span = SimpleNamespace(start=0,
                               uv_at_corners=np.array([[[-delta, .5], [.5, .1], [.5, .9]]]),
                               vertex_at_corners=None, image=Image.fromarray(atlas),
                               factor=np.ones(3))
        data = SimpleNamespace(texture_spans=[span])
        ret = {}
        import colorsplit.texture_samples as ts
        for label, fn in (("cell", _footprints), ("rect", coalesced), ("adaptive", coalesced_adaptive)):
            # Audit only: this face lies entirely on the side assigned BODY.
            ts._footprints = fn
            try:
                ret[label] = audit_print_texture(data, source, 0, -.5, np.array([BODY, BODY]))
            finally:
                ts._footprints = _footprints
        a = .5*(delta/(delta+.5))**2
        # The glTF UV sliver splits symmetrically at V=.5 into two texels.
        assert ("source_rgb" in ret["cell"]) == (a/2 > 5e-15)
        assert ("source_rgb" in ret["rect"]) == (a > 5e-15)
        assert ("source_rgb" in ret["adaptive"]) == (a > 5e-15)
        results.append({"delta_uv": delta, "exact_bary_area": a, "probes": ret})
    return results


def per_color(records):
    out = {}
    for face, polygon, color, _ in records:
        # Project onto the triangle fan relative to the first point, not the global origin.
        area = np.linalg.norm(np.cross(polygon[1:-1]-polygon[0], polygon[2:]-polygon[0]),axis=1).sum()/2
        entry = out.setdefault((face,tuple(color)), [0., polygon[0].copy(), polygon[0].copy()])
        entry[0] += area
        entry[1] = np.minimum(entry[1],polygon.min(axis=0))
        entry[2] = np.maximum(entry[2],polygon.max(axis=0))
    return out


def inspect(path):
    from colorsplit.io import load_model
    from colorsplit.texture_samples import _footprints

    m = load_model(path)
    spans = []
    cases = []
    for span in m.texture_spans:
        image = np.asarray(span.image.convert("RGB"))
        h,w = image.shape[:2]
        rects = rectangles(image) if h*w <= 262_144 else None
        row = dict(face_count=span.end-span.start, texels=h*w, size=[w,h],
                   rectangle_count=None if rects is None else len(rects))
        grid = np.floor(span.uv_at_corners * [w,h])
        costs = np.prod(grid.max(axis=1)-grid.min(axis=1)+1, axis=1)
        row["bbox_cells"] = int(costs.sum())
        if rects is not None:
            tile = np.floor(span.uv_at_corners)
            row["tile_rectangle_upper_bound"] = int(
                len(rects)*np.prod(tile.max(axis=1)-tile.min(axis=1)+1,axis=1).sum())
        if span.vertex_at_corners is not None:
            row["sample_status"] = "interpolated_vertex_color"
            spans.append(row)
            continue
        eligible = np.flatnonzero(costs <= 4000)
        if not len(eligible):
            row["sample_status"] = "no_face_under_4000_cells"
            spans.append(row)
            continue
        ix = eligible[np.linspace(0,len(eligible)-1, min(4,len(eligible)),dtype=int)]
        for index in ix:
            f = span.start+int(index)
            cases.append(replace(span,start=f,end=f+1,uv_at_corners=span.uv_at_corners[index:index+1]))
        row["sample_status"] = "bounded_face_subset"
        row["sampled_faces"] = [span.start+int(i) for i in ix]
        spans.append(row)
    subset = SimpleNamespace(texture_spans=cases)
    result = dict(total_faces=len(m.mesh.faces),unaudited_texture=m.unchecked_texture,spans=spans,
                  selected_faces=len(cases), paired={})

    samples = {}
    for name, iterator in (("cell", _footprints),("rect", coalesced)):
        start = time.perf_counter()
        recs = list(iterator(subset,m.mesh))
        samples[name] = per_color(recs)
        result["paired"][name] = dict(seconds=round(time.perf_counter()-start,4),
                                      footprint_count=len(recs), face_color_count=len(samples[name]))
    a,b = (samples[k] for k in ("cell","rect"))
    same = set(a) == set(b)
    result["same_face_color_keys"] = same
    common = set(a)&set(b)
    result["max_area_delta_mm2"] = max((abs(a[k][0]-b[k][0]) for k in common),default=None)
    result["max_limits_delta_mm"] = max((float(np.max(np.abs(np.array(a[k][1:])-np.array(b[k][1:]))))
                                         for k in common),default=None)
    total_cost = sum(row["bbox_cells"] for row in spans)
    if 0 < total_cost <= 20_000:
        result["full_scan"] = {name: fingerprint_scan(m, fn) for name, fn in [
            ("cell", _footprints), ("rect", coalesced), ("adaptive", coalesced_adaptive)]}
    return result


def fingerprint_scan(model, fn):
    from hashlib import sha256
    from colorsplit.texture_samples import TextureAuditUnavailable
    h = sha256()
    t0 = time.perf_counter()
    count = 0
    reason = None
    try:
        for face, polygon, color, texel in fn(model,model.mesh):
            h.update(np.asarray([face,len(polygon),*color,*texel],dtype="<i8").tobytes())
            h.update(np.asarray(polygon,dtype="<f8").tobytes())
            count += 1
    except TextureAuditUnavailable as e:
        reason = str(e)
    return dict(footprints=count,sha256=h.hexdigest(),unavailable=reason,
                seconds=round(time.perf_counter()-t0,4))


def production(mode, model_path, output):
    if mode != "cell":
        import colorsplit.texture_samples as tex
        tex._footprints = {"rect": coalesced, "adaptive": coalesced_adaptive}[mode]
    sys.argv = ["colorsplit","split",model_path,"-o",output]
    runpy.run_module("colorsplit", run_name="__main__", alter_sys=True)


def attempt(work, path, mode, budget):
    out = work/(path.stem + "-" + mode + ".zip")
    cmd = [sys.executable,__file__,"--worker",mode,str(path),str(out)]
    t0 = time.perf_counter()
    try:
        job = subprocess.run(cmd,capture_output=True,text=True,timeout=budget)
    except subprocess.TimeoutExpired:
        return dict(status="timeout",zip_exists=out.exists(),timeout_s=budget)
    t = round(time.perf_counter()-t0,3)
    raw = job.stdout if job.stdout.strip() else job.stderr
    try:
        d = json.loads(raw)
    except json.JSONDecodeError:
        return dict(exit=job.returncode,status="unexpected_output",message=raw[:300],zip_exists=out.exists(),seconds=t)
    if out.exists():
        with zipfile.ZipFile(out) as z:
            assert z.testzip() is None
    return dict(exit=job.returncode,status=d.get("status"),reason=d.get("reason"),
                texture_probed="texture_probe" in d, texture_planes_called="texture_boundary_candidates" in d,
                probe=d.get("texture_probe"),score=d.get("score"),zip_exists=out.exists(),seconds=t)



def marked_control(work, timeout):
    mesh,axis = source(work)
    input_path = work/"hybrid-control-64-marked.glb"
    selected = fixture(mesh,axis,64,True,input_path)
    runs = {k:attempt(work,input_path,k,timeout) for k in ("rect","adaptive")}
    for r in runs.values():
        assert r["reason"]=="source_texture_color_lost" and not r["zip_exists"]
        assert r["probe"]["source_rgb"]==PATCH.tolist() and r["probe"]["texel"]==list(selected)
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--timeout",type=float,default=25)
    parser.add_argument("assets",type=Path,nargs="+")
    args = parser.parse_args()
    args.work.mkdir()
    d = dict(pinned_commit=NEW,pinned_tree=pin(args.new,NEW),slivers=slivers(),inputs=[])
    print(json.dumps(d),flush=True)
    mesh, axis = source(args.work)
    test_glb = args.work/"hybrid-control-128.glb"
    fixture(mesh,axis,128,False,test_glb)
    d["adaptive_control"] = {k:attempt(args.work,test_glb,k,args.timeout) for k in ("rect","adaptive")}
    assert all(r["status"]=="accepted" and r["zip_exists"] for r in d["adaptive_control"].values())
    assert payload_signatures(args.work/"hybrid-control-128-rect.zip")==payload_signatures(
        args.work/"hybrid-control-128-adaptive.zip")
    d["adaptive_marked_control"] = marked_control(args.work,args.timeout)
    for path in args.assets:
        with path.open("rb") as f:
            sha = file_digest(f,"sha256").hexdigest()
        entry = dict(input=path.name,sha256=sha,iterator=inspect(path),
                     cli={k:attempt(args.work,path,k,args.timeout) for k in ("cell","rect")})
        d["inputs"].append(entry)
        print(json.dumps(entry),flush=True)
    (args.work/"report.json").write_text(json.dumps(d,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        production(*sys.argv[2:])
    else:
        main()
