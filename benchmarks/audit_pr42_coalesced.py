"""Reproduce the QA-only rectangle sweep against a clean PR 42 worktree."""

import argparse
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

import numpy as np
from PIL import Image

from audit_pr42_repeat_atlas import NEW, PATCH, SIZES, cli, fixture, pin, source
from pr42_coalesced_footprints import _factor, coalesced


def differential():
    from colorsplit.texture_samples import TextureAuditUnavailable, _footprints, _has_area

    def summary(records, image, factor):
        by_color = {}
        for face, polygon, rgb, (x, y) in records:
            assert face == 0 and _has_area(polygon)
            np.testing.assert_array_equal(rgb, _factor(image[-1-y,x], factor))
            a, b = polygon[:, :2].T
            area = abs(a @ np.roll(b, 1) - b @ np.roll(a, 1))/2
            key = tuple(map(int, rgb))
            t = by_color.setdefault(key, [0., np.full(3,np.inf), np.full(3,-np.inf)])
            t[0] += area
            t[1] = np.minimum(t[1],polygon.min(axis=0))
            t[2] = np.maximum(t[2],polygon.max(axis=0))
        return by_color

    rng = np.random.default_rng(20261215)
    shape = SimpleNamespace(triangles=[np.eye(3)])
    checks = 0
    maps = [rng.uniform(-1.6,1.6,(3,2)) for _ in range(64)]
    maps.extend(np.array([[x,-.5],[x,1.5],[x,.25]]) for x in (-1.,-.5,0.,.5,1.))
    maps.extend(np.array([[-.75,y],[.5,y],[1.3,y]]) for y in (-1.,-.5,0.,.5,1.))
    maps.extend(np.tile([x,y],(3,1)) for x,y in [(-1.,1.),(.5,.5),(0.,0.)])
    for uv in maps:
        image = np.zeros((8, 10, 3),dtype=np.uint8)
        image[:, :5] = [70,160,20]
        image[:, 5:] = [160,10,200]
        image[1:4,3:8] = [220,90,150]
        image[5, 0] = PATCH
        factor = np.array([.89,.43,.75])
        span = SimpleNamespace(start=0, uv_at_corners=np.array([uv]),
                               vertex_at_corners=None, image=Image.fromarray(image), factor=factor)
        model = SimpleNamespace(texture_spans=[span])
        per_cells = list(_footprints(model,shape))
        merged = list(coalesced(model,shape))
        eligible = {(tuple(rgb),tuple(texel)) for _,_,rgb,texel in per_cells}
        assert all((tuple(rgb),tuple(texel)) in eligible for _,_,rgb,texel in merged)
        a = summary(per_cells,image,factor)
        b = summary(merged,image,factor)
        assert a.keys() == b.keys()
        np.testing.assert_allclose(sum(r[0] for r in b.values()),.5,rtol=0,atol=2e-13)
        for k in a:
            for x,y in zip(a[k],b[k],strict=True):
                np.testing.assert_allclose(x,y,rtol=0,atol=2e-13)
        checks += 1
    # Deliberately noisy atlas exercises fallback rather than merging unlike colors.
    image = rng.integers(0,256,(48,48,3),dtype=np.uint8)
    span.image = Image.fromarray(image)
    span.uv_at_corners = np.array([[[0.,0.],[1.,0.],[.5,1.]]])
    a = summary(_footprints(model,shape),image,factor)
    b = summary(coalesced(model,shape),image,factor)
    assert a.keys() == b.keys()
    for k in a:
        for x,y in zip(a[k],b[k],strict=True):
            np.testing.assert_array_equal(x,y)
    span.uv_at_corners *= 100_000
    for implementation in (_footprints,coalesced):
        try:
            next(implementation(model,shape))
        except TextureAuditUnavailable as e:
            assert str(e) == "texel_budget"
        else:
            raise AssertionError("excessive repeat budget did not stop scan")
    span.image = Image.fromarray(np.full((8,10,3),80,dtype=np.uint8))
    try:
        next(coalesced(model,shape))
    except TextureAuditUnavailable as e:
        assert str(e) == "texel_budget"
    else:
        raise AssertionError("excessive repeat budget did not stop rectangle iteration")
    return {"matched_maps":checks,"noisy_fallback_matches":True,"repeat_budget_refuses":True}



def payload_signatures(path):
    """Compare actual payload bytes, ignoring ZIP metadata and diagnostic counts."""
    with zipfile.ZipFile(path) as outer:
        result = {name: sha256(outer.read(name)).hexdigest() for name in sorted(outer.namelist())
                  if name not in ("report.json", "assembly.3mf")}
        with zipfile.ZipFile(BytesIO(outer.read("assembly.3mf"))) as assembly:
            result.update({"assembly.3mf/"+name: sha256(assembly.read(name)).hexdigest()
                           for name in sorted(assembly.namelist())})
    return result


def compare_completed(data, work):
    for row in data["cases"]:
        runs = row["runs"]
        original, candidate = runs["per_cell"], runs["coalesced"]
        if original["status"] == "timeout":
            row["equivalence"] = "per_cell_timeout"
            continue
        if row["case"] == "repeat-256-clean" and original["reason"] == "texture_sampling_unavailable":
            assert original["probe"]["unavailable"] == "texel_budget" and not original["zip_exists"]
            assert candidate["status"] == "accepted" and candidate["zip_exists"]
            row["equivalence"] = "different_budget_units"
            continue
        for key in ("exit", "status", "reason", "score", "zip_exists"):
            assert original[key] == candidate[key], (row["case"],key)
        row["equivalence"] = "same_cli_decision"
        if original["zip_exists"]:
            signatures = payload_signatures(work/f'{row["case"]}-per-cell.zip')
            assert signatures == payload_signatures(work/f'{row["case"]}-coalesced.zip'), row["case"]
            row["matched_payload_sha256"] = signatures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    args = parser.parse_args()
    args.work.mkdir()
    new = args.new.resolve()
    tree = pin(new,NEW)
    data = {"pinned_commit":NEW,"tree":tree,"differential":differential(),"cases":[]}
    mesh,axis = source(args.work)
    print(json.dumps(data),flush=True)
    for n,marked in [(n,False) for n in SIZES]+[(64,True)]:
        case = f"repeat-{n}-{'marked' if marked else 'clean'}"
        path = args.work/f"{case}.glb"
        texel = fixture(mesh,axis,n,marked,path)
        with path.open("rb") as stream:
            sha = file_digest(stream,"sha256").hexdigest()
        runs = {"coalesced":cli(new,args.work,case,"coalesced",coalesced=True),
                "per_cell":cli(new,args.work,case,"per-cell")}
        x = runs["coalesced"]
        assert x["status"] == ("refused" if marked else "accepted")
        assert x["zip_exists"] != marked
        if marked:
            assert x["reason"] == "source_texture_color_lost" and x["probe"]["source_rgb"] == PATCH
            assert x["probe"]["texel"] == list(texel)
        row = dict(case=case,input_sha256=sha,marked_texel_uv_row=texel,runs=runs)
        print(json.dumps(row),flush=True)
        data["cases"].append(row)
    compare_completed(data,args.work)
    (args.work/"report.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()
