from pathlib import Path
import runpy


def audit():
    return runpy.run_path(str(Path(__file__).resolve().parents[1] /
                              "benchmarks" / "audit_authored_color_parts.py"))


def test_identical_print_geometry_has_positive_open_path_but_no_split(tmp_path):
    check = audit()
    glb = check["audit_case"](tmp_path / "open.glb", "open_025")
    three = check["audit_case"](tmp_path / "open.3mf", "open_025")
    assert glb["source_groups"] == glb["audit_candidate_groups"] == 2
    assert three["source_groups"] == 1 and three["audit_candidate_groups"] == 0
    assert glb["diagnostic_certified_order"] != "null"
    for r in (glb, three):
        assert r["static_overlap_mm3"] == 0
        assert r["exact_nominal_free_axes"] == "+Z"
        assert r["split_reason"] == "single_volume_required"
        assert r["split_parts"] == 0


def test_zero_static_overlap_is_not_an_axial_extraction_certificate():
    check = audit()
    host, insert = check["fixture"]("enclosed_vented")
    assert check["engine"]._intersect(host, insert) == 0
    assert all(v > 1 for v in check["exact_box_paths"](host, insert).values())


def test_tangent_and_interference_are_not_equivalent():
    check = audit()
    tangent, i = check["fixture"]("tangent")
    interference, j = check["fixture"]("interfering")
    assert check["exact_box_paths"](tangent, i)["+Z"] < 1e-5
    assert check["exact_box_paths"](interference, j)["+Z"] > 5
    assert check["CASES"]["tangent"][0] == 0  # no fit claim
