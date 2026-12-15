"""Test bounded extrema on actual pinned CLI calls and original-audit parity."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from audit_pr42_scan_reuse import attempt
import audit_pr42_repeat_atlas as fixtures
from pr42_extrema import Extrema, GroupLimit


def differential():
    import colorsplit.texture_samples as ts
    rng = np.random.default_rng(20261215)
    native = ts._footprints
    red,blue = [248,61,72],[62,102,220]
    colors = np.array([red,blue])
    near = np.array([62,102,244])  # exactly 24 RGB distance from blue
    count, misses, both_sides = 0,0,set()
    cuts = [-.9,-1.1e-10,-1e-10,-.9e-10,0.,.9e-10,1e-10,1.1e-10,.9]
    try:
        for i in range(48):
            faces = rng.uniform(-1,1,(4,3,3))
            faces[:2,:,i%3] = 0
            normals = np.ones((4,3))
            normals[1] *= -1
            shape = SimpleNamespace(triangles=faces,face_normals=normals)
            records = []
            for face, triangle in enumerate(faces):
                for cell in range(6):
                    weights = rng.dirichlet([1,1,1],size=4)
                    polygon = weights @ triangle
                    if cell==0:
                        polygon=triangle.copy()
                    color = np.array([red,blue,near][(cell+face+i)%3])
                    records.append((face,polygon,color,[face*6+cell,int(i)]))
            ext = Extrema(4096)
            for item in records:
                ext.append(item)
            ts._footprints = lambda *_: iter(records)
            for axis in range(3):
                for cut in cuts:
                    for assignment in (colors,colors[::-1],np.array([near,blue])):
                        original = ts.audit_print_texture(None,shape,axis,cut,assignment)
                        compact = ext.evaluate(shape,axis,cut,assignment)
                        count += 1
                        assert ("source_rgb" in original)==("source_rgb" in compact)
                        if "source_rgb" not in compact:
                            continue
                        misses += compact["texel"]!=original["texel"]
                        witness = next(item for item in records if item[3]==compact["texel"])
                        face,poly,rgb,_ = witness
                        assert face==compact["face"] and rgb.tolist()==compact["source_rgb"]
                        limits = ((normals[face,axis]>0,normals[face,axis]<0)
                                  if np.all(faces[face,:,axis]==cut) else
                                  (poly[:,axis].min()<cut-1e-10,poly[:,axis].max()>cut+1e-10))
                        side = next(j for j in range(2) if assignment[j].tolist()==compact["output_rgb"])
                        both_sides.add(side)
                        assert limits[side] and np.linalg.norm(rgb-assignment[side])>24
        cutoff_matches = 0
        # The source face itself straddles the cut. The smaller footprint
        # intentionally lands exactly on/outside each epsilon boundary.
        plane = SimpleNamespace(triangles=[[[0,0,-1],[1,0,1],[0,1,1]]],
                                face_normals=np.ones((1,3)))
        plane.triangles=np.array(plane.triangles,dtype=float)
        for side in (-1,+1):
            for dz in (.9e-10, 1e-10, 1.1e-10):
                for color_gap in (24,25):
                    tiny = np.array([[0,0,side*dz],[.1,0,side*dz],[0,.1,side*dz]])
                    paint = np.array([62,102,220+color_gap])
                    rec = (0,tiny,paint,[0,0])
                    ext = Extrema(4)
                    ext.append(rec)
                    ts._footprints = lambda *_: iter([rec])
                    pal = np.array([blue,blue])
                    expected = dz>1e-10 and color_gap>24
                    original = ts.audit_print_texture(None,plane,2,0.,pal)
                    compact = ext.evaluate(plane,2,0.,pal)
                    assert ("source_rgb" in original)==("source_rgb" in compact)==expected
                    cutoff_matches += 1
        little = Extrema(1)
        little.append(records[0])
        try:
            little.append(records[1])
        except GroupLimit:
            pass
        else:
            raise AssertionError("Group cap ineffective")
        assert both_sides=={0,1}
    finally:
        ts._footprints = native
    return dict(binary_decisions_compared=count, alternate_valid_witnesses=misses,
                exact_cutoff_controls=cutoff_matches, group_cap_checked=True)


def check_pair(rows, kind, expected_texel):
    orig,summary = rows
    if orig["status"]=="timeout":
        assert not orig["zip_exists"]
        return "baseline_timeout_not_parity"
    for key in ("exit","status","reason","score","payloads"):
        assert orig[key]==summary[key],(kind,key,orig[key],summary[key])
    # At most the number of looked-at regions can differ. The unique expected
    # swapped-red witness is compared exactly when the CLI finds it.
    if orig["probe"] or summary["probe"]:
        remove_count = lambda probe: {k:v for k,v in (probe or {}).items() if k!="texel_cells"}
        assert remove_count(orig["probe"]) == remove_count(summary["probe"])
    replay = any(s["replay"] for s in summary["scans"])
    if kind=="accept":
        assert summary["status"]=="accepted" and replay and len(summary["payloads"])==9
    elif kind=="overflow":
        assert summary["status"]=="accepted" and not replay and summary["scans"][0]["buffer_overflow"]
    elif kind=="third":
        assert summary["reason"]=="source_texture_color_lost" and not replay
        assert summary["probe"]["source_rgb"]==fixtures.PATCH and summary["probe"]["texel"]==list(expected_texel)
    elif kind=="wrong_side":
        # Record the observed scope if this geometry did not reach the audit.
        if replay:
            assert summary["reason"]=="source_texture_color_lost"
            assert summary["probe"]["source_rgb"]==[248,61,72]
            assert summary["probe"]["texel"]==list(expected_texel)
        else:
            return "matched_without_replay"
    return "matched"


def native_cap(work, mesh, axis):
    asset = work/"extrema-injected-native-cap.glb"
    fixtures.fixture(mesh,axis,32,False,asset)
    with asset.open("rb") as f:
        sha = file_digest(f,"sha256").hexdigest()
    rows = [attempt(work,asset.stem,asset,mode,1,timeout=90)
            for mode in ("native-cap","extrema-native-cap")]
    for r in rows:
        assert r["reason"]=="texture_sampling_unavailable" and not r.pop("payloads")
        assert r["probe"]=={"unavailable":"texel_budget","texel_cells":40}
        assert [x["state"] for x in r["scans"]]==["texel_budget","texel_budget"]
        assert not any(x["replay"] or x["cached_groups"] for x in r["scans"])
    return dict(case="injected-native-cap",input_sha256=sha,comparison="matched",runs=rows)


def entropy_case(work,mesh,axis):
    asset = work/"extrema-64-entropy.glb"
    fixtures.fixture(mesh,axis,64,False,asset,rgb_jitter=9)
    with asset.open("rb") as f:
        sha = file_digest(f,"sha256").hexdigest()
    rows = [attempt(work,asset.stem,asset,mode,1,timeout=90) for mode in ("baseline","extrema")]
    # The ordinary 4,096-group guard trips without special injected limits.
    result = check_pair(rows,"overflow",None)
    sig = rows[0].get("payloads")
    for r in rows:
        r.pop("payloads",None)
    return dict(case=asset.stem,input_sha256=sha,comparison=result,
                matched_payloads=sig,runs=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new",type=Path,required=True)
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--wide",action="store_true")
    args = parser.parse_args()
    args.work.mkdir()
    data = dict(pinned_commit=fixtures.NEW,pinned_tree=fixtures.pin(args.new,fixtures.NEW),
                differential=differential(),cases=[])
    print(json.dumps(data),flush=True)
    mesh,axis = fixtures.source(args.work)
    cases = [(32,"accept"),(64,"wrong_side"),(64,"third"),(32,"overflow"),(64,"accept")]
    if args.wide:
        cases.append((128,"accept"))
    for n,kind in cases:
        asset = args.work/f"extrema-{n}-{kind}.glb"
        patch = fixtures.PATCH
        if kind=="wrong_side":
            fixtures.PATCH = [248,61,72]
        try:
            witness = fixtures.fixture(mesh,axis,n,kind in ("third","wrong_side"),asset)
        finally:
            fixtures.PATCH = patch
        with asset.open("rb") as f:
            sha = file_digest(f,"sha256").hexdigest()
        rows = [attempt(args.work,asset.stem,asset,mode,1,timeout=90)
                for mode in ("baseline","low-groups" if kind=="overflow" else "extrema")]
        result = check_pair(rows,kind,witness)
        rec = dict(case=asset.stem,input_sha256=sha,marked_texel=witness,
                   matched_payloads=rows[0].get("payloads"),comparison=result, runs=rows)
        for row in rows:
            row.pop("payloads",None)
        data["cases"].append(rec)
        print(json.dumps({k:v for k,v in rec.items() if k!="matched_payloads"}),flush=True)
        (args.work/"report.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",
                                            encoding="utf-8")
    data["cases"].append(native_cap(args.work,mesh,axis))
    if args.wide:
        data["cases"].append(entropy_case(args.work,mesh,axis))
    (args.work/"report.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",
                                        encoding="utf-8")


if __name__ == "__main__":
    main()
