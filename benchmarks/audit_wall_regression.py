"""Find new sampled thin XY patches between registered solid candidates."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh as tr


def solid(mesh):
    if (not isinstance(mesh, tr.Trimesh) or not 4 <= len(mesh.faces) <= 60_000
            or not np.isfinite(mesh.vertices).all() or np.max(np.abs(mesh.vertices)) > 4096
            or not mesh.is_volume):
        raise ValueError("expected finite positive solid with at most 60,000 faces")
    result = mf.Manifold(mf.Mesh(np.ascontiguousarray(mesh.vertices, dtype=np.float32),
                                  np.ascontiguousarray(mesh.faces, dtype=np.uint32)))
    if result.status() != mf.Error.NoError or result.is_empty() or len(result.decompose()) != 1:
        raise ValueError("expected one Manifold solid")
    return result


def circular_open(section, radius):
    inset = section.offset(-radius, mf.JoinType.Round, circular_segments=32)
    return inset if inset.is_empty() else inset.offset(radius, mf.JoinType.Round, circular_segments=32)


def removed_patches(before, after, nominal_width, *, xy_slack=.05):
    """Describe missing footprint, not whether a whole semantic feature is gone."""
    if before.is_empty():
        return {}
    opened = circular_open(before, nominal_width/2)
    kept = after if after.is_empty() else after.offset(xy_slack, mf.JoinType.Round, circular_segments=32)
    missing = before-kept
    # “narrow” means rejected by the opening, including sharp corner bands.
    masks = {"opening_rejected": missing-opened, "opening_retained": missing ^ opened}
    obj = {}
    for kind, mask in masks.items():
        qualifying = [x for x in mask.decompose() if x.area() >= .5 * nominal_width**2]
        if qualifying:
            p = max(qualifying, key=lambda x:x.area())
            obj[kind] = dict(patch_count=len(qualifying), max_patch_area_mm2=round(p.area(), 6),
                             bounds_xy_mm=[round(v, 5) for v in p.bounds()])
    return obj


def compare(reference, candidate, nominal_width, samples=16, *, removed=False):
    if nominal_width not in (.2, .4) or not 1 <= samples <= 64:
        raise ValueError("use a 0.2 or 0.4 mm width and 1–64 section samples")
    ref, cand = solid(reference), solid(candidate)
    lower, upper = ref.bounding_box()[2::3]
    height = upper-lower
    if height <= 1e-5:
        raise ValueError("reference has no usable Z extent")
    area_floor = .5 * nominal_width**2
    flags = []
    shared = 0
    missing = []
    reference_sections = 0
    for z in lower + (np.arange(samples)+.5)*(height/samples):
        before, after = ref.slice(float(z)), cand.slice(float(z))
        if removed and not before.is_empty():
            reference_sections += 1
            patches_missing = removed_patches(before, after, nominal_width)
            if patches_missing:
                missing.append(dict(z_mm=round(float(z), 5), candidate_section_empty=after.is_empty(),
                                    **patches_missing))
        if before.is_empty() or after.is_empty():
            continue
        shared += 1
        # Count only the part of a candidate patch that is both retained
        # and used to admit the reference-width circular opening.
        newly_thin = (after-circular_open(after, nominal_width/2)) ^ circular_open(before, nominal_width/2)
        patches = [p for p in newly_thin.decompose() if p.area() >= area_floor]
        if patches:
            patch = max(patches, key=lambda p:p.area())
            flags.append(dict(z_mm=round(float(z), 5), max_patch_area_mm2=round(patch.area(), 6),
                              bounds_xy_mm=[round(v, 5) for v in patch.bounds()]))
    report = dict(status=("new_thin_patch" if flags else "no_flag_in_samples" if shared == samples
                        else "incomplete_no_flag"),
                width_mm=nominal_width, compared_sections=shared, target_sections=samples,
                flagged_sections=flags, reference_must_be_registered=True,
                totally_removed_patches_not_checked=True,
                physical_print_verified=False)
    if removed:
        report["removed_footprint"] = dict(xy_slack_mm=.05, reference_sections=reference_sections,
                                          flagged_sections=missing)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--width", required=True, choices=(.2, .4), type=float)
    parser.add_argument("--removed", action="store_true", help="also report missing reference footprint")
    args = parser.parse_args()
    result = compare(tr.load_mesh(args.reference), tr.load_mesh(args.candidate), args.width, removed=args.removed)
    for role in ("reference", "candidate"):
        with getattr(args, role).open("rb") as stream:
            result[f"{role}_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
