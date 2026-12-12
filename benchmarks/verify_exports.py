#!/usr/bin/env python3
"""Round-trip audit of exported STL and 3MF, independent of engine report."""
import argparse, io, json, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import trimesh as tr

NS={'c':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}

def mesh_stats(m):
    return {'triangles':len(m.faces),'watertight':bool(m.is_watertight),
            'positive_volume':bool(m.is_volume), 'volume_mm3':round(float(m.volume),6),
            'shells':len(m.split(only_watertight=False)),
            'min_z_mm':round(float(m.bounds[0,2]),6)}

def audit(bundle):
    info={}
    with zipfile.ZipFile(bundle) as z:
        if z.testzip():raise ValueError('bad bundle CRC')
        stls=[n for n in z.namelist() if n.startswith('print/') and n.endswith('.stl')]
        for n in stls+ [n for n in z.namelist() if n.startswith('fit-coupon/') and n.endswith('.stl')]:
            info[n]=mesh_stats(tr.load_mesh(io.BytesIO(z.read(n)),file_type='stl',process=True))
        with zipfile.ZipFile(io.BytesIO(z.read('assembly.3mf'))) as assembled:
            if assembled.testzip():raise ValueError('bad assembly CRC')
            top=ET.fromstring(assembled.read('3D/3dmodel.model'))
    colors=[base.attrib['displaycolor'] for base in top.findall('.//c:basematerials/c:base',NS)]
    assembly={}
    for o in top.findall('c:resources/c:object',NS):
        m=o.find('c:mesh',NS)
        if m is None:continue
        vs=[[float(v.attrib[k]) for k in ('x','y','z')] for v in m.findall('c:vertices/c:vertex',NS)]
        fs=[[int(f.attrib[k]) for k in ('v1','v2','v3')] for f in m.findall('c:triangles/c:triangle',NS)]
        assembly[o.attrib['id']]=tr.Trimesh(vertices=vs,faces=fs,process=False)
    build_ids=[i.attrib['objectid'] for i in top.findall('c:build/c:item',NS)]
    if len(build_ids)!=2 or len(stls)!=2:raise ValueError('expected exactly two build objects and two print STLs')
    a,b=(assembly[x] for x in build_ids)
    # Recalculate intersection volume from imported 3MF, not from engine objects.
    i=tr.boolean.intersection([a,b],engine='manifold')
    overlap=abs(float(i.volume))
    deltas=[]
    for n,m in zip(stls,(a,b)):
        deltas.append(round(abs(info[n]['volume_mm3']-float(m.volume)),6))
    return {'print_stl':info,'assembly_colors':colors,'assembly_units':top.attrib.get('unit'),
            'assembly_parts':[mesh_stats(a),mesh_stats(b)],'assembled_overlap_volume_mm3':overlap,
            'stl_3mf_volume_difference_mm3':deltas,
            'verified':len(set(colors))==2 and top.attrib.get('unit')=='millimeter' and overlap<=1e-4
                       and max(deltas)<=.1 and all(v['watertight'] and v['positive_volume'] and v['shells']==1 for v in info.values()),
            'limit':'Digital volume check after export; not proof of insertion path or physical fit.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('benchmark_dir',type=Path);a=p.parse_args()
    base=a.benchmark_dir
    j=json.loads((base/'results.json').read_text())
    rows=[]
    for item in j['results']:
        if item['status']!='exported':continue
        try:r=audit(base/item['bundle'])
        except (ValueError,RuntimeError,OSError) as exc:r={'verified':False,'error':str(exc)}
        rows.append({'filename':item['filename'],'mode':item['mode'],**r})
    (base/'roundtrip-audit.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(f"Verified {sum(x['verified'] for x in rows)}/{len(rows)} exported bundles")
    return 0 if all(x['verified'] for x in rows) else 1

if __name__=='__main__':raise SystemExit(main())
