"""Audit real slicer-native saves of original socket assemblies, without slicing."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from zipfile import ZipFile

from defusedxml import ElementTree as ET
import numpy as np
from scipy.spatial import cKDTree
import trimesh

from audit_authored_color_parts import COLORS, separate_flat_colors
from colorsplit import body_audit, engine
from colorsplit.io import load_model


CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
CASES = ("open_025", "enclosed_vented")


def transform(raw):
    a = np.fromstring(raw, sep=" ")
    if len(a) != 12 or not np.isfinite(a).all():
        raise ValueError("fixture requires a finite 3MF transform")
    m = np.eye(4)
    m[:3] = a.reshape(4, 3).T
    if not np.allclose(m[:3, :3], np.eye(3), atol=1e-8, rtol=0):
        raise ValueError("fixture requires translation-only placement")
    return m


def saved_objects(path, *, grouped=False):
    """Read only the native output forms emitted for these locally built fixtures."""
    with ZipFile(path) as project:
        model = ET.fromstring(project.read("3D/3dmodel.model"))
        cfg = ET.fromstring(project.read("Metadata/model_settings.config"))
        meta = {m.attrib["name"]: m.text for m in model.findall(CORE+"metadata")}
        palette = json.loads(project.read("Metadata/project_settings.config"))["filament_colour"]
        if model.get("unit") != "millimeter" or len(project.namelist()) > 20:
            raise ValueError("unexpected fixture archive")
        if any(name.endswith(".gcode") for name in project.namelist()):
            raise ValueError("expected a save-only project")
        objects = {}
        items = model.findall(f"{CORE}build/{CORE}item")
        if len(items) != (1 if grouped else 2):
            raise ValueError("unexpected build-item count")
        for item in items:
            ident = item.attrib["objectid"]
            node = model.find(f'{CORE}resources/{CORE}object[@id="{ident}"]')
            settings = cfg.find(f'object[@id="{ident}"]')
            components = node.findall(f"{CORE}components/{CORE}component")
            if len(components) != (2 if grouped else 1):
                raise ValueError("unexpected component count")
            for component in components:
                target = component.attrib[PROD+"path"].lstrip("/")
                if Path(target).parent.as_posix() != "3D/Objects":
                    raise ValueError("unexpected fixture child model")
                child = ET.fromstring(project.read(target))
                sub = component.attrib["objectid"]
                mesh = child.find(f'{CORE}resources/{CORE}object[@id="{sub}"]/{CORE}mesh')
                vertices = [[float(v.attrib[k]) for k in "xyz"]
                            for v in mesh.findall(f"{CORE}vertices/{CORE}vertex")]
                faces = [[int(t.attrib[k]) for k in ("v1", "v2", "v3")]
                         for t in mesh.findall(f"{CORE}triangles/{CORE}triangle")]
                moved = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
                moved.apply_transform(transform(item.attrib["transform"]) @
                                      transform(component.attrib["transform"]))
                part = settings.find(f'part[@id="{sub}"]')
                key = "source_volume_id" if grouped else "source_object_id"
                index = int(part.find(f'metadata[@key="{key}"]').attrib["value"])
                if index in objects or not engine._one(moved):
                    raise ValueError("fixture expected two independently closed parts")
                slot_meta = part.find('metadata[@key="extruder"]')
                if slot_meta is None:
                    slot_meta = settings.find('metadata[@key="extruder"]')
                slot = int(slot_meta.attrib["value"])
                color = palette[slot-1].upper() if 1 <= slot <= len(palette) else None
                objects[index] = (moved, slot, color)
    if set(objects) != {0, 1}:
        raise ValueError("fixture did not retain both source part IDs")
    return meta.get("OrcaSlicer") or meta["Application"], objects


def registered_shape(original, placed):
    """Measure observed translation only; centered shape must remain the same."""
    delta = placed.bounds.mean(axis=0) - original.bounds.mean(axis=0)
    expected = original.vertices + delta
    error = max(cKDTree(expected).query(placed.vertices)[0].max(),
                cKDTree(placed.vertices).query(expected)[0].max())
    if (len(original.faces) != len(placed.faces) or error > 2e-5
            or abs(original.volume - placed.volume) > .001):
        raise ValueError("slicer save altered the known fixture geometry")
    return delta, error


def save(app, presets, slicer, source, output, arrange):
    output.mkdir()
    home = output / "home"
    home.mkdir()
    prefix = "0.4-" if slicer == "orca" else ""
    def file(name):
        return presets / (prefix + name + ".json")

    with (output / "stdout.txt").open("w") as out, (output / "stderr.txt").open("w") as err:
        subprocess.run([str(app), "--datadir", str(home), "--load-settings",
                        f"{file('machine')};{file('process')}", "--load-filaments",
                        f"{file('filament')};{file('filament')}", "--orient", "0", "--arrange",
                        str(int(arrange)), "--export-3mf", "project.3mf", "--outputdir",
                        str(output), str(source)], cwd=output, stdout=out, stderr=err,
                       env=dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home)),
                       timeout=65, check=True)
    return output / "project.3mf"


def inspect_native(path, source_sha, case, original, slicer, arrange, *, grouped=False):
    version, objects = saved_objects(path, grouped=grouped)
    (host, left_slot, left_rgb), (insert, right_slot, right_rgb) = (objects[i] for i in range(2))
    host_shift, host_error = registered_shape(original[0], host)
    insert_shift, insert_error = registered_shape(original[1], insert)
    try:
        load_model(path)
    except ValueError as exc:
        if str(exc) != "Cross-file 3MF components are unsupported":
            raise
        refusal = str(exc)
    else:
        raise ValueError("beta behavior changed; re-audit the newly accepted input")
    relative = insert_shift-host_shift
    expected = tuple("#%02X%02X%02X" % color for color in COLORS)
    return dict(case=case, slicer=slicer, version=version, arrange=arrange, source_sha256=source_sha,
                native_sha256=sha256(path.read_bytes()).hexdigest(), closed_meshes=2,
                max_centered_vertex_delta_mm=round(max(host_error, insert_error), 7),
                relative_dx_mm=round(relative[0], 5), relative_dy_mm=round(relative[1], 5),
                relative_dz_mm=round(relative[2], 5),
                authored_overlap_mm3=round(engine._intersect(*original), 6),
                saved_overlap_mm3=round(engine._intersect(host, insert), 6),
                saved_host_slot=left_slot, saved_insert_slot=right_slot, saved_host_rgb=left_rgb,
                saved_insert_rgb=right_rgb,
                exact_source_rgb_matches=sum(a == b for a,b in zip(expected, (left_rgb,right_rgb))),
                beta_native_refusal=refusal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cases", "bambu", "bambu-presets", "orca", "orca-presets", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    with Path(__file__).with_name("authored_color_parts_results.csv").open(newline="", encoding="utf-8") as file:
        known = {(r["case"], r["format"]): r["source_sha256"] for r in csv.DictReader(file)}
    rows = []
    for case in CASES:
        source = (args.cases / (case + ".3mf")).resolve()
        source_sha = sha256(source.read_bytes()).hexdigest()
        if source_sha != known[case, "3mf"]:
            raise ValueError("source fixture differs from manifest")
        original = separate_flat_colors(load_model(source))
        info = body_audit.audit(source, target_mm=16., check_assembly=True)
        for tag in ("bambu", "orca"):
            for arrange in (False, True):
                archive = save(getattr(args, tag).resolve(), getattr(args, tag+"_presets").resolve(),
                               tag, source, output / f"{tag}-{case}-{int(arrange)}", arrange)
                row = inspect_native(archive, source_sha, case, original, tag, arrange)
                row["beta_core_source_groups"] = len(info["source_groups"])
                rows.append(row)
    with (output / "summary.csv").open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
