"""Bounded geometric screen for thin XY features in a print-oriented STL."""
from __future__ import annotations

import io
import struct

import manifold3d as mf
import numpy as np
import trimesh

MAX_TRIANGLES = 60_000
MAX_STL_BYTES = 84 + 50 * MAX_TRIANGLES
_SAMPLES = 16
_DESCRIPTOR = (
    "Sampled XY cross-sections with a nozzle-diameter circular opening; "
    "not slicer, bead width or physical validation."
)


def assess_stl(payload: bytes, nozzle_mm: float):
    if nozzle_mm not in (.2, .4):
        raise ValueError("use a 0.2 or 0.4 mm nozzle")
    report = dict(method=_DESCRIPTOR, nozzle_mm=nozzle_mm, slices_checked=0,
                  target_slices=_SAMPLES, flagged_sections=[], physical_print_verified=False)
    if len(payload) < 84:
        return dict(report, status="invalid_stl")
    count, = struct.unpack_from("<I", payload, 80)
    if len(payload) > MAX_STL_BYTES or count > MAX_TRIANGLES:
        return dict(report, status="not_checked_size_limit")
    if len(payload) != 84 + 50 * count or count < 4:
        return dict(report, status="invalid_stl")
    try:
        mesh = trimesh.load_mesh(io.BytesIO(payload), file_type="stl", process=True)
        if (len(mesh.faces) != count or not np.isfinite(mesh.vertices).all()
                or not mesh.is_volume or np.max(np.abs(mesh.vertices)) > 4096):
            return dict(report, status="not_checked_invalid_volume")
        body = mf.Manifold(mf.Mesh(
            np.ascontiguousarray(mesh.vertices, dtype=np.float32),
            np.ascontiguousarray(mesh.faces, dtype=np.uint32),
        ))
        if body.is_empty() or body.status() != mf.Error.NoError:
            return dict(report, status="not_checked_invalid_volume")
        zmin, zmax = body.bounding_box()[2::3]
        if zmax - zmin <= 1e-5:
            return dict(report, status="not_checked_invalid_volume")
        z_values = zmin + (np.arange(_SAMPLES) + .5) * ((zmax - zmin) / _SAMPLES)
        radius = nozzle_mm / 2
        # Ignore the tiny rounded corner fragments of a disk opening. This
        # conservative area filter intentionally misses some short details.
        area_floor = .5 * nozzle_mm ** 2
        flagged = []
        checked = 0
        for z in z_values:
            section = body.slice(float(z))
            if section.is_empty():
                continue
            checked += 1
            inset = section.offset(-radius, mf.JoinType.Round, circular_segments=32)
            opened = inset.offset(radius, mf.JoinType.Round, circular_segments=32) if not inset.is_empty() else inset
            removed_patches = [p for p in (section - opened).decompose() if p.area() >= area_floor]
            if removed_patches:
                largest = max(removed_patches, key=lambda p: p.area())
                flagged.append(dict(z_mm=round(float(z), 4),
                                    patch_area_mm2=round(largest.area(), 5),
                                    bounds_xy_mm=[round(v, 4) for v in largest.bounds()]))
        report.update(slices_checked=checked, flagged_sections=flagged)
        if flagged:
            return dict(report, status="potential_thin_feature")
        return dict(report, status="no_flag_in_samples" if checked == _SAMPLES else "incomplete_no_flag")
    except (ValueError, RuntimeError, TypeError, AttributeError):
        return dict(report, status="not_checked_geometry_error")
