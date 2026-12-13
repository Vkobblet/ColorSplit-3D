"""Read a ColorSplit ZIP and list one print job per part/filament."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

from defusedxml import ElementTree as XML
from defusedxml.common import DefusedXmlException

_MAX_DATA = 256 * 1024**2
_MAX_3MF = 32 * 1024**2
_CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
_RGB = re.compile(r"#[0-9A-Fa-f]{6}")


def _members(archive):
    names = {}
    folded = set()
    for entry in archive.infolist():
        name = entry.filename
        if name.casefold() in folded:
            raise ValueError(f"duplicate archive member: {name}")
        if (len(name) > 160 or not re.fullmatch(r"[A-Za-z0-9_./\[\]-]+", name)
                or any(x in ("", ".", "..") for x in name.split("/"))):
            raise ValueError("unexpected archive path")
        names[name] = entry
        folded.add(name.casefold())
    if not names or len(names) > 24 or sum(x.file_size for x in names.values()) > _MAX_DATA:
        raise ValueError("archive exceeds the print plan limits")
    return names


def _read(archive, names, name, maximum):
    entry = names.get(name)
    if entry is None or not 0 < entry.file_size <= maximum:
        raise ValueError(f"missing, empty or oversized file: {name}")
    return archive.read(entry)


def _palette(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        model = _read(archive, _members(archive), "3D/3dmodel.model", _MAX_3MF)
    root = XML.fromstring(model)
    if root.tag != _CORE + "model" or root.get("unit") != "millimeter":
        raise ValueError("expected ColorSplit's millimeter 3MF")
    resources = root.find(_CORE + "resources")
    build = root.find(_CORE + "build")
    if resources is None or build is None:
        raise ValueError("3MF is missing its resources or build")
    materials = resources.findall(_CORE + "basematerials")
    if len(materials) != 1:
        raise ValueError("expected one assembly base-material table")
    table = materials[0]
    colors = table.findall(_CORE + "base")
    objects = resources.findall(_CORE + "object")
    by_id = {obj.get("id"): obj for obj in objects}
    items = build.findall(_CORE + "item")
    if (len(by_id) != len(objects) or not 1 <= len(objects) <= 2 or len(items) != len(objects)
            or len(colors) != len(objects) or None in by_id):
        raise ValueError("unexpected 3MF part list")
    result = {}
    for item in items:
        obj = by_id.get(item.get("objectid"))
        if obj is None or obj.get("pid") != table.get("id"):
            raise ValueError("missing 3MF object or material binding")
        name, index = obj.get("name", ""), int(obj.get("pindex", "-1"))
        mesh = obj.find(_CORE + "mesh")
        if (not _NAME.fullmatch(name) or name in result or not 0 <= index < len(colors)
                or mesh is None or any({"pid", "p1", "p2", "p3"} & face.attrib.keys()
                                       for face in mesh.findall(f"./{_CORE}triangles/{_CORE}triangle"))):
            raise ValueError("expected unique, whole-part colors")
        color = colors[index].get("displaycolor", "")
        if colors[index].get("name") != name or not _RGB.fullmatch(color):
            raise ValueError("3MF palette does not match the part")
        result[name] = color.upper()
    return result


def _sha(archive, member):
    if not member.file_size:
        raise ValueError(f"empty print file: {member.filename}")
    digest = hashlib.sha256()
    with archive.open(member) as file:
        while chunk := file.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


_COUPON = (("fit-coupon/01.stl", "peg"), ("fit-coupon/02.stl", "socket"))
_MAX_COUPON = 4 * 1024**2


def _nominal_gap(value):
    # bool and textual values are not numeric report fields; a range comparison
    # excludes NaN and infinity without guessing a physical tolerance.
    if type(value) in (float, int) and .1 <= value <= .4:
        return float(value)
    return None


def _coupon_plan(archive, names, report):
    expected = {name for name, _ in _COUPON}
    entries = {name for name in names if name.casefold().startswith("fit-coupon/")}
    # Preserve the main print plan for older or incomplete exports, but never
    # suggest printing an unidentified or partial pair.
    if not entries:
        return {"status": "not_included", "parts": [], "physical_fit_verified": False}
    if not entries <= expected:
        return {"status": "unrecognized_pair", "parts": [], "physical_fit_verified": False}
    if entries != expected:
        return {"status": "incomplete_pair", "parts": [], "physical_fit_verified": False}
    if any(not 84 <= names[name].file_size <= _MAX_COUPON for name in expected):
        return {"status": "invalid_payload", "parts": [], "physical_fit_verified": False}
    joints = report.get("joints")
    joints = joints if isinstance(joints, dict) else {}
    return {"status": "pair_available", "physical_fit_verified": False,
            "parts": [{"filename": name, "role": role, "sha256": _sha(archive, names[name])}
                      for name, role in _COUPON],
            "nominal_radial_gap_mm": _nominal_gap(joints.get("gap_mm_each_side")),
            "nominal_axial_gap_mm": _nominal_gap(joints.get("gap_mm_axial"))}



_TEXTURE_SAMPLE_MARKERS = ("Texture color uses the UV centroid", "Diffuse textures are sampled")
_TEXTURE_LIMIT_MARKERS = (
    "Material image has no supported texture coordinates",
    "PLY external texture maps", "Missing glTF image:", "Missing material texture:",
    "Unsupported material image:",
)


def _color_check(report):
    """Describe what a legacy split report measured, without endorsing its score."""
    metric = report.get("color_metric")
    sampled_face_metric = (report.get("strategy") == "axial-two-piece"
                           and metric == "min(cluster area agreement, sampled RGB distance <=24); only two output colors")
    score = report.get("score")
    score = float(score) if sampled_face_metric and type(score) in (float, int) and 0 <= score <= 1 else None
    warnings = report.get("warnings")
    warnings = [w for w in warnings if isinstance(w, str)] if isinstance(warnings, list) else []
    if any(w.startswith(_TEXTURE_LIMIT_MARKERS) for w in warnings):
        texture = "unmeasured_texture_import_limited"
    elif any(w.startswith(_TEXTURE_SAMPLE_MARKERS) for w in warnings):
        texture = "unmeasured_beyond_triangle_centers"
    else:
        texture = "not_reported"
    return {"scope": "sampled_face_colors" if score is not None else "not_reported",
            "reported_score_fraction": score, "texture_detail_status": texture,
            "independently_verified": False}



def make_plan(bundle: Path, *, wall_risk_nozzle: float | None = None):
    """Match print files, the accepted report and assembly colors; never extract them."""
    if wall_risk_nozzle is not None and wall_risk_nozzle not in (.2, .4):
        raise ValueError("use a 0.2 or 0.4 mm nozzle")
    if bundle.stat().st_size > _MAX_DATA:
        raise ValueError("ZIP exceeds the print plan size limit")
    with zipfile.ZipFile(bundle) as archive:
        names = _members(archive)
        report = json.loads(_read(archive, names, "report.json", 1024**2))
        if (not isinstance(report, dict) or report.get("schema") != 1
                or report.get("status") != "accepted" or report.get("parts") != 2):
            raise ValueError("print plan requires a supported accepted two-part report")
        colors = _palette(_read(archive, names, "assembly.3mf", _MAX_3MF))
        checks = report.get("export_roundtrip")
        if not isinstance(checks, dict) or set(checks) != set(colors) or len(colors) != 2:
            raise ValueError("split report and assembly list different parts")
        jobs = []
        for name, color in sorted(colors.items()):
            check = checks[name]
            if (not isinstance(check, dict) or check.get("roundtrip") != "verified"
                    or check.get("format") not in ("stl", "3mf")):
                raise ValueError(f"no supported verified payload in report for {name}")
            fmt = check["format"]
            file = f"print/{name}.{fmt}"
            if file not in names:
                raise ValueError(f"missing print file: {file}")
            if fmt == "3mf" and _palette(_read(archive, names, file, _MAX_3MF)) != {name: color}:
                raise ValueError(f"indexed print file is not a single part matching {name}")
            job = dict(job=len(jobs) + 1, part=name, filename=file, format=fmt,
                       spool_color_hint=color, sha256=_sha(archive, names[file]))
            if wall_risk_nozzle is not None:
                from . import wall_risk
                if fmt != "stl":
                    geometry = {"status": "not_checked_format", "nozzle_mm": wall_risk_nozzle}
                elif names[file].file_size > wall_risk.MAX_STL_BYTES:
                    geometry = {"status": "not_checked_size_limit", "nozzle_mm": wall_risk_nozzle}
                else:
                    geometry = wall_risk.assess_stl(_read(archive, names, file, wall_risk.MAX_STL_BYTES),
                                                    wall_risk_nozzle)
                job["wall_risk"] = geometry
            jobs.append(job)
        if {n for n in names if n.lower().startswith("print/")} != {job["filename"] for job in jobs}:
            raise ValueError("unexpected extra print file; refusing an ambiguous plan")
        return dict(schema=1, mode="single_spool_separate_jobs", jobs=jobs,
                    assembly_reference="assembly.3mf", assembly_guide="assembly.svg" if "assembly.svg" in names else None,
                    fit_coupon_files=sorted(n for n in names if re.fullmatch(r"fit-coupon/\d{2}\.stl", n)),
                    fit_coupon=_coupon_plan(archive, names, report),
                    color_check=_color_check(report),
                    nozzle_hint_mm=report.get("nozzle_mm") if report.get("nozzle_mm") in (0.2, 0.4) else None,
                    hardware_verified=False)


def _text(plan):
    lines = ["Печать без AMS/CFS: отдельное задание для каждой детали."]
    color = plan["color_check"]
    score = color["reported_score_fraction"]
    if score is not None:
        score_pct = f"{100 * score:.2f}".rstrip("0").rstrip(".").replace(".", ",")
        lines.append(f"Совпадение по выборке цветов граней: {score_pct}%.")
    texture = color["texture_detail_status"]
    if texture == "unmeasured_beyond_triangle_centers":
        lines.append("Цвет текстуры проверялся только в центрах треугольников. Детали между ними могли пропасть.")
    elif texture == "unmeasured_texture_import_limited":
        lines.append("Текстура считалась не полностью. Сравните цвета с исходной моделью перед печатью.")
    coupon = plan["fit_coupon"]
    if coupon["status"] == "pair_available":
        peg, socket = (part["filename"] for part in coupon["parts"])
        lines.append(f"Сначала пробник: {peg} (штифт) и {socket} (гнездо).")
        radial, axial = coupon["nominal_radial_gap_mm"], coupon["nominal_axial_gap_mm"]
        if radial is not None:
            lines.append(f"Зазор по отчёту: {radial:g} мм на сторону (не по диаметру).")
        if axial is not None:
            lines.append(f"Зазор по глубине гнезда: {axial:g} мм.")
        lines.append("Печатайте пробник тем же пластиком и профилем. Соединяйте без усилия.")
    elif coupon["status"] == "not_included":
        lines.append("В архиве нет пробника посадки.")
    else:
        lines.append("Пара файлов пробника неполная или не распознана. Не используйте её для проверки.")
    for row in plan["jobs"]:
        lines.append(f'{row["job"]}. {row["filename"]} → катушка примерно {row["spool_color_hint"]}')
        wall = row.get("wall_risk")
        if wall:
            status = wall["status"]
            if status == "potential_thin_feature":
                section = max(wall["flagged_sections"], key=lambda x: x["patch_area_mm2"])
                lines.append(f'   Сопло {wall["nozzle_mm"]:g} мм: возможна потеря тонких деталей. '
                             f'Проверьте слой около Z={section["z_mm"]:g} мм в слайсере.')
            elif status == "no_flag_in_samples":
                lines.append("   На выборочных сечениях риск не найден. Проверьте нарезку.")
            elif status == "incomplete_no_flag":
                lines.append("   Проверка сечений неполная. Проверьте нарезку.")
            elif status == "not_checked_format":
                lines.append("   Проверка тонких деталей пока доступна только для STL.")
            else:
                lines.append("   Не удалось проверить тонкие элементы. Проверьте нарезку.")
    lines.extend(["Цвет указан как образец, не как назначение слота.",
                  "Сборочный assembly.3mf не отправляйте на печать: он показывает положение деталей.",
                  "Проверьте опоры в слайсере. План не подтверждает физическую посадку."])
    return "\n".join(lines)


def _print(text, stream):
    encoding = getattr(stream, "encoding", None)
    if encoding and hasattr(stream, "buffer"):
        try:
            # stderr may silently escape text instead of raising on print.
            text.encode(encoding, errors="strict")
        except UnicodeEncodeError:
            stream.flush()
            stream.buffer.write((text + "\n").encode("utf-8"))
            stream.buffer.flush()
            return
    print(text, file=stream)


def add_arguments(parser):
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--json", action="store_true", help="emit the plan as JSON instead of readable text")
    parser.add_argument("--wall-risk", type=float, choices=(.2, .4), metavar="NOZZLE_MM",
                        help="screen sampled STL sections for narrow features (0.2 or 0.4; not slicing)")


def run(args):
    try:
        plan = make_plan(args.bundle, wall_risk_nozzle=args.wall_risk)
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, XML.ParseError, DefusedXmlException) as exc:
        _print(f"Не удалось построить план: {exc}", sys.stderr)
        return 2
    _print(json.dumps(plan, ensure_ascii=True, indent=2) if args.json else _text(plan), sys.stdout)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
