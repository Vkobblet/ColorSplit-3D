#!/usr/bin/env python3
"""Frozen ColorSplit-3D benchmark. Output directory is not intended for git."""
import argparse, csv, hashlib, json, os, re, shutil, signal, struct, subprocess, sys
import time, threading, urllib.request, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

if __package__:
    from .controls import CONTROLS, generate
else:
    from controls import CONTROLS, generate

HERE=Path(__file__).resolve().parent
FIELDS=['filename','partition','mode','source_sha256','status','reason','seconds','peak_rss_mib',
        'color_score','best_raw_score','triangles','part_count','geometry_files','bundle']

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest()

def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str)+'\n')

def find_input(entry,directory,roots,download):
    name=entry['filename']; target=directory/name
    for p in (target,*(root/name for root in roots)):
        if p.is_file():
            if sha(p)!=entry['sha256']:
                raise ValueError(f'SHA-256 mismatch: {p.name}')
            return p
    if not download or not entry.get('download_url'):
        raise FileNotFoundError(name)
    req=urllib.request.Request(entry['download_url'],headers={'User-Agent':'ColorSplit-3D benchmark'})
    with urllib.request.urlopen(req,timeout=40) as r:
        content=r.read(50*1024*1024+1)
    if len(content)>50*1024*1024 or hashlib.sha256(content).hexdigest()!=entry['sha256']:
        raise ValueError(f'Pinned SHA or size check failed: {name}')
    target.write_bytes(content)
    return target

def glb_triangles(p):
    try:
        with p.open('rb') as f:
            if f.read(4)!=b'glTF':return None
            f.seek(12)
            length,chunk=struct.unpack('<I4s',f.read(8))
            if chunk!=b'JSON':return None
            j=json.loads(f.read(length))
        a=j['accessors']
        return sum(a[q['indices']]['count']//3 if 'indices' in q else a[q['attributes']['POSITION']]['count']//3
                   for m in j['meshes'] for q in m['primitives'] if q.get('mode',4)==4)
    except (OSError,ValueError,KeyError,struct.error):
        return None

def metric(report,names):
    if not isinstance(report,dict):
        return None
    for n in names:
        if isinstance(report.get(n),(int,float)) and not isinstance(report.get(n),bool):
            return report[n]
    for v in report.values():
        if isinstance(v,dict):
            got=metric(v,names)
            if got is not None:
                return got
    return None

def process(args,timeout,env=None):
    begin=time.monotonic()
    p=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,start_new_session=os.name=='posix')
    timed=False
    rss_kib=[]
    done=threading.Event()
    def sample_rss():
        status=Path('/proc')/str(p.pid)/'status'
        while not done.is_set():
            try:
                m=re.search(r'^VmHWM:\s+(\d+)\s+kB',status.read_text(),re.M)
                if m:rss_kib.append(int(m.group(1)))
            except OSError:pass
            done.wait(.025)
    watcher=None
    if sys.platform.startswith('linux') and not Path('/usr/bin/time').exists():
        watcher=threading.Thread(target=sample_rss,daemon=True)
        watcher.start()
    try:
        stdout,stderr=p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed=True
        if os.name=='posix':
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        else:p.kill()
        stdout,stderr=p.communicate()
    finally:
        done.set()
        if watcher:watcher.join()
    return p.returncode,stdout,stderr,round(time.monotonic()-begin,3),timed,max(rss_kib,default=None)

def print_part_names(entries):
    return [
        name for name in entries
        if PurePosixPath(name).parent == PurePosixPath("print")
        and PurePosixPath(name).suffix.lower() in {".stl", ".3mf"}
    ]


