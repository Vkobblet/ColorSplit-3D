"""Audit already-sliced A1 jobs offline; never runs, transmits or edits G-code."""

import hashlib
import json
from pathlib import Path
import math
import re
import zipfile


_PROFILE="Metadata/project_settings.config"
_TOOLPATH="Metadata/plate_1.gcode"
_DIGEST=_TOOLPATH+".md5"


def _number(value,label):
    if isinstance(value,bool):
        raise ValueError(f"Invalid {label}.")
    out=float(value)
    if not math.isfinite(out) or out<0:
        raise ValueError(f"Invalid {label}.")
    return out


def _small(archive,name,limit):
    info=archive.getinfo(name)
    if info.file_size>limit:
        raise ValueError(f"{name} exceeds the audit size limit.")
    return archive.read(info)


def _sha(path,limit):
    if not path.is_file() or path.stat().st_size>limit:
        raise ValueError("File is absent or exceeds the audit size limit.")
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def inspect_slice(folder, *, nozzle, source=None):
    if nozzle not in (.2,.4):
        raise ValueError("Expected A1 nozzle diameter 0.2 or 0.4 mm.")
    d=Path(folder)
    report_file=d/"result.json"
    if report_file.stat().st_size>1_000_000:
        raise ValueError("Slicer JSON exceeds the audit size limit.")
    report=json.loads(report_file.read_bytes())
    if report["return_code"]!=0 or len(report["sliced_plates"])!=1:
        raise ValueError("Slicer did not report one successful plate.")
    plate=report["sliced_plates"][0]
    grams=sum(_number(r["total_used_g"],"filament mass") for r in plate["filaments"])
    seconds=_number(plate["total_predication"],"estimated time")
    if len(plate["objects"])!=1 or grams<=0 or seconds<=0:
        raise ValueError("Expected exactly one printed object, positive mass and positive time.")
    if plate["filament_change_times"]!=0 or len([r for r in plate["filaments"] if r["total_used_g"]>0])!=1:
        raise ValueError("Plate is not a one-filament job.")
    archive=d/"A1.gcode.3mf"
    file_sha=_sha(archive,160_000_000)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or len(names)>80:
            raise ValueError("Ambiguous or oversized 3MF member list.")
        config=json.loads(_small(z,_PROFILE,500_000))
        if config["printer_model"]!="Bambu Lab A1" or list(map(float,config["nozzle_diameter"]))!=[nozzle]:
            raise ValueError("Embedded printer or nozzle settings do not match the requested A1 profile.")
        if abs(_number(config["layer_height"],"configured layer")-_number(report["layer_height"],"sliced layer"))>1e-4:
            raise ValueError("Configured and reported layer heights do not agree.")
        wanted=_small(z,_DIGEST,64).decode("ascii").strip().lower()
        packed=z.getinfo(_TOOLPATH)
        if not 0<packed.file_size<=100_000_000:
            raise ValueError("Missing or oversized plate G-code.")
        digest=hashlib.md5(usedforsecurity=False)
        sha=hashlib.sha256()
        with z.open(packed) as f:
            first=f.read(4096)
            header=first.decode("ascii",errors="replace")
            a=re.search(r"^; BambuStudio ([0-9.]+)$",header,re.MULTILINE)
            b=re.search(r"^; total layer number: (\d+)$",header,re.MULTILINE)
            if not a or not b or int(b[1])<=0:
                raise ValueError("Could not verify an actual positive Bambu layer count.")
            digest.update(first);sha.update(first)
            for block in iter(lambda:f.read(1024*1024),b""):
                digest.update(block);sha.update(block)
        if digest.hexdigest()!=wanted:
            raise ValueError("Packed toolpath does not match the Bambu MD5 metadata.")
    local=d/"plate_1.gcode"
    if local.is_file() and _sha(local,100_000_000)!=sha.hexdigest():
        raise ValueError("Standalone and packed G-code disagree.")
    warnings=plate.get("warning_message")
    if not isinstance(warnings,str):
        raise ValueError("Slicer warning state is absent or invalid.")
    support=_number(plate.get("feature_type_times",{}).get("Support",0),"support time")
    return dict(status="sliced_with_warning" if warnings.strip() else "sliced_clean",
                warning=warnings,printer=config["printer_model"],version=a[1],
                nozzle_mm=nozzle,layer_mm=float(config["layer_height"]),layers=int(b[1]),
                supports_enabled=str(config["enable_support"])=="1",support_seconds=support,
                estimated_seconds=seconds,estimated_filament_g=grams,changes=0,
                archive_sha256=file_sha,toolpath_sha256=sha.hexdigest(),
                supplied_input_sha256=_sha(Path(source),160_000_000) if source else None,
                physical_print_verified=False)
