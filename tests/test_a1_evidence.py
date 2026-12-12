import hashlib
import json
import subprocess
import sys
import zipfile

import pytest

from colorsplit.a1_evidence import inspect_slice


def fixture(d,*,digest=None, warning="", changes=0, nozzle=.4, standalone=True):
    # Synthetic metadata and non-printing text; never intended for hardware.
    path=b"; BambuStudio 02.09.02.65\n; total layer number: 12\n; fixture only, not a toolpath\n"
    report=dict(return_code=0,layer_height=.2,sliced_plates=[dict(objects=[{}],
        filaments=[{"total_used_g":.12}],total_predication=90,filament_change_times=changes,
        warning_message=warning,feature_type_times={"Support":12})])
    (d/"result.json").write_text(json.dumps(report))
    with zipfile.ZipFile(d/"A1.gcode.3mf","w") as z:
        z.writestr("Metadata/project_settings.config",json.dumps(dict(printer_model="Bambu Lab A1",
                   nozzle_diameter=[str(nozzle)],enable_support="1",layer_height="0.2")))
        z.writestr("Metadata/plate_1.gcode",path)
        z.writestr("Metadata/plate_1.gcode.md5",digest or hashlib.md5(path,usedforsecurity=False).hexdigest())
    if standalone:
        (d/"plate_1.gcode").write_bytes(path)
    return path


def test_audit_prefers_verified_package_and_never_claims_printing(tmp_path):
    payload=fixture(tmp_path)
    r=inspect_slice(tmp_path,nozzle=.4)
    assert r["status"]=="sliced_clean"
    assert r["layers"]==12 and r["support_seconds"]==12
    assert r["nozzle_mm"]==.4 and not r["physical_print_verified"]
    assert r["toolpath_sha256"]==hashlib.sha256(payload).hexdigest()


def test_warning_is_a_cli_blocker_not_a_slicer_crash(tmp_path):
    fixture(tmp_path,warning="Floating regions")
    r=subprocess.run([sys.executable,"-m","colorsplit","a1-evidence",str(tmp_path),"--nozzle",".4"],
                     capture_output=True,text=True)
    assert r.returncode==2 and json.loads(r.stdout)["warning"]=="Floating regions"


def test_reject_wrong_nozzle_and_multicolor(tmp_path):
    fixture(tmp_path,nozzle=.2)
    with pytest.raises(ValueError,match="nozzle"):
        inspect_slice(tmp_path,nozzle=.4)
    fixture(tmp_path,changes=3)
    with pytest.raises(ValueError,match="one-filament"):
        inspect_slice(tmp_path,nozzle=.4)


def test_refuse_disagreement_between_both_gcode_copies(tmp_path):
    fixture(tmp_path)
    (tmp_path/"plate_1.gcode").write_text("; unrelated")
    with pytest.raises(ValueError,match="Standalone"):
        inspect_slice(tmp_path,nozzle=.4)


def test_refuse_stale_internal_digest(tmp_path):
    fixture(tmp_path,digest="0"*32)
    with pytest.raises(ValueError,match="MD5 metadata"):
        inspect_slice(tmp_path,nozzle=.4)
