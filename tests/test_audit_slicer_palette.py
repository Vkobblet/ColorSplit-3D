import json
from pathlib import Path
import runpy
from zipfile import ZipFile

import pytest

module = runpy.run_path(str(Path(__file__).resolve().parents[1]
                            / "benchmarks/audit_slicer_palette.py"))
compare = module["compare"]
SOURCE = """<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
<resources><basematerials id="1"><base displaycolor="#F67789"/>
<base displaycolor="#68A2F6ff"/></basematerials>
<object id="2" name="base" pid="1" pindex="0"><mesh/></object>
<object id="3" name="upper" pid="1" pindex="1"><mesh/></object>
</resources><build><item objectid="2"/><item objectid="3"/></build></model>"""


def make_source(tmp_path, model=SOURCE):
    path = tmp_path / "source.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", model)
    return path


def make_project(tmp_path, colors, names_slots=(("base.stl", 1), ("upper", 2)), *, override=None):
    nodes = []
    for name, slot in names_slots:
        part_meta = (f'<metadata key="extruder" value="{override}"/>' if override is not None
                     and name == "upper" else "")
        slot_meta = f'<metadata key="extruder" value="{slot}"/>' if slot is not None else ""
        nodes.append(f'<object><metadata key="name" value="{name}"/>{slot_meta}'
                     f'<part subtype="normal_part">{part_meta}</part></object>')
    path = tmp_path / "project.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("Metadata/model_settings.config", "<config>"+"".join(nodes)+"</config>")
        archive.writestr("Metadata/project_settings.config", json.dumps({"filament_colour": colors}))
    return path


def test_reordered_objects_and_slots_preserve_actual_colors(tmp_path):
    p = make_project(tmp_path, ["#68a2f6", "#F67789"], (("upper", 1), ("base.stl", 2)))
    result = compare(make_source(tmp_path), p)
    assert result["rgb_matches"] == result["expected_parts"] == 2
    assert result["color_classes_match_slot_classes"]


def test_distinct_slots_do_not_prove_correct_or_known_rgb(tmp_path):
    result = compare(make_source(tmp_path), make_project(tmp_path, ["#00AE42"]))
    assert result["color_classes_match_slot_classes"]
    assert result["rgb_matches"] == 0
    assert [row["rgb_status"] for row in result["parts"]] == ["different", "palette_missing"]


def test_effective_part_slot_override_can_collapse_colors(tmp_path):
    p = make_project(tmp_path, ["#F67789", "#68A2F6"], override=1)
    result = compare(make_source(tmp_path), p)
    assert result["rgb_matches"] == 1
    assert not result["color_classes_match_slot_classes"]


def test_missing_unknown_and_extra_parts_are_not_a_success(tmp_path):
    p = make_project(tmp_path, ["#F67789"], (("base", None), ("insert", 1)))
    result = compare(make_source(tmp_path), p)
    assert result["color_classes_match_slot_classes"] is None
    assert result["extra_project_parts"] == ["insert"]
    assert [row["rgb_status"] for row in result["parts"]] == ["slot_unknown", "part_missing"]


def test_ambiguous_names_and_per_face_paint_are_rejected(tmp_path):
    source = make_source(tmp_path)
    p = make_project(tmp_path, ["#F67789"], (("base", 1), ("base.stl", 2)))
    with pytest.raises(ValueError, match="ambiguous"):
        compare(source, p)
    source = make_source(tmp_path, SOURCE.replace("<mesh/>", '<mesh><triangles>'
                                     '<triangle pid="1" p1="0"/></triangles></mesh>', 1))
    with pytest.raises(ValueError, match="single base material"):
        compare(source, p)
