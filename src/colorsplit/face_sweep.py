"""Conservative gap envelope for a rigid translation along a known direction."""
import itertools

import manifold3d as md
import numpy as np
import trimesh


def _checked_mesh_data(m):
    if m.status()!=md.Error.NoError:
        raise ValueError(f"Double-precision Boolean failed: {m.status()}.")
    return m.to_mesh64()


def _from_mesh_data(data):
    return trimesh.Trimesh(vertices=data.vert_properties[:,:3],faces=data.tri_verts,process=False)


def _mesh(m):
    return _from_mesh_data(_checked_mesh_data(m))


def _boolean64(operation, meshes, first_source=None):
    if not hasattr(md,"Mesh64"):
        raise ValueError("This diagnostic requires double-precision Manifold.")
    solids = []
    for operand, mesh in enumerate(meshes):
        vertices = np.array(mesh.vertices, dtype=np.float64, order="C", copy=True)
        faces = np.array(mesh.faces, dtype=np.uint64, order="C", copy=True)
        if first_source is None:
            data = md.Mesh64(vertices, faces)
        else:
            data = md.Mesh64(
                vertices,
                faces,
                run_index=np.array([0, faces.size], dtype=np.uint64),
                run_original_id=np.array([first_source + operand], dtype=np.uint32),
                face_id=np.arange(len(faces), dtype=np.uint64),
            )
        solids.append(md.Manifold(data))
    if any(s.status()!=md.Error.NoError for s in solids):
        raise ValueError("Invalid input to double-precision Manifold.")
    op={"union":md.OpType.Add,"difference":md.OpType.Subtract,"intersection":md.OpType.Intersect}[operation]
    return md.Manifold.batch_boolean(solids,op)


def boolean64(operation, *meshes):
    return _mesh(_boolean64(operation, meshes))


def boolean64_with_sources(operation, *meshes):
    """Return a mesh and per-face operand and triangle indices reported by Manifold.

    Difference faces sourced from a cutting tool have the tool's operand index.
    The indices identify contributing faces and do not carry UVs or colors.
    """
    if not hasattr(md, "Mesh64"):
        raise ValueError("This diagnostic requires double-precision Manifold.")
    first_source = md.Manifold.reserve_ids(len(meshes))
    data = _checked_mesh_data(_boolean64(operation, meshes, first_source))
    runs = np.asarray(data.run_index, dtype=np.intp)
    operands = np.asarray(data.run_original_id, dtype=np.intp) - first_source
    faces = np.asarray(data.face_id, dtype=np.intp)
    counts = np.diff(runs)
    if (len(runs) != len(operands) + 1 or runs[0] != 0
            or runs[-1] != 3 * len(data.tri_verts) or np.any(counts < 0)
            or np.any(counts % 3) or len(faces) != len(data.tri_verts)
            or np.any((operands < 0) | (operands >= len(meshes)))):
        raise ValueError("Invalid source metadata from double-precision Boolean.")
    operands = np.repeat(operands, counts // 3)
    face_counts = np.array([len(mesh.faces) for mesh in meshes], dtype=np.intp)
    if np.any((faces < 0) | (faces >= face_counts[operands])):
        raise ValueError("Invalid source triangle indices from double-precision Boolean.")
    return _from_mesh_data(data), operands, faces


def _gap_vertices(profile):
    if profile == "box":
        return np.array(list(itertools.product((-1., 1.), repeat=3)))
    if profile == "rounded":
        # Coordinate, face-diagonal, and body-diagonal planes are tangent
        # to the unit ball. In sorted absolute coordinates the vertices
        # saturate the first, first two, and all three coordinate sums.
        distances = np.diff(np.sqrt(np.arange(4)))
        signs = list(itertools.product((-1., 1.), repeat=3))
        return np.array([
            np.multiply(vertex, sign)
            for vertex in itertools.permutations(distances)
            for sign in signs
        ])
    raise ValueError("Unknown face sweep gap profile.")


def face_envelope(moving, axes, top, gap, *, max_faces=1200, gap_profile="box"):
    """Sweep every lower triangle to a top plane with bounded clearance.

    For a closed oriented solid and fixed local XY, the first boundary reached
    travelling in +Z faces -Z. Sweeping those boundary triangles therefore
    includes all intermediate volume. The Minkowski sum distributes over the
    triangle-prism union; using convex hulls per triangle preserves concave
    footprints. Both supported gap profiles contain the Euclidean clearance ball.
    """
    if not .1<=gap<=.5 or not moving.is_volume:
        raise ValueError("Face sweep requires positive clearance and a closed solid.")
    axes = np.asarray(axes, dtype=float)
    if (axes.shape != (3, 3) or not np.isfinite(axes).all()
            or not np.allclose(axes.T @ axes, np.eye(3), rtol=0., atol=1e-12)
            or np.linalg.det(axes) <= 0):
        raise ValueError("Face sweep requires a right-handed orthonormal frame.")
    if not np.isfinite(top):
        raise ValueError("Sweep top must be finite.")
    v=moving.vertices @ axes
    if not top>v[:,2].max():
        raise ValueError("Sweep top does not enclose the complete source solid.")
    t=v[moving.faces]
    signed=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]
    selected=t[signed<0]
    if not 1<=len(selected)<=max_faces:
        raise ValueError("Nonconvex sweep exceeds its bounded triangle budget.")
    corners = gap * _gap_vertices(gap_profile)
    volumes=[]
    for tri in selected:
        upper=tri.copy()
        upper[:,2]=top
        corners_prism=np.vstack((tri,upper))
        expanded=((corners_prism[:,None,:]+corners[None,:,:]).reshape((-1,3))) @ axes.T
        s=md.Manifold.hull_points(expanded)
        if s.status()!=md.Error.NoError or s.is_empty():
            raise ValueError("Degenerate triangle prism in face sweep.")
        volumes.append(s)
    result=_mesh(md.Manifold.batch_boolean(volumes,md.OpType.Add))
    if not result.is_volume:
        raise ValueError("Invalid nonconvex swept solid.")
    return result