def run_case(our_args,entry,path,mode):
    dest=our_args.output/'runs'/mode/Path(entry['filename']).stem
    dest.mkdir(parents=True,exist_ok=True)
    bundle=dest/'bundle.zip'; rss=dest/'rss-kib.txt'
    for f in (bundle,rss):
        f.unlink(missing_ok=True)
    options=[sys.executable,'-m','colorsplit','split',str(path),'--output',str(bundle),
             '--colors',str(our_args.colors),'--size',str(our_args.size)]
    if mode=='repair-lossy':
        options+=['--allow-loss','--repair']
    if (sys.platform.startswith('linux') and Path('/usr/bin/time').exists()):
        cmd=['/usr/bin/time','-f','%M','-o',str(rss),*options]
    else:cmd=options
    rc,out,err,elapsed,timed,sampled_rss=process(cmd,our_args.timeout)
    (dest/'stdout.log').write_bytes(out); (dest/'stderr.log').write_bytes(err)
    report={}; geometry=[]; errors=[]; has_zip=False
    if bundle.exists():
        try:
            with zipfile.ZipFile(bundle) as z:
                bad=z.testzip()
                if bad: raise ValueError(f'ZIP CRC failure: {bad}')
                files=z.namelist()
                report_names=[name for name in files if Path(name).name=='report.json']
                if len(report_names)!=1:
                    errors.append('archive missing unique report.json')
                else:report=json.loads(z.read(report_names[0]))
                geometry=[name for name in files if Path(name).suffix.lower() in {'.stl','.3mf','.obj','.ply'}]
                has_zip=True
        except (OSError,ValueError,zipfile.BadZipFile) as e:
            errors.append(str(e))
    if not report:
        try:report=json.loads(out)
        except (ValueError,TypeError):
            for line in reversed((err+b'\n'+out).decode(errors='replace').splitlines()):
                try:report=json.loads(line);break
                except ValueError:pass
    if not isinstance(report,dict):
        report={}
    approximate_rss=round(sampled_rss/1024,2) if sampled_rss else None
    if rss.exists():
        matches=re.findall(r'^([0-9]+)$',rss.read_text(errors='replace'),re.M)
        if matches:
            approximate_rss=round(int(matches[-1])/1024,2)
    print_parts = print_part_names(geometry)
    reasons=report.get('reason') or report.get('reasons') or report.get('blocking_reasons') or report.get('error')
    if not reasons: reasons='; '.join(errors)
    if timed: status='timeout'; reasons=f'Exceeded {our_args.timeout}s'
    elif rc==0 and has_zip and print_parts and not errors: status='exported'
    elif report.get('status')=='refused' or rc==2:status='refused'
    else:
        status='error'
        reasons=reasons or ('CLI succeeded without a valid print bundle' if rc==0 else err.decode(errors='replace').strip()[-400:])
    return {'filename':entry['filename'],'partition':entry['partition'],'mode':mode,
            'source_sha256':entry['sha256'],'status':status,'exit_code':rc,
            'reason':reasons,'seconds':elapsed,'peak_rss_mib':approximate_rss,
            'color_score':metric(report,('color_agreement','colour_agreement','agreement','color_score','score','color_agreement_pct','overall_agreement')),
            'best_raw_score':metric(report,('best_raw_score',)), 'input_format_used':path.suffix,
            'triangles':glb_triangles(path), 'part_count':len(print_parts), 'geometry_files':geometry,
            'bundle':str(bundle.relative_to(our_args.output)) if has_zip else None,'report':report}

