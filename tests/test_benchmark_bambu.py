import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

import pytest


@pytest.mark.parametrize("evidence", ["missing", "invalid", "no_plate", "empty_toolpath", "valid"])
def test_bambu_sample_requires_slice_evidence(tmp_path, monkeypatch, evidence):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "benchmarks"))
    import run as benchmark

    preset_dir = tmp_path / "presets"
    preset_dir.mkdir()
    (preset_dir / "process.json").write_text("{}")
    with zipfile.ZipFile(tmp_path / "control.zip", "w") as bundle:
        bundle.writestr("print/base.stl", "fixture")
    rows = [{
        "filename": "control.glb", "partition": "synthetic-controls", "mode": "strict",
        "status": "exported", "geometry_files": ["print/base.stl"], "bundle": "control.zip",
    }]

    def fake_process(cmd, timeout, env):
        output = Path(cmd[cmd.index("--outputdir") + 1])
        (output / "plate_1.gcode").write_text("" if evidence == "empty_toolpath" else "toolpath")
        if evidence == "invalid":
            (output / "result.json").write_text("null")
        elif evidence != "missing":
            plates = [] if evidence == "no_plate" else [{
                "objects": [{"name": "part.stl"}], "total_predication": 10,
                "filaments": [{"total_used_g": 2}], "warning_message": "",
            }]
            (output / "result.json").write_text(json.dumps({"return_code": 0, "sliced_plates": plates}))
        return 0, b"", b"", 1, False, None

    monkeypatch.setattr(benchmark, "process", fake_process)
    args = SimpleNamespace(bambu=("unused", preset_dir), output=tmp_path, bambu_limit=1)
    result, = benchmark.bambu_sample(args, rows)

    if evidence == "valid":
        assert result["result"] == "sliced"
        assert result["estimate_seconds"] == 10
        assert result["estimated_grams"] == 2
        assert result["gcode_sha256"]
    else:
        assert result["result"] == "failed"
        assert result["reason"]
        assert result["gcode_sha256"] is None
    assert not list(tmp_path.rglob("*.gcode"))
