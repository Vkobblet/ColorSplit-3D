import hashlib
import json
from zipfile import ZipFile

import pytest
import trimesh

from colorsplit.engine import Part, Result
from colorsplit.export import write_bundle
from colorsplit.no_ams_plan import main, make_plan
from test_export_roundtrip import microscopic_channel


def _bundle(path, fallback=False):
    base = trimesh.creation.box([6, 5, 4]).apply_translation([0, 0, 2])
    if fallback:
        # Keep the 1e-8 mm numerical channel after print-orientation recentering.
        # This is not a physical feature-size recommendation.
        upper = microscopic_channel()
        upper.apply_scale([1, 2, 1])
        upper.vertices[:, 1] += 3
        upper.vertices[upper.vertices[:, 1] == upper.bounds[1, 1], 1] += 4.
    else:
        upper = trimesh.creation.box([4, 3, 5])
    upper.apply_translation([0, 0, 7])
    parts = [Part(base, (246, 119, 137), "01-base"), Part(upper, (104, 162, 246), "02-upper")]
    report = {"schema": 1, "status": "accepted", "parts": 2, "nozzle_mm": .4,
              "joints": {"gap_mm_each_side": .25}}
    return write_bundle(Result(report, base, parts, axis=2), path)


def _rewrite(source, destination, change):
    with ZipFile(source) as src:
        items = dict((item.filename, src.read(item)) for item in src.infolist())
    change(items)
    with ZipFile(destination, "w") as out:
        for name, data in items.items():
            out.writestr(name, data)
    return destination


