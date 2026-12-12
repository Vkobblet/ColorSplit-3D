"""Compare ColorSplit assembly colors to assignments in a Bambu/Orca project export.

This deliberately audits whole, single-material parts only, not painted faces or
physical filament. Names must match (a local .stl/.3mf suffix is ignored).
"""

import argparse
import itertools
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def _member(archive, name, limit):
    rows = [row for row in archive.infolist() if row.filename == name]
    if len(rows) != 1 or rows[0].file_size > limit:
        raise ValueError(f"missing, ambiguous or oversized member: {name}")
    return archive.read(rows[0])


def _color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[\dA-Fa-f]{6}(?:[\dA-Fa-f]{2})?", value,
                                                     re.ASCII):
        raise ValueError(f"unsupported color value: {value!r}")
    value = value.upper()
    return value[:7] if len(value) == 9 and value.endswith("FF") else value


def _name(value):
    if not value:
        raise ValueError("object has no name")
    return re.sub(r"\.(stl|3mf)$", "", value, flags=re.I)


def _unique(rows, key, value):
    if key in rows:
        raise ValueError(f"ambiguous name or ID: {key}")
    rows[key] = value


def source_palette(path):
    with ZipFile(path) as archive:
        root = ET.fromstring(_member(archive, "3D/3dmodel.model", 128 * 1024**2))
    palettes = {}
    objects = {}
    for family in root.findall("./{*}resources/{*}basematerials"):
        _unique(palettes, family.attrib["id"], [
            _color(base.attrib["displaycolor"]) for base in family.findall("./{*}base")
        ])
    for obj in root.findall("./{*}resources/{*}object"):
        _unique(objects, obj.attrib["id"], obj)
    result = {}
    for item in root.findall("./{*}build/{*}item"):
        obj = objects[item.attrib["objectid"]]
        mesh = obj.find("./{*}mesh")
        if mesh is None or any({"pid", "p1", "p2", "p3"} & face.attrib.keys()
                               for face in mesh.findall("./{*}triangles/{*}triangle")):
            raise ValueError("expected single base material on each directly built mesh")
        pid = obj.get("pid")
        pindex = int(obj.get("pindex", "-1"))
        if pid not in palettes or not 0 <= pindex < len(palettes[pid]):
            raise ValueError("object material index is missing or out of range")
        _unique(result, _name(obj.get("name")), palettes[pid][pindex])
    if not result:
        raise ValueError("no named model parts")
    return result


def _meta(element, key):
    rows = element.findall(f"./metadata[@key='{key}']")
    if len(rows) > 1:
        raise ValueError(f"duplicate object metadata: {key}")
    return rows[0].get("value") if rows else None


def project_assignments(path):
    with ZipFile(path) as archive:
        config = ET.fromstring(_member(archive, "Metadata/model_settings.config", 8 * 1024**2))
        project = json.loads(_member(archive, "Metadata/project_settings.config", 8 * 1024**2))
    colors = project.get("filament_colour", [])
    if not isinstance(colors, list):
        raise ValueError("expected a list of filament colors")
    result = {}
    for obj in config.findall("./object"):
        parts = obj.findall("./part")
        if len(parts) != 1 or parts[0].get("subtype") != "normal_part":
            raise ValueError("expected one normal slicer part per object")
        label = _name(_meta(obj, "name"))
        if ((declared_name := _meta(parts[0], "name")) is not None
                and _name(declared_name) != label):
            raise ValueError("object and part names disagree")
        effective = _meta(parts[0], "extruder") or _meta(obj, "extruder")
        slot = int(effective) if effective is not None else None
        if slot is not None and slot < 1:
            raise ValueError(f"invalid slot for {label}")
        _unique(result, label, slot)
    return result, [_color(color) if color else None for color in colors]


def compare(source, project):
    expected = source_palette(source)
    slots, colors = project_assignments(project)
    rows = []
    for label, wanted in sorted(expected.items()):
        slot = slots.get(label)
        found = colors[slot - 1] if slot is not None and slot <= len(colors) else None
        state = ("part_missing" if label not in slots else "slot_unknown" if slot is None
                 else "palette_missing" if found is None else "match" if found == wanted else "different")
        rows.append(dict(part=label, expected_rgb=wanted, filament_slot=slot,
                         project_rgb=found, rgb_status=state))
    extra = sorted(slots.keys() - expected.keys())
    complete_slots = not extra and all(row["filament_slot"] is not None for row in rows)
    # Distinct output indices are necessary, but don't establish correct RGB.
    groups = (all((a["expected_rgb"] == b["expected_rgb"]) ==
                  (a["filament_slot"] == b["filament_slot"])
                  for a, b in itertools.combinations(rows, 2)) if complete_slots else None)
    return dict(parts=rows, expected_parts=len(expected),
                rgb_matches=sum(row["rgb_status"] == "match" for row in rows),
                color_classes_match_slot_classes=groups, extra_project_parts=extra)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.project)))


if __name__ == "__main__":
    main()
