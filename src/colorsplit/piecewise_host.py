"""Experimental outer host from separately reconstructed source instances."""
import numpy as np
import trimesh
import manifold3d as md

from .engine import Config, _bool, _one, _prepared


_EPS_MM3=1e-5


def validated_exterior(mesh, *, pitch=.35,max_fill_fraction=.005):
    """Fill tiny interior cavities only after validating their containment."""
    info=dict(max_fill_fraction=max_fill_fraction)
    if not .25<=pitch<=1.5 or not 0<=max_fill_fraction<=.02:
        raise ValueError("Invalid exterior-validation limits.")
    if not mesh.is_volume:
        return None,dict(info,reason="merged_mesh_is_not_a_volume")
    shells=mesh.split(only_watertight=False,repair=False)
    if len(shells)>96:
        return None,dict(info,reason="too_many_boundary_shells")
    outside=[];inside=[];small=[]
    for shell in shells:
        vol=float(shell.volume)
        if not shell.is_watertight or not shell.is_winding_consistent or not np.isfinite(vol):
            return None,dict(info,reason="invalid_boundary_shell")
        if abs(vol)<=_EPS_MM3:
            if np.linalg.norm(shell.extents)>2.5*pitch:
                return None,dict(info,reason="long_near_zero_shell")
            small.append(abs(vol))
        elif vol>0:
            outside.append(shell)
        else:
            c=shell.copy()
            c.invert()
            inside.append(c)
    info.update(outer_shells=len(outside),inward_shells=len(inside),near_zero_shells=len(small),
                near_zero_total_abs_mm3=sum(small))
    if len(outside)!=1:
        return None,dict(info,reason="multiple_or_missing_outer_shells")
    if sum(small)>5*_EPS_MM3:
        return None,dict(info,reason="near_zero_shell_budget")
    exterior=outside[0]
    if inside:
        # Bounds first, then an exact volume boolean against concavities.
        if any(np.any(v.bounds[0]<exterior.bounds[0]-1e-5) or
               np.any(v.bounds[1]>exterior.bounds[1]+1e-5) for v in inside):
            return None,dict(info,reason="inward_shell_not_enclosed")
        pores=inside[0] if len(inside)==1 else _bool("union",*inside)
        outside_volume=abs(float(_bool("difference",pores,exterior).volume))
        fill=float(pores.volume/exterior.volume)
        info.update(cavity_volume_outside_mm3=outside_volume,filled_cavity_fraction=fill)
        if outside_volume>_EPS_MM3:
            return None,dict(info,reason="inward_shell_not_enclosed")
        if not 0<fill<=max_fill_fraction:
            return None,dict(info,reason="cavity_fill_budget")
    else:
        info.update(cavity_volume_outside_mm3=0.,filled_cavity_fraction=0.)
    # A Boolean self-union through the float32 adapter can split tiny
    # triangles. Validate the existing surface with a double-precision
    # Manifold round trip, without running a redundant self-Boolean.
    if not hasattr(md,"Mesh64"):
        return None,dict(info,reason="mesh64_not_available")
    stable=md.Manifold(md.Mesh64(np.asarray(exterior.vertices,dtype=np.float64,order="C"),
                                np.asarray(exterior.faces,dtype=np.uint64,order="C")))
    if stable.status()!=md.Error.NoError or stable.is_empty():
        return None,dict(info,reason="invalid_outer_mesh64")
    data=stable.to_mesh64()
    checked=trimesh.Trimesh(vertices=data.vert_properties[:,:3],faces=data.tri_verts,process=False)
    if not _one(checked):
        return None,dict(info,reason="invalid_outer_solid")
    return checked,dict(info,reason="validated_piecewise_exterior")


def piecewise_body(source, groups, target, pitch):
    if not 2<=len(groups)<=8 or sum(len(m.faces) for m in groups)>100_000:
        raise ValueError("Piecewise trial needs 2–8 groups and at most 100K triangles.")
    extent=float(max(source.extents))
    origin=np.r_[source.bounds.mean(axis=0)[:2],source.bounds[0,2]]
    found=[]
    attempts=[]
    for m in groups:
        normalized=m.copy().apply_translation(-origin).apply_scale(target/extent)
        body,method=_prepared(normalized,Config(repair=True,repair_pitch_mm=pitch))
        attempts.append(method)
        if body is None:
            return None,dict(reason="one_group_not_a_solid",group_methods=attempts)
        found.append(body)
    joined=_bool("union",*found)
    exterior,info=validated_exterior(joined,pitch=pitch)
    return exterior,dict(info,group_methods=attempts)
