"""Experimental, same-layer rectangular color inserts on a flat top surface."""
from dataclasses import dataclass
import math

import numpy as np
import trimesh as tr
from shapely import Polygon, box as planar_box, union_all

from .engine import Part, _bool, _one, _intersect


@dataclass(frozen=True)
class InlayConfig:
    gap_mm: float = .25
    depth_mm: float = 2.
    nozzle_mm: float = .4


def _box(xlo,ylo,zlo,xhi,yhi,zhi):
    lo=np.array([xlo,ylo,zlo]);hi=np.array([xhi,yhi,zhi])
    return tr.creation.box(extents=hi-lo).apply_translation((lo+hi)/2)


def _rectangle_union(triangles):
    """Certify a projected rectangular patch independently of triangulation.

    Area agreement alone can hide a hole offset by duplicate triangles. Check
    both covered footprint and overlap before making any change to the solid.
    """
    if not 2 <= len(triangles) <= 512 or not np.isfinite(triangles).all():
        raise ValueError("A color island needs 2–512 finite triangles.")
    lo=triangles.min(axis=(0,1))
    hi=triangles.max(axis=(0,1))
    rectangle=planar_box(*lo,*hi)
    tol=max(1e-8,rectangle.area*1e-7)
    if rectangle.area<=tol:
        raise ValueError("A color island is degenerate.")
    pieces=[Polygon(t) for t in triangles]
    if any(not p.is_valid or p.area<1e-10 for p in pieces):
        raise ValueError("A color island contains a degenerate triangle.")
    footprint=union_all(pieces)
    if math.fsum(p.area for p in pieces)-footprint.area>tol:
        raise ValueError("Color patch triangles overlap.")
    if footprint.geom_type!="Polygon" or len(footprint.interiors):
        raise ValueError("A color patch has holes or disconnected coverage.")
    if rectangle.symmetric_difference(footprint).area>tol:
        raise ValueError("A color island does not cover an axis-aligned rectangle.")
    return lo,hi


def _patch_geometry(m, indices):
    """Extract full rectangle components without changing exterior face colors."""
    faces=m.faces[indices]
    edge_to_faces={}
    for i,face in enumerate(faces):
        for a,b in zip(face,np.roll(face,-1)):
            edge_to_faces.setdefault(tuple(sorted((a,b))),[]).append(i)
    adj=[set() for _ in faces]
    for found in edge_to_faces.values():
        for i in found:
            adj[i].update(g for g in found if g!=i)
    todo=set(range(len(faces)))
    while todo:
        seed = min(todo)
        group={seed};stack=[seed];todo.remove(seed)
        while stack:
            for i in sorted(adj[stack.pop()] & todo):
                todo.remove(i);group.add(i);stack.append(i)
        ids=sorted(group)
        lo,hi=_rectangle_union(m.vertices[faces[ids],:2])
        yield lo,hi,len(ids)


