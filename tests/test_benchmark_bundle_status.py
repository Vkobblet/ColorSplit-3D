from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
from zipfile import ZipFile

import pytest
import trimesh as tr

from colorsplit.engine import Part, Result
from colorsplit.export import write_bundle
from test_export_roundtrip import microscopic_channel

BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"
sys.path.insert(0, str(BENCHMARKS))
try:
    RUN = runpy.run_path(str(BENCHMARKS / "run.py"))["run_case"]
finally:
    sys.path.remove(str(BENCHMARKS))


@pytest.mark.parametrize("both_indexed", [False, True])
def test_benchmark_counts_actual_indexed_fallbacks(monkeypatch, tmp_path, both_indexed):
    source = tmp_path / "input.stl"
    mesh = microscopic_channel()
    # Keep the microscopic gap away from zero after print-pose centering.
    mesh.vertices[mesh.vertices[:, 1] > 1.5, 1] = 20.
    mesh.export(source)
    parts = [Part(mesh, (101, 2, 3), "lower"),
             Part(mesh.copy() if both_indexed else tr.creation.box(), (4, 5, 6), "upper")]
    result = Result({"status": "accepted", "parts": 2, "joints": {"gap_mm_each_side": .25}},
                    mesh, parts, axis=2)

    def simulate_process(args, timeout):
        path = Path(args[args.index("--output") + 1])
        write_bundle(result, path)
        with ZipFile(path) as bundle:
            members = bundle.namelist()
            assert "print/lower.3mf" in members
            assert ("print/upper.3mf" if both_indexed else "print/upper.stl") in members
        return 0, b"", b"", .01, False, None

    monkeypatch.setitem(RUN.__globals__, "process", simulate_process)
    args = SimpleNamespace(colors=2, size=65, timeout=1, output=tmp_path)
    entry = dict(filename=source.name, partition="synthetic-controls", sha256="test-only")
    record = RUN(args, entry, source, "strict")
    assert record["status"] == "exported"
    assert record["part_count"] == 2
    if both_indexed:
        # The STL-only sample runner must never pass indexed 3MF under
        # an .stl name, even when both were valid exports.
        args.bambu = ("not-a-slicer", tmp_path)
        args.bambu_limit = 3
        attempts = RUN.__globals__["bambu_sample"](args, [record])
        assert [x["result"] for x in attempts] == ["not_checked_3mf_in_stl_harness"] * 2


def test_rejects_reference_and_coupon_as_print_payloads():
    helper = RUN.__globals__["verified_print_files"]
    report = {"status": "accepted", "parts": 2, "export_roundtrip": {
        "lower": {"roundtrip": "verified", "format": "3mf"},
        "upper": {"roundtrip": "verified", "format": "stl"},
    }}
    entries = ["print/lower.3mf", "print/upper.stl"]
    assert helper(report, [*entries, "assembly.3mf", "fit-coupon/01.stl"]) == entries
    for bad in ([entries[0], "assembly.3mf"], [*entries, entries[1]], [*entries, "Print/alt.stl"]):
        with pytest.raises(ValueError, match="do not match"):
            helper(report, bad)
