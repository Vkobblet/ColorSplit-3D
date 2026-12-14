"""Measure grouped original assemblies saved by Bambu Studio and OrcaSlicer."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from defusedxml.minidom import parseString
import numpy as np

from audit_authored_color_parts import EPS, exact_box_paths, separate_flat_colors
from audit_native_socket_projects import CASES, inspect_native, registered_shape, save, saved_objects
from colorsplit import body_audit, engine
from colorsplit.io import load_model


def grouped_core(source, target):
    """Rewrite only the build graph of the known core 3MF, not its meshes or colors."""
    part = "3D/3dmodel.model"
    with ZipFile(source) as source_file, ZipFile(target, "x") as out:
        doc = parseString(source_file.read(part))
        ns = doc.documentElement.namespaceURI
        resources, = doc.getElementsByTagNameNS(ns, "resources")
        build, = doc.getElementsByTagNameNS(ns, "build")
        items = list(build.getElementsByTagNameNS(ns, "item"))
        if len(items) != 2 or any(item.hasAttribute("transform") for item in items):
            raise ValueError("fixture needs two original build items without extra transforms")
        parent = doc.createElementNS(ns, "object")
        for k, v in (("id", "4"), ("type", "model"), ("name", "authored-assembly")):
            parent.setAttribute(k, v)
        if any(e.getAttribute("id") == "4" for e in doc.getElementsByTagNameNS(ns, "object")):
            raise ValueError("fixture parent identifier already present")
        nodes = doc.createElementNS(ns, "components")
        for item in items:
            component = doc.createElementNS(ns, "component")
            component.setAttribute("objectid", item.getAttribute("objectid"))
            nodes.appendChild(component)
            build.removeChild(item)
        parent.appendChild(nodes)
        resources.appendChild(parent)
        item = doc.createElementNS(ns, "item")
        item.setAttribute("objectid", "4")
        build.appendChild(item)
        for name in source_file.namelist():
            out.writestr(ZipInfo(name), doc.toxml(encoding="utf-8") if name == part
                         else source_file.read(name))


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
        grouped = output / (case + ".3mf")
        grouped_core(source, grouped)
        group_sha = sha256(grouped.read_bytes()).hexdigest()
        original = separate_flat_colors(load_model(source))
        model = load_model(grouped)
        for before, after in zip(original, separate_flat_colors(model), strict=True):
            if (not np.array_equal(before.vertices, after.vertices)
                    or not np.array_equal(before.faces, after.faces)):
                raise ValueError("the grouped source did not preserve the mesh")
        fit = body_audit.audit(grouped, target_mm=16., check_assembly=True)
        split = engine.split(model, engine.Config(target_mm=16.))
        original_up = exact_box_paths(*original)["+Z"]
        for tag in ("bambu", "orca"):
            for arrange in (False, True):
                archive = save(getattr(args, tag).resolve(), getattr(args, tag+"_presets").resolve(),
                               tag, grouped, output / f"{tag}-{case}-{int(arrange)}", arrange)
                row = inspect_native(archive, group_sha, case, original, tag, arrange, grouped=True)
                _, objects = saved_objects(archive, grouped=True)
                host, insert = objects[0][0], objects[1][0]
                # Remove only common bed translation before the single-precision Boolean.
                shift, _ = registered_shape(original[0], host)
                saved_up = exact_box_paths(host.apply_translation(-shift),
                                           insert.apply_translation(-shift))["+Z"]
                if abs(saved_up-original_up) > EPS:
                    raise ValueError(f"{case} {tag}: grouped axial overlap {saved_up} vs {original_up}")
                row.update(ungrouped_sha256=source_sha,
                           beta_core_source_groups=len(fit["source_groups"]),
                           beta_core_split_reason=split.report.get("reason"),
                           source_axial_overlap_mm3=round(original_up, 6),
                           saved_axial_overlap_mm3=round(saved_up, 6))
                rows.append(row)
    with (output / "summary.csv").open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
