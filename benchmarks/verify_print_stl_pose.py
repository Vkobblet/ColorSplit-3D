"""Strict triangle registration for a known axial print frame (QA only)."""
from io import BytesIO

import numpy as np
from scipy.spatial import cKDTree
import trimesh


def _check_mesh(mesh):
    if (len(mesh.vertices) < 4 or len(mesh.faces) < 4 or
            not np.isfinite(mesh.vertices).all() or
            not mesh.is_volume or not np.isfinite(mesh.volume) or
            (mesh.area_faces <= 0).any()):
        raise ValueError("Expected finite, closed, positive and nondegenerate mesh")


def _unique_cyclic_faces(faces):
    # A cyclic shift is the same oriented triangle. Reversal is not.
    keys = set()
    for a, b, c in faces.tolist():
        k = min((a, b, c), (b, c, a), (c, a, b))
        if k in keys:
            raise ValueError("Duplicate oriented triangle")
        keys.add(k)
    return keys


def register_pose(reference, target, rotation, *, tolerance_mm=1e-5):
    """Match vertices bijectively and all oriented triangles under a rigid pose.

    The caller supplies an expected proper rotation (not a best-fit rotation).
    Translation uses the export convention: XY bounds centered, min Z on bed.
    Ambiguous correspondence is a refusal, not a guess.
    """
    _check_mesh(reference)
    _check_mesh(target)
    rotation = np.asarray(rotation, dtype=float)
    if (rotation.shape != (3, 3) or not np.isfinite(rotation).all() or
            not np.allclose(rotation @ rotation.T, np.eye(3), atol=1e-12, rtol=0.) or
            not np.isclose(np.linalg.det(rotation), 1., atol=1e-12, rtol=0.)):
        raise ValueError("Expected a proper rigid rotation")
    if not np.isfinite(tolerance_mm) or not 0 < tolerance_mm <= 1e-5:
        raise ValueError("Invalid STL registration tolerance")
    if (len(reference.vertices) != len(target.vertices) or
            len(reference.faces) != len(target.faces)):
        raise ValueError("Different vertex or triangle count")

    vertices = reference.vertices @ rotation.T
    lo, hi = vertices.min(axis=0), vertices.max(axis=0)
    translation = -(lo / 2 + hi / 2)
    translation[2] = -lo[2]
    posed = vertices + translation
    if not np.isfinite(posed).all():
        raise ValueError("Nonfinite transformed vertices")
    distances, index = cKDTree(target.vertices).query(posed, k=2)
    if (np.max(distances[:, 0]) > tolerance_mm or
            np.any(distances[:, 1] <= tolerance_mm) or
            len(np.unique(index[:, 0])) != len(target.vertices)):
        raise ValueError("No unambiguous vertex bijection")
    if _unique_cyclic_faces(index[:, 0][reference.faces]) != _unique_cyclic_faces(target.faces):
        raise ValueError("Triangle connectivity or winding differs")
    pose = np.eye(4)
    pose[:3, :3] = rotation
    pose[:3, 3] = translation
    return pose, float(np.max(distances[:, 0]))


def read_print_stl(blob):
    """Weld identical float32 positions only; reject other STL encodings here."""
    if len(blob) < 84:
        raise ValueError("Missing binary STL header")
    facets = int.from_bytes(blob[80:84], "little")
    if not 4 <= facets <= 250_000 or len(blob) != 84 + 50 * facets:
        raise ValueError("Malformed or out-of-scope binary STL")
    # Trimesh processing may coalesce near-but-not-identical vertices.
    raw = trimesh.load(BytesIO(blob), file_type="stl", force="mesh", process=False)
    if len(raw.faces) != facets or not np.isfinite(raw.vertices).all():
        raise ValueError("Invalid STL coordinates or triangle count")
    vertices, remap = np.unique(raw.vertices, return_inverse=True, axis=0)
    mesh = trimesh.Trimesh(vertices=vertices, faces=remap[raw.faces], process=False)
    _check_mesh(mesh)
    return mesh


def verify_axial_print_stl(reference, blob, axis):
    if axis not in ("X", "Y", "Z"):
        raise ValueError("Expected an axial print frame")
    i = "XYZ".index(axis)
    target = read_print_stl(blob)
    return register_pose(reference, target, np.eye(3)[[(i+1) % 3, (i+2) % 3, i]])
