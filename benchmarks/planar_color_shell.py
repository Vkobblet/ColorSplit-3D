"""Close one planar color patch into a diagnostic printable shell."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import trimesh as tr

from colorsplit.engine import OVERLAP_TOL_MM3, _one
from colorsplit.export import _positive_face_areas
from colorsplit.face_sweep import boolean64


def planar_color_shell(host, face_ids, thickness):
    """Extrude a connected, outward-facing planar patch inward within its host."""
    if not np.isfinite(thickness) or thickness <= 0:
        raise ValueError("Expected a positive finite shell thickness.")
    if not _one(host) or not _positive_face_areas(host):
        raise ValueError("Expected one closed host with positive face areas.")
    face_ids = np.asarray(face_ids)
    if (face_ids.ndim != 1 or not np.issubdtype(face_ids.dtype, np.integer)
            or len(face_ids) == 0 or np.any((face_ids < 0) | (face_ids >= len(host.faces)))
            or len(np.unique(face_ids)) != len(face_ids)):
        raise ValueError("Expected valid distinct planar patch face indices.")
    patch = host.submesh([face_ids], append=True, repair=False)
    direction = patch.face_normals[0]
    if (not np.allclose(patch.face_normals, direction, rtol=0, atol=1e-7)
            or np.max(abs((patch.vertices - patch.vertices[0]) @ direction)) > 1e-7):
        raise ValueError("The color patch is not consistently planar.")
    if len(patch.split(only_watertight=False, repair=False)) != 1:
        raise ValueError("The color patch must be connected by edges.")
    incidence = np.bincount(patch.edges_unique_inverse)
    rim = patch.edges[incidence[patch.edges_unique_inverse] == 1]
    a, b = rim.T
    count = len(patch.vertices)
    walls = np.vstack((np.column_stack((b, a, a + count)), np.column_stack((b, a + count, b + count))))
    inner = patch.vertices - thickness * direction
    shell = tr.Trimesh(
        vertices=np.vstack((patch.vertices, inner)),
        faces=np.vstack((patch.faces, patch.faces[:, ::-1] + count, walls)),
        process=False,
    )
    if not _one(shell) or not _positive_face_areas(shell):
        raise ValueError("The planar patch did not produce one closed shell.")
    outside = abs(float(boolean64("difference", shell, host).volume))
    if not np.isfinite(outside) or outside > OVERLAP_TOL_MM3:
        raise ValueError("The shell protrudes beyond the supplied host.")
    return shell, direction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Conformed overlay NPZ")
    parser.add_argument("output", type=Path, help="New shell NPZ")
    parser.add_argument("--rank", type=int, required=True, help="Patch rank by area, starting at one")
    parser.add_argument("--thickness", type=float, required=True, help="Inward thickness in millimeters")
    args = parser.parse_args()
    with np.load(args.input) as data:
        host = tr.Trimesh(data["vertices"], data["faces"], process=False)
        labels = data["labels"]
    if labels.shape != (len(host.faces),) or not np.issubdtype(labels.dtype, np.integer):
        parser.error("Expected one integer swatch label per face.")
    first, second = host.face_adjacency.T
    same = (labels[first] >= 0) & (labels[first] == labels[second])
    groups = tr.graph.connected_components(host.face_adjacency[same], nodes=np.flatnonzero(labels >= 0))
    ordered = sorted(groups, key=lambda group: (-float(host.area_faces[group].sum()), int(min(group))))
    if not 1 <= args.rank <= len(ordered):
        parser.error("Patch rank is out of range.")
    source_faces = ordered[args.rank - 1]
    try:
        shell, direction = planar_color_shell(host, source_faces, args.thickness)
    except ValueError as error:
        parser.error(str(error))
    with args.output.open("xb") as target:
        np.savez_compressed(target, vertices=shell.vertices, faces=shell.faces,
                            label=labels[source_faces[0]], source_faces=source_faces,
                            direction=direction)


if __name__ == "__main__":
    main()
