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
    inspect = sub.add_parser("inspect",help="diagnose solid candidates per source group without exporting parts")
    inspect.add_argument("input",type=Path)
    inspect.add_argument("--size",type=float,default=65)
    inspect.add_argument("--repair-pitch",type=float,help="opt into per-group bounded voxel trials")
    inspect.add_argument("--check-visible-deviation",action="store_true",
                         help="check above-reference source and candidate samples for first hits in 26 directions")
    inspect.add_argument("--check-deviation-surface",action="store_true",
                         help="bound buried or exposed area on islands with above-limit samples")
    inspect.add_argument("--check-assembly",action="store_true",help="trial overlap trimming and straight extraction without exporting")
    inspect.add_argument("--joint",type=int,nargs=2,metavar=("HOST","INSERT"),help="trial one source-group pair for an axial pocket")
    inspect.add_argument("--joint-gap",type=float,default=.25,help="minimum digital pocket clearance in mm")
    inspect.add_argument("--joint-bands",type=int,choices=range(1,9),default=1,help="axial levels of the clearance envelope")
    inspect.add_argument("--joint-direction",metavar="AXIS",
                         help="test one signed joint axis, for example --joint-direction=-Z")
    color=sub.add_parser("color-patches",help="screen visible color zones for possible local inserts")
    color.add_argument("input",type=Path)
    color.add_argument("--size",type=float,default=65)
    color.add_argument("--grid",type=float,default=.5)
    color.add_argument("--colors",type=int,default=5)
    color.add_argument("--nozzle",type=float,choices=[.2,.4],default=.4)
    color.add_argument("--inlay",action="append",default=[],help="select two diagnostic inlays by direction:rank")
    color.add_argument("--body-pitch",type=float,help="optional voxel size for the experimental two-inlay host")
    shape=sub.add_parser("view-repair",help="compare six-view geometry before and after a diagnostic repair")
    shape.add_argument("input",type=Path)
    shape.add_argument("--size",type=float,default=65)
    shape.add_argument("--pitch",type=float,default=.45)
    shape.add_argument("--margin",type=float,action="append",default=[])
    shape.add_argument("--silhouette-only",action="store_true",help="omit the depth constraint in the experimental repair")
    color.add_argument("--piecewise-body",action="store_true",help="repair source scene parts before merging for an inlay trial")
    color.add_argument("--sample-uv",action="store_true",help="sample supported glTF textures at each visible hit")
    color.add_argument("--nonconvex-inlays",action="store_true",help="test nonconvex swept pockets for two selected inlays")
    color.add_argument("--inlay-depth",type=float,action="append",default=[],help="try up to three pocket depths for each inlay")
    color.add_argument("--auto-inlays",action="store_true",help="screen candidate locations and test a two-inlay layout")
    color.add_argument("--inlay-selection",choices=("area","coverage"),default="area",
                       help="rank automatic placement by area or require a measured color and depth gain")
    slice_audit=sub.add_parser("a1-evidence",help="verify a local, already sliced single-filament A1 plate")
    slice_audit.add_argument("folder",type=Path)
    slice_audit.add_argument("--nozzle",type=float,required=True,choices=[.2,.4])
    slice_audit.add_argument("--source",type=Path)
    sub.add_parser("gui",help="open the desktop interface (optional Qt dependency)")
    args=p.parse_args(argv)
    try:
        if args.command=="gui":
            from .gui import main as gui_main
            return gui_main()
        if args.command=="inspect":
            from .body_audit import audit
            print(json.dumps(audit(args.input,target_mm=args.size,repair_pitch_mm=args.repair_pitch,
                                   check_assembly=args.check_assembly, joint=args.joint,
                                   joint_gap=args.joint_gap,joint_bands=args.joint_bands,
                                   joint_direction=args.joint_direction,
                                   check_visible_deviation=args.check_visible_deviation,
                                   check_deviation_surface=args.check_deviation_surface),
                             ensure_ascii=True,allow_nan=False))
            return 0
        if args.command=="view-repair":
            from .view_repair import audit
            print(json.dumps(audit(args.input,size=args.size,pitch=args.pitch,
                                   margins=args.margin or (.45,.65,.90),
                                   silhouette_only=args.silhouette_only),allow_nan=False))
            return 0
        if args.command=="a1-evidence":
            from .a1_evidence import inspect_slice
            import zipfile
            try:
                result=inspect_slice(args.folder,nozzle=args.nozzle,source=args.source)
            except (KeyError,TypeError,zipfile.BadZipFile) as e:
                raise ValueError(f"Invalid slice evidence: {e}") from e
            print(json.dumps(result,ensure_ascii=True,allow_nan=False))
            return 0 if result["status"]=="sliced_clean" else 2
        from .io import load_model
        if args.command=="color-patches":
            from .visible_color import analyze
            from .io import load_geometry_groups
            groups, _=load_geometry_groups(args.input) if args.piecewise_body else (None,None)
            print(json.dumps(analyze(load_model(args.input,capture_uv=args.sample_uv),size=args.size,pitch=args.grid,
                                     bins=args.colors,nozzle=args.nozzle,inlays=args.inlay,
                                     body_pitch=args.body_pitch,body_groups=groups,
                                     sample_uv=args.sample_uv,nonconvex_inlays=args.nonconvex_inlays,
                                     search_inlay_depths=args.inlay_depth,auto_inlays=args.auto_inlays,
                                     inlay_selection=args.inlay_selection),allow_nan=False))
            return 0
        from .engine import Config,split
        from .export import write_bundle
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
