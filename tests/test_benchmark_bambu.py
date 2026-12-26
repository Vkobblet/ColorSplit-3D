import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
import zipfile

import pytest


@pytest.mark.parametrize("entry_point", [("-m", "benchmarks.run"), ("benchmarks/run.py",)])
def test_benchmark_cli_entry_point(entry_point):
    result = subprocess.run(
        [sys.executable, *entry_point, "--help"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert "--input-root" in result.stdout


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


@pytest.mark.parametrize("part_names", [
    ["print/base.stl", "print/top.3mf"],
    ["print/base.3mf", "print/top.3mf"],
    [],
])
def test_benchmark_counts_and_slices_indexed_print_parts(tmp_path, monkeypatch, part_names):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "benchmarks"))
    import run as benchmark

    preset_dir = tmp_path / "presets"
    preset_dir.mkdir()
    (preset_dir / "process.json").write_text("{}")
    payloads = {name: name.encode("ascii") for name in [
        *part_names, "assembly.3mf", "fit-coupon/01.stl",
    ]}
    sliced = []

    def fake_process(cmd, timeout, env=None):
        if env is None:
            output = Path(cmd[cmd.index("--output") + 1])
            with zipfile.ZipFile(output, "w") as bundle:
                bundle.writestr("report.json", '{"status":"accepted"}')
                for name, data in payloads.items():
                    bundle.writestr(name, data)
        else:
            part = Path(cmd[-1])
            sliced.append((part.suffix, part.read_bytes()))
            (part.parent / "plate_1.gcode").write_text("toolpath")
            (part.parent / "result.json").write_text('{"return_code":0,"sliced_plates":[{}]}')
        return 0, b"", b"", 1, False, None

    monkeypatch.setattr(benchmark, "process", fake_process)
    args = SimpleNamespace(
        output=tmp_path, bambu=("unused", preset_dir), bambu_limit=1, size=65, colors=2, timeout=30,
    )
    entry = {"filename": "control.glb", "partition": "synthetic-controls", "sha256": "unused"}
    row = benchmark.run_case(args, entry, tmp_path / "control.glb", "strict")

    assert row["part_count"] == len(part_names)
    assert row["status"] == ("exported" if part_names else "error")
    results = benchmark.bambu_sample(args, [row])
    assert [result["part_file"] for result in results] == part_names
    assert all(result["result"] == "sliced" for result in results)
    assert sliced == [(Path(name).suffix, payloads[name]) for name in part_names]