def planar_inlays(model, config=InlayConfig()):
    """Return original-coordinate parts and evidence, or refuse unsupported inputs."""
    c=config
    if not (.10<=c.gap_mm<=.40 and 1<=c.depth_mm<=4 and c.nozzle_mm in (.2,.4)):
        raise ValueError("Choose gap 0.10–0.40 mm, depth 1–4 mm, nozzle 0.2 or 0.4 mm.")
    src=model.mesh.copy()
    if not (4<=len(src.faces)<=25000) or not np.isfinite(src.vertices).all():
        raise ValueError("Unsupported input size or coordinates.")
    if model.face_rgb is None:
        raise ValueError("The source has no complete face colors.")
    colors=np.asarray(model.face_rgb,np.uint8)
    if colors.shape != (len(src.faces),3):
        raise ValueError("Color/face indexing mismatch.")
    src.merge_vertices(merge_tex=True,merge_norm=True)
    src.fix_normals(multibody=True)
    if not _one(src):
        raise ValueError("The source must be one closed positive volume.")
    if min(src.extents)<=0 or max(src.extents)>256:
        raise ValueError("Expected conservative A1-scale geometry in millimeters.")
    top=float(src.bounds[1,2])
    on_top=np.all(np.abs(src.triangles[:,:,2]-top)<1e-5,axis=1)&(src.face_normals[:,2]>.9999)
    if not on_top.any():
        raise ValueError("No flat top was found.")
    top_palette=np.unique(colors[on_top],axis=0)
    if not 2<=len(top_palette)<=8:
        raise ValueError("Expected 2–8 discrete top colors.")
    base_color=max(top_palette,key=lambda rgb: float(src.area_faces[on_top & np.all(colors==rgb,axis=1)].sum()))
    if np.any(~on_top & np.any(colors!=base_color,axis=1)):
        raise ValueError("Colors on non-top faces cannot become these inserts.")
    floor=top-c.depth_mm
    backing=max(2*c.nozzle_mm,.8)
    if floor-src.bounds[0,2]<backing:
        raise ValueError("Not enough solid depth under inserts.")
    regions=[]
    for color in top_palette:
        if np.array_equal(color,base_color):
            continue
        inds=np.flatnonzero(on_top & np.all(colors==color,axis=1))
        for lo,hi,ntri in _patch_geometry(src,inds):
            if min(hi-lo)<max(4*c.nozzle_mm,1.5):
                raise ValueError("An insert is too narrow for this nozzle.")
            regions.append((lo,hi,tuple(int(x) for x in color),ntri))
    if not 1<=len(regions)<=12:
        raise ValueError("Expected 1–12 rectangular color islands.")
    cavities=[]; parts=[]; evidence=[]; expanded=[]
    g=c.gap_mm
    for i,(lo,hi,color,ntri) in enumerate(regions,1):
        a,b=lo-g,hi+g
        # The exterior envelope must be entirely solid before cutting. It also
        # proves a backing floor and enough wall beside the cavity.
        envelope=_box(*(a-backing),floor-backing,*(b+backing),top)
        if _intersect(src,envelope) < envelope.volume-1e-4:
            raise ValueError("Insufficient continuous solid wall next to an insert.")
        for aa,bb in expanded:
            distance=np.maximum(np.maximum(aa-b,a-bb),0.)
            if np.linalg.norm(distance)<backing:
                raise ValueError("Two insert cavities are too close.")
        expanded.append((a,b))
        cavities.append(_box(*a,floor,*b,top+.15))
        parts.append(Part(_box(*lo,floor,*hi,top),color,f"inlay-{i:02}"))
        evidence.append({"name":parts[-1].name,"color":list(color),"xy_mm":[lo.tolist(),hi.tolist()],
                         "source_triangles":ntri,"gap_mm_each_side":g,"depth_mm":c.depth_mm,"placement_axis":"+Z to original top"})
    base=_bool("difference",src,*cavities)
    if not _one(base):
        raise ValueError("Cavities do not leave one sound base.")
    # All actual inserts have disjoint XY footprints, so order is independent.
    # Since each footprint is strictly inside a constant open-top cavity, its
    # whole vertical sweep is contained in the cavity or above the top plane.
    for p,e,(lo,hi,_,_) in zip(parts,evidence,regions):
        envelope=_box(*(lo-g*.5),floor,*(hi+g*.5),top)
        envelope_residual=_intersect(base,envelope)
        max_overlap=max(_intersect(base,p.mesh.copy().apply_translation([0,0,float(dz)]))
                        for dz in np.linspace(0,c.depth_mm+.5,21))
        if envelope_residual>1e-4 or max_overlap>1e-4 or not _one(p.mesh):
            raise ValueError("Insertion path is not clear.")
        e.update(checked_poses=21,max_overlap_mm3=round(max_overlap,8),
                 path_envelope_residual_mm3=round(envelope_residual,8))
    whole=[Part(base,tuple(int(x) for x in base_color),"base"),*parts]
    report={"strategy":"rectangular-top-inlays-experimental","status":"accepted_geometry",
            "physical_printed":False,"actual_slicing_performed":False,"parts":len(whole),
            "placement_order_independent":True,"top_mm":top,"min_backing_mm":backing,
            "gap_mm_each_side":g,"nozzle_mm":c.nozzle_mm,"insert_evidence":evidence,
            "warning":"Geometric experiment only. No physical fit, adhesion, retention, or strength claim. Verify slice and print a fit sample."}
    return whole,report
