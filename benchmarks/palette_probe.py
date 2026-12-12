#!/usr/bin/env python3
"""Exercise the documented two-output-color limit with exact planar color bands."""
import argparse, csv, hashlib, json, os, sys
from pathlib import Path
from controls import make_control
from run import process
from xml.etree import ElementTree as ET
import io, zipfile

PALETTE=[(.95,.03,.03,1),(.03,.90,.04,1),(.03,.06,.93,1),(.91,.82,.02,1),
         (.83,.06,.81,1),(.04,.80,.85,1),(.96,.43,.01,1),(.15,.06,.40,1),
         (.36,.18,.04,1),(.87,.86,.81,1)]
NS={'c':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--output',type=Path,required=True)
    opt=a.parse_args();d=opt.output.resolve();d.mkdir(parents=True,exist_ok=True)
    rows=[]
    for n in (2,4,6,8,10):
        p=d/f'planar-{n:02}-colors.glb';z=p.with_suffix('.zip');z.unlink(missing_ok=True)
        make_control(p,[((0,0,i*65/n),(31,31,(i+1)*65/n),i) for i in range(n)],PALETTE[:n])
        cmd=[sys.executable,'-m','colorsplit','split',str(p),'--output',str(z),'--colors',str(n),'--size','65']
        rc,stdout,stderr,seconds,timeout,rss=process(cmd,75)
        p.with_suffix('.log').write_bytes(stdout+b'\n'+stderr)
        try:report=json.loads(stdout or stderr)
        except ValueError:report={}
        count=0
        if z.is_file():
            with zipfile.ZipFile(z) as outer, zipfile.ZipFile(io.BytesIO(outer.read('assembly.3mf'))) as inner:
                doc=ET.fromstring(inner.read('3D/3dmodel.model'))
                count=len({x.attrib['displaycolor'] for x in doc.findall('.//c:basematerials/c:base',NS)})
        rows.append({'input_bands':n,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'timeout' if timeout else report.get('status','error'),
                     'reason':report.get('reason'),'exported_colors':count,'peak_rss_mib':round(rss/1024,2) if rss else None,
                     'score':report.get('score'),'best_candidate_score':report.get('best_raw_score'),'wall_seconds':seconds,
                     'report':report})
    (d/'palette-results.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(*(f"{r['input_bands']} input -> {r['exported_colors']} output: {r['status']} {r['reason']}" for r in rows),sep='\n')
if __name__=='__main__':main()
