"""Conservative gap envelope for a rigid translation along a known direction."""
import itertools

import manifold3d as md
import numpy as np
import trimesh


def _mesh(m):
    if m.status()!=md.Error.NoError:
        raise ValueError(f"Double-precision Boolean failed: {m.status()}.")
    data=m.to_mesh64()
    return trimesh.Trimesh(vertices=data.vert_properties[:,:3],faces=data.tri_verts,process=False)


def boolean64(operation,*meshes):
    if not hasattr(md,"Mesh64"):
        raise ValueError("This diagnostic requires double-precision Manifold.")
    solids=[md.Manifold(md.Mesh64(np.array(m.vertices,dtype=np.float64,order="C",copy=True),
                                 np.array(m.faces,dtype=np.uint64,order="C",copy=True))) for m in meshes]
    if any(s.status()!=md.Error.NoError for s in solids):
        raise ValueError("Invalid input to double-precision Manifold.")
    op={"union":md.OpType.Add,"difference":md.OpType.Subtract,"intersection":md.OpType.Intersect}[operation]
    return _mesh(md.Manifold.batch_boolean(solids,op))


def face_envelope(moving, axes, top, gap, *, max_faces=1200):
    """Sweep every lower triangle to a top plane, expanding by a box of radius gap.

    For a closed oriented solid and fixed local XY, the first boundary reached
    travelling in +Z faces -Z. Sweeping those boundary triangles therefore
    includes all intermediate volume. The Minkowski sum distributes over the
    triangle-prism union; using convex hulls per triangle preserves concave
    footprints. A cube contains the clearance ball.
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
    corners=gap*np.array(list(itertools.product((-1.,1.),repeat=3)))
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
