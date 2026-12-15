import csv
from hashlib import sha256
from pathlib import Path
import runpy
from zipfile import ZipFile

import pytest


BENCH = Path(__file__).resolve().parents[1] / "benchmarks"


def test_fit_trial_is_reproducible_has_only_reviewed_stls_and_rejects_mismatches(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(BENCH))
    module = runpy.run_path(str(BENCH / "package_tapered_fit_trial.py"))
    pack = module["package"]
    staged = tmp_path / "coupons"
    staged.mkdir()
    # Test the byte-verification contract independently of platform-specific
    # convex hull triangulation. Real evidence stays pinned in production.
    synthetic = tmp_path / "fixture-repo" / "benchmarks"
    guides = synthetic / "fit-trial"
    guides.mkdir(parents=True)
    (synthetic.parent / "LICENSE").write_bytes((BENCH.parent / "LICENSE").read_bytes())
    for name in ("START-EN.md", "START-RU.md"):
        (guides / name).write_bytes((BENCH / "fit-trial" / name).read_bytes())
    digests = {}
    for part in module["PARTS"]:
        data = ("test-only payload: " + part).encode("ascii")
        (staged / (part + ".stl")).write_bytes(data)
        digests[part] = sha256(data).hexdigest()
    for name in module["RECORDS"]:
        with (synthetic / name).open("w", newline="", encoding="utf-8") as file:
            fields = ("part", "nozzle_mm", "supports", "status", "supplied_input_sha256")
            writer = csv.writer(file)
            writer.writerow(fields)
            for part, nozzle, support in sorted(module["JOBS"]):
                writer.writerow((part, nozzle, support, "sliced_clean", digests[part]))
    monkeypatch.setitem(pack.__globals__, "ROOT", synthetic)
    first, second = tmp_path / "first.zip", tmp_path / "second.zip"
    pack(staged, first)
    pack(staged, second)
    assert first.read_bytes() == second.read_bytes()
    with ZipFile(first) as z:
        assert z.testzip() is None
        files = set(z.namelist())
        assert len(files) == len(z.namelist()) == 10
        assert {n for n in files if n.startswith("models/")} == {
            "models/pin.stl", "models/socket-flat-0.25.stl", "models/socket-cone45-0.25.stl"
        }
        assert not any(n.lower().endswith((".gcode", ".3mf", ".exe")) for n in files)
        checks = [line.split("  ", 1) for line in z.read("SHA256SUMS.txt").decode("ascii").splitlines()]
        assert {name for _, name in checks} == files - {"SHA256SUMS.txt"}
        for digest, name in checks:
            assert sha256(z.read(name)).hexdigest() == digest
        obs = list(csv.DictReader(z.read("observations.csv").decode("utf-8").splitlines()))
        assert len(obs) == 2 and all(None not in row for row in obs)
        assert not any(row["fully_seated"] or row["visible_sag"] for row in obs)
        assert b"not a verified physical fit" in z.read("START-EN.md")
    with pytest.raises(FileExistsError):
        pack(staged, first)
    (staged / "pin.stl").write_bytes(b"changed")
    bad = tmp_path / "bad.zip"
    with pytest.raises(ValueError, match="verified source"):
        pack(staged, bad)
    assert not bad.exists()