def test_lists_print_files_spool_colors_and_hashes_from_real_export(tmp_path, capsys):
    bundle = _bundle(tmp_path / "accepted.zip")
    assert main([str(bundle), "--json"]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert [row["filename"] for row in plan["jobs"]] == ["print/01-base.stl", "print/02-upper.stl"]
    assert [row["spool_color_hint"] for row in plan["jobs"]] == ["#F67789", "#68A2F6"]
    assert plan["assembly_reference"] == "assembly.3mf"
    assert not plan["hardware_verified"]
    assert len(plan["fit_coupon_files"]) == 2
    with ZipFile(bundle) as z:
        for row in plan["jobs"]:
            assert row["sha256"] == hashlib.sha256(z.read(row["filename"])).hexdigest()


def test_indexed_fallback_is_the_individual_part_not_assembly(tmp_path):
    plan = make_plan(_bundle(tmp_path / "fallback.zip", True))
    assert plan["jobs"][1]["filename"] == "print/02-upper.3mf"
    assert plan["jobs"][1]["format"] == "3mf"


def test_rejects_missing_extra_and_ambiguous_print_entries(tmp_path):
    src = _bundle(tmp_path / "ok.zip")
    changes = [
        lambda m: m.pop("print/02-upper.stl"),
        lambda m: m.update({"print/02-upper.3mf": m["assembly.3mf"]}),
        lambda m: m.update({"Print/01-Base.STL": m["print/01-base.stl"]}),
        lambda m: m.update({"../part.stl": m["print/01-base.stl"]}),
    ]
    for i, change in enumerate(changes):
        with pytest.raises(ValueError):
            make_plan(_rewrite(src, tmp_path / f"bad{i}.zip", change))


def test_rejects_assembly_substituted_for_indexed_part(tmp_path):
    src = _bundle(tmp_path / "ok-fallback.zip", True)
    def replace(items):
        items["print/02-upper.3mf"] = items["assembly.3mf"]
    with pytest.raises(ValueError, match="not a single part"):
        make_plan(_rewrite(src, tmp_path / "bad-fallback.zip", replace))


def test_refused_report_does_not_emit_jobs(tmp_path, capsys):
    src = _bundle(tmp_path / "ok.zip")
    bad = _rewrite(src, tmp_path / "bad.zip",
                   lambda m: m.update({"report.json": b'{"schema":1,"status":"refused","parts":2}'}))
    assert main([str(bad), "--json"]) == 2
    output = capsys.readouterr()
    assert not output.out
    assert "accepted two-part report" in output.err


def test_public_cli_and_human_output_with_legacy_redirect(tmp_path):
    import os
    import subprocess
    import sys

    src = _bundle(tmp_path / "ok.zip")
    argv = [sys.executable, "-m", "colorsplit", "print-plan", str(src)]
    env = dict(os.environ, PYTHONIOENCODING="ascii")
    human = subprocess.run(argv, env=env, capture_output=True, check=True, timeout=30)
    assert "катушка" in human.stdout.decode("utf-8")
    machine = subprocess.run([*argv, "--json"], env=env, capture_output=True, check=True, timeout=30)
    assert len(json.loads(machine.stdout)["jobs"]) == 2

    (bad := tmp_path / "invalid.zip").write_bytes(b"not a zip")
    failed = subprocess.run([*argv[:-1], str(bad), "--json"], env=env, capture_output=True, timeout=30)
    assert failed.returncode == 2
    assert not failed.stdout
    assert "Не удалось построить план" in failed.stderr.decode("utf-8")


def test_coupon_lists_role_digest_and_clearance_without_measuring(tmp_path, capsys):
    src = _bundle(tmp_path / "ok.zip")
    coupon = make_plan(src)["fit_coupon"]
    assert coupon["status"] == "pair_available"
    assert coupon["nominal_radial_gap_mm"] == .25
    assert coupon["nominal_axial_gap_mm"] is None
    assert coupon["physical_fit_verified"] is False
    assert [r["role"] for r in coupon["parts"]] == ["peg", "socket"]
    with ZipFile(src) as z:
        for row in coupon["parts"]:
            assert row["sha256"] == hashlib.sha256(z.read(row["filename"])).hexdigest()
    assert main([str(src)]) == 0
    human = capsys.readouterr().out
    assert human.index("Сначала пробник") < human.index("print/01-base.stl")
    assert "0.25 мм на сторону (не по диаметру)" in human


@pytest.mark.parametrize(("change", "expected"), [
    (lambda items: [items.pop(f"fit-coupon/{i:02d}.stl") for i in (1, 2)], "not_included"),
    (lambda items: items.pop("fit-coupon/02.stl"), "incomplete_pair"),
    (lambda items: items.update({"fit-coupon/03.stl": items["fit-coupon/02.stl"]}), "unrecognized_pair"),
    (lambda items: items.update({"fit-coupon/02.stl": b""}), "invalid_payload"),
])
def test_bad_coupon_does_not_hide_main_jobs_or_suggest_printing_it(tmp_path, change, expected):
    src = _bundle(tmp_path / "ok.zip")
    plan = make_plan(_rewrite(src, tmp_path / "modified.zip", change))
    assert len(plan["jobs"]) == 2
    assert plan["fit_coupon"] == {"status": expected, "parts": [], "physical_fit_verified": False}


@pytest.mark.parametrize(("warning", "status"), [
    ("Texture color uses the UV centroid of each triangle; texture details smaller than a triangle can be lost.",
     "unmeasured_beyond_triangle_centers"),
    ("Diffuse textures are sampled once per triangle at the UV centroid; details smaller than a triangle can be lost.",
     "unmeasured_beyond_triangle_centers"),
    ("Missing glTF image: strawberry.png", "unmeasured_texture_import_limited"),
    ("Unsupported material image: fruit.png", "unmeasured_texture_import_limited"),
    ("glTF scene coordinates converted from meters/Y-up to millimeters/Z-up.", "not_reported"),
])
def test_legacy_texture_score_is_reported_without_claiming_uv_verification(tmp_path, capsys, warning, status):
    src = _bundle(tmp_path / "ok.zip")
    def add_color_report(archive):
        report = json.loads(archive["report.json"])
        report.update(strategy="axial-two-piece", score=1,
                      color_metric="min(cluster area agreement, sampled RGB distance <=24); only two output colors",
                      warnings=[warning])
        archive["report.json"] = json.dumps(report).encode()
    file = _rewrite(src, tmp_path / "colors.zip", add_color_report)
    assert make_plan(file)["color_check"] == {
        "scope": "sampled_face_colors", "reported_score_fraction": 1.0,
        "texture_detail_status": status, "independently_verified": False,
    }
    assert main([str(file)]) == 0
    human = capsys.readouterr().out
    assert "по выборке цветов граней: 100%" in human
    assert ("только в центрах треугольников" in human) == (status == "unmeasured_beyond_triangle_centers")
    assert ("считалась не полностью" in human) == (status == "unmeasured_texture_import_limited")
    assert warning not in human


def test_unknown_score_schema_is_not_interpreted(tmp_path):
    src = _bundle(tmp_path / "ok.zip")
    def unknown_metric(archive):
        report = json.loads(archive["report.json"])
        report.update(strategy="unknown", score=1, warnings="not an array")
        archive["report.json"] = json.dumps(report).encode()
    file = _rewrite(src, tmp_path / "unknown.zip", unknown_metric)
    assert make_plan(file)["color_check"] == {
        "scope": "not_reported", "reported_score_fraction": None,
        "texture_detail_status": "not_reported", "independently_verified": False,
    }
