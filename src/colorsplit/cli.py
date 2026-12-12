from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__


def main(argv=None):
    p=argparse.ArgumentParser(prog="colorsplit", description="Prepare verified separate pieces for one-color-per-job printing.")
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("split",help="analyze one local mesh and export a verified ZIP")
    q.add_argument("input",type=Path)
    q.add_argument("-o","--output",type=Path,required=True)
    q.add_argument("--gap",type=float,default=.25)
    q.add_argument("--nozzle",type=float,choices=[.2,.4],default=.4)
    q.add_argument("--size",type=float,default=65)
    q.add_argument("--colors",type=int,default=2,help="input palette cluster count (2–15); currently up to two output colors")
    q.add_argument("--allow-loss",action="store_true",help="opt into a minimum color score of 0.55 rather than 0.95")
    q.add_argument("--min-agreement",type=float,help="override minimum color score, fraction 0–1")
    q.add_argument("--repair",action="store_true",help="opt into bounded voxel repair with measured deviation")
    q.add_argument("--allow-polygon",action="store_true",
                   help="experimental: choose conservative flat-top polygon inlays instead of axial split")
    q.add_argument("--allow-hole-inlays",action="store_true",
                   help="opt into one through-hole per planar color island; implies --allow-polygon")
    q.add_argument("--inlay-depth",type=float,help="experimental polygon insert depth in mm (default 2)")
    sub.add_parser("gui",help="open the desktop interface (optional Qt dependency)")
    args=p.parse_args(argv)
    try:
        if args.command=="gui":
            from .gui import main as gui_main
            return gui_main()
        from .io import load_model
        from .engine import Config,split
        from .export import write_bundle
        if args.allow_polygon or args.allow_hole_inlays:
            if args.repair or args.allow_loss or args.min_agreement is not None or args.size!=65 or args.colors!=2:
                raise ValueError("Axial split controls do not apply to polygon inlays; their input stays at source millimeter scale.")
            try:
                from .planar_inlay import InlayConfig, planar_inlays
            except ImportError as error:
                raise ValueError("Install the optional inlays dependency: pip install 'colorsplit-3d[inlays]'.") from error
            from .export import write_inlay_bundle
            model=load_model(args.input)
            parts,report=planar_inlays(model,InlayConfig(gap_mm=args.gap,
                depth_mm=2. if args.inlay_depth is None else args.inlay_depth,
                nozzle_mm=args.nozzle,allow_polygon=True,allow_holes=args.allow_hole_inlays))
            report["input_warnings"]=model.warnings
            write_inlay_bundle(parts,report,args.output)
            print(json.dumps(report,ensure_ascii=True,allow_nan=False))
            return 0
        if args.inlay_depth is not None:
            raise ValueError("--inlay-depth requires --allow-polygon.")
        r=split(load_model(args.input),Config(gap_mm=args.gap,nozzle_mm=args.nozzle,target_mm=args.size,
            max_colors=args.colors,min_agreement=args.min_agreement if args.min_agreement is not None else (.55 if args.allow_loss else .95),
            repair=args.repair))
        if r.report["status"]=="accepted":
            write_bundle(r,args.output)
        print(json.dumps(r.report,ensure_ascii=True,allow_nan=False))
        return 0 if r.report["status"]=="accepted" else 2
    except (ValueError,OSError,RuntimeError,ImportError) as e:
        print(json.dumps({"status":"error","reason":str(e)},ensure_ascii=True),file=sys.stderr)
        return 1