def bambu_plate(result_file, gcode):
    try:
        report = json.loads(result_file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError("Missing slicer result.json.") from None
    except (OSError, ValueError):
        raise ValueError("Unreadable slicer result.json.") from None
    if not isinstance(report, dict) or type(report.get("return_code")) is not int:
        raise ValueError("Slicer report has no valid return code.")
    if report["return_code"] != 0:
        raise ValueError(report.get("error_string") or "Slicer reported failure.")
    plates = report.get("sliced_plates")
    if not isinstance(plates, list) or len(plates) != 1 or not isinstance(plates[0], dict):
        raise ValueError("Expected one completed slice plate.")
    if not gcode.is_file() or gcode.stat().st_size == 0:
        raise ValueError("Missing or empty plate toolpath.")
    return plates[0]


def bambu_sample(args,rows):
    if not args.bambu:
        return []
    executable, presets = args.bambu
    presets=Path(presets).resolve()
    root=args.output/'bambu';root.mkdir(exist_ok=True)
    results=[]
    # Stable first successes per partition; strict success preferred over lossy export.
    mode_order={'strict':0,'repair-lossy':1}
    options=sorted((r for r in rows if r['status']=='exported'),key=lambda r:(mode_order[r['mode']],r['filename']))
    chosen=[]
    for group in ('synthetic-controls','fresh-public','known-night-trio','prior-corpus'):
        m=next((x for x in options if x['partition']==group),None)
        if m is not None:chosen.append(m)
    for case in chosen[:args.bambu_limit]:
        key=Path(case['filename']).stem
        with zipfile.ZipFile(args.output/case['bundle']) as z:
            for j,name in enumerate(print_part_names(case['geometry_files']),1):
                dest=root/key/f'{j:02}';dest.mkdir(parents=True,exist_ok=True)
                suffix = PurePosixPath(name).suffix.lower()
                payload = dest / f"part{suffix}"
                payload.write_bytes(z.read(name))
                home=dest/'home';home.mkdir(exist_ok=True)
                process_settings=json.loads((presets/'process.json').read_text())
                process_settings['enable_support']='1'
                preset=dest/'process.json';write_json(preset,process_settings)
                gcode=dest/'plate_1.gcode';gcode.unlink(missing_ok=True)
                result_file=dest/'result.json';result_file.unlink(missing_ok=True)
                cmd=[str(Path(executable).resolve()),'--datadir',str(home),'--load-settings',
                     f"{presets/'machine.json'};{preset}",'--load-filaments',str(presets/'filament.json'),
                     '--arrange','1','--slice','0','--outputdir',str(dest),str(payload)]
                rc,out,err,secs,timed,_rss=process(cmd,90,os.environ|{'HOME':str(home),'XDG_CONFIG_HOME':str(home)})
                (dest/'cli.log').write_bytes(out+b'\n'+err)
                plate = {}
                reason = "Timed out" if timed else None
                if not timed:
                    try:
                        plate = bambu_plate(result_file, gcode)
                    except (OSError, ValueError) as exc:
                        reason = str(exc)
                    if rc != 0:
                        reason = f"Slicer exited with code {rc}." + (f" {reason}" if reason else "")
                ok = reason is None
                filaments = plate.get('filaments')
                if not isinstance(filaments, list):
                    filaments = []
                results.append({'filename':case['filename'],'mode':case['mode'],'part_file':name,
                                'stl':name if suffix == '.stl' else None,
                                'nozzle_mm':.4,'support_enabled':True,'result':'sliced' if ok else 'failed',
                                'wall_seconds':secs,'estimate_seconds':plate.get('total_predication'),
                                'estimated_grams':sum(f['total_used_g'] for f in filaments
                                                      if isinstance(f, dict) and type(f.get('total_used_g')) in (int, float)),
                                'warning':plate.get('warning_message'), 'reason':reason,
                                'gcode_sha256':sha(gcode) if ok else None})
                gcode.unlink(missing_ok=True) # recording hash is enough; do not distribute machine instructions
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--input-root',type=Path,action='append',default=[])
    p.add_argument('--download',action='store_true',help='Fetch missing public files and verify pinned SHA-256')
    p.add_argument('--timeout',type=int,default=80)
    p.add_argument('--size',type=float,default=65)
    p.add_argument('--colors',type=int,default=2)
    p.add_argument('--strict-only',action='store_true')
    p.add_argument('--jobs',type=int,choices=(1,2,3),default=1)
    p.add_argument('--bambu',nargs=2,metavar=('APP_RUN','PRESETS'))
    p.add_argument('--bambu-limit',type=int,default=3)
    p.add_argument('--filter',help='Run only filenames containing this text (not a full corpus run)')
    args=p.parse_args()
    args.output=args.output.resolve()
    inputs=args.output/'inputs'; generate(inputs)
    with (HERE/'inputs.csv').open() as f: entries=list(csv.DictReader(f))
    for k in CONTROLS:
        entries.append({'filename':k,'partition':'synthetic-controls','sha256':sha(inputs/k),
                        'kind':'generated','license':'CC0-1.0','source_url':'benchmarks/controls.py'})
    selected=[e for e in entries if not args.filter or args.filter in e['filename']]
    def examine(e):
        try:
            path=find_input(e,inputs,args.input_root,args.download)
            if path.suffix=='.vrm' and e['filename']=='vrm__Seed-san.vrm':
                # Byte-identical GLB container companion; no claim of VRM shading fidelity.
                alias=inputs/(path.stem+'.glb')
                if alias!=path and (not alias.exists() or sha(alias)!=e['sha256']):
                    shutil.copyfile(path,alias)
                path=alias
        except (OSError,ValueError) as err:
            print(e['filename'],'input-unavailable',flush=True)
            return [{'filename':e['filename'],'partition':e['partition'],'mode':'strict',
                     'source_sha256':e['sha256'],'status':'input-unavailable','reason':str(err)}]
        row=run_case(args,e,path,'strict')
        attempted=[row]
        print(e['filename'],'strict',row['status'],row['seconds'],flush=True)
        if not args.strict_only and row['status']=='refused':
            repaired=run_case(args,e,path,'repair-lossy')
            attempted.append(repaired)
            print(e['filename'],'repair-lossy',repaired['status'],repaired['seconds'],flush=True)
        return attempted
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows=[row for attempts in pool.map(examine,selected) for row in attempts]
    run_summary={f'{part}/{mode}':dict(Counter(r['status'] for r in rows if r['partition']==part and r['mode']==mode))
                 for part,mode in sorted({(x['partition'],x['mode']) for x in rows})}
    slicer=bambu_sample(args,rows)
    write_json(args.output/'results.json',{'inputs_declared':len(selected),'filter':args.filter,
              'configuration':{'colors':args.colors,'size_mm':args.size,'timeout_seconds':args.timeout},
              'partitions':run_summary,'results':rows,'bambu_slices':slicer,
              'scope':'Digital only; CLI export is not proof of fit, collision-free assembly, or successful physical printing.'})
    with (args.output/'results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,FIELDS,extrasaction='ignore');w.writeheader()
        for row in rows:
            w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    print(json.dumps(run_summary,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
