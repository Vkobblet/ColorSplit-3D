"""Experimental, same-layer color inserts on a flat top surface."""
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
    allow_polygon: bool = False
    allow_holes: bool = False


def _box(xlo,ylo,zlo,xhi,yhi,zhi):
    lo=np.array([xlo,ylo,zlo]);hi=np.array([xhi,yhi,zhi])
    return tr.creation.box(extents=hi-lo).apply_translation((lo+hi)/2)


def _footprint_union(triangles, min_faces, hole_limit=0):
    """Prove non-overlapping triangle coverage of one simple polygon."""
    if not min_faces <= len(triangles) <= 512 or not np.isfinite(triangles).all():
        raise ValueError(f"A color island needs {min_faces}–512 finite triangles.")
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
    if footprint.geom_type!="Polygon" or len(footprint.interiors)>hole_limit:
        raise ValueError("A color patch has holes or disconnected coverage.")
    return footprint,rectangle,tol


def _rectangle_union(triangles):
    footprint,rectangle,tol=_footprint_union(triangles,2)
    if rectangle.symmetric_difference(footprint).area>tol:
        raise ValueError("A color island does not cover an axis-aligned rectangle.")
    return triangles.min(axis=(0,1)),triangles.max(axis=(0,1))


def _offset(footprint, radius):
    out=footprint.buffer(radius,join_style="mitre",mitre_limit=4.)
    if out.geom_type!="Polygon" or out.is_empty or not out.is_valid or len(out.interiors)!=len(footprint.interiors):
        raise ValueError("A polygon offset creates holes, split regions, or vanishes.")
    return out


def _polygon_union(triangles, width, allow_holes=False):
    footprint,_,tol=_footprint_union(triangles,1,hole_limit=1 if allow_holes else 0)
    footprint=footprint.simplify(1.e-7,preserve_topology=True)
    rings=(footprint.exterior,*footprint.interiors)
    if not footprint.is_valid or sum(len(ring.coords)-1 for ring in rings)>96:
        raise ValueError("Expected a valid color footprint with up to 96 corners.")
    for ring in rings:
        corners=np.asarray(ring.coords)[:-1]
        a=np.roll(corners,1,axis=0)-corners
        b=np.roll(corners,-1,axis=0)-corners
        length=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)
        if np.any(length<=1.e-12) or np.any(np.sum(a*b,axis=1)/length>math.cos(math.radians(35))):
            raise ValueError("Polygon contains an acute corner/notch below 35°.")
    try:
        eroded=_offset(footprint,-width/2)
        restored=_offset(eroded,width/2)
    except ValueError as error:
        raise ValueError("A polygon insert is too narrow for this nozzle.") from error
    if footprint.difference(restored).area>max(tol,1.e-5):
        raise ValueError("A polygon contains a narrow tip, neck, or branch for this nozzle.")
    return footprint


def _polygon_prism(footprint,zlo,zhi):
    try:
        from shapely import constrained_delaunay_triangles
    except ImportError as error:
        raise ValueError("Polygon inlays require Shapely 2.1 or later (install the inlays extra).") from error
    triangles=list(constrained_delaunay_triangles(footprint).geoms)
    tol=max(1.e-8,footprint.area*1.e-7)
    if not triangles or footprint.symmetric_difference(union_all(triangles)).area>tol:
        raise ValueError("Constrained triangulation does not cover the polygon.")
    if math.fsum(t.area for t in triangles)-footprint.area > tol:
        raise ValueError("Constrained triangulation overlaps.")
    xy=np.concatenate([np.asarray(t.exterior.coords)[:-1] for t in triangles],axis=0)
    vertices,idx=np.unique(xy,axis=0,return_inverse=True)
    faces=idx.reshape(-1,3)
    points=vertices[faces]
    positive=((points[:,1,0]-points[:,0,0])*(points[:,2,1]-points[:,0,1])
              -(points[:,1,1]-points[:,0,1])*(points[:,2,0]-points[:,0,0]))
    faces[positive<0]=faces[positive<0][:,[0,2,1]]
    mesh=tr.creation.extrude_triangulation(vertices,faces,height=zhi-zlo).apply_translation([0,0,zlo])
    if not _one(mesh) or abs(float(mesh.volume)-footprint.area*(zhi-zlo))>max(tol*(zhi-zlo),1.e-6):
        raise ValueError("Polygon cannot be extruded into one sound prism.")
    return mesh


def _patch_geometry(m, indices, allow_polygon=False, width=1.6, allow_holes=False):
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
        triangle_xy=m.vertices[faces[ids],:2]
        if allow_polygon:
            footprint=_polygon_union(triangle_xy,width,allow_holes)
        else:
            lo,hi=_rectangle_union(triangle_xy)
            if min(hi-lo)<width:
                raise ValueError("An insert is too narrow for this nozzle.")
            footprint=planar_box(*lo,*hi)
        yield footprint,len(ids)


def planar_inlays(model, config=InlayConfig()):
    """Return original-coordinate parts and evidence, or refuse unsupported inputs."""
    c=config
    if not (.10<=c.gap_mm<=.40 and 1<=c.depth_mm<=4 and c.nozzle_mm in (.2,.4)):
        raise ValueError("Choose gap 0.10–0.40 mm, depth 1–4 mm, nozzle 0.2 or 0.4 mm.")
    if c.allow_holes and not c.allow_polygon:
        raise ValueError("Hole inlays require the polygon mode.")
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
    min_width=max(4*c.nozzle_mm,1.5)
    for color in top_palette:
        if np.array_equal(color,base_color):
            continue
        inds=np.flatnonzero(on_top & np.all(colors==color,axis=1))
        for footprint,ntri in _patch_geometry(src,inds,c.allow_polygon,min_width,c.allow_holes):
            regions.append((footprint,tuple(int(x) for x in color),ntri))
    if not 1<=len(regions)<=12:
        raise ValueError("Expected 1–12 color islands.")
    cavities=[]; parts=[]; evidence=[]; expanded=[]; posts=[]
    g=c.gap_mm
    def prism(footprint, low, high):
        return (_polygon_prism(footprint,low,high) if c.allow_polygon
                else _box(*footprint.bounds[:2],low,*footprint.bounds[2:],high))

    for i,(footprint,color,ntri) in enumerate(regions,1):
        cavity=_offset(footprint,g)
        if not cavity.covers(footprint) or cavity.boundary.distance(footprint)<g-1.e-8:
            raise ValueError("Could not certify a continuous gap around an insert.")
        # Positive buffering shrinks the hole; the residual post needs a
        # substantial printable cross-section and solid stock up to the cap.
        hole_post=None
        if footprint.interiors:
            post=Polygon(cavity.interiors[0])
            core=post.buffer(-min_width/2,join_style="mitre")
            if core.is_empty or core.geom_type!="Polygon" or len(core.interiors):
                raise ValueError("The remaining inner post is too narrow for this nozzle.")
            hole_post=_polygon_prism(post,floor-backing,top)
            if _intersect(src,hole_post)<hole_post.volume-1.e-4:
                raise ValueError("The hole does not have a solid full-height post.")
        # Verify the original solid dominates the whole expanded cavity and an
        # extra layer beneath it, not just the XY bounding box or a center ray.
        envelope=prism(_offset(cavity,backing),floor-backing,top)
        if _intersect(src,envelope) < envelope.volume-1e-4:
            raise ValueError("Insufficient continuous solid wall next to an insert.")
        if any(cavity.distance(other)<backing for other in expanded):
            raise ValueError("Two insert cavities are too close.")
        expanded.append(cavity)
        cavities.append(prism(cavity,floor,top+.15))
        parts.append(Part(prism(footprint,floor,top),color,f"inlay-{i:02}"))
        e={"name":parts[-1].name,"color":list(color),"xy_mm":[list(footprint.bounds[:2]),list(footprint.bounds[2:])],
           "source_triangles":ntri,"gap_mm_each_side":g,"depth_mm":c.depth_mm,"placement_axis":"+Z to original top"}
        if c.allow_polygon:
            e.update(footprint_xy_mm=np.asarray(footprint.exterior.coords)[:-1].tolist(),
                     footprint_area_mm2=float(footprint.area),
                     checked_min_feature_mm=min_width,
                     certified_planar_side_gap_mm=float(cavity.boundary.distance(footprint)))
        if hole_post is not None:
            e.update(holes_xy_mm=[np.asarray(r.coords)[:-1].tolist() for r in footprint.interiors],
                     post_area_mm2=float(post.area),post_min_core_width_mm=min_width)
        posts.append(hole_post)
        evidence.append(e)
    base=_bool("difference",src,*cavities)
    if not _one(base):
        raise ValueError("Cavities do not leave one sound base.")
    for e,post in zip(evidence,posts):
        if post is not None:
            # Reconstruct the inner post and verify it was not accidentally
            # erased by the combined cavity booleans. This also covers other
            # pockets cutting into its attachment below the top.
            residue=_intersect(base,post)
            if residue<post.volume-1.e-4:
                raise ValueError("The post did not survive the cavity cuts.")
            e["verified_post_volume_mm3"]=round(float(residue),7)
    # All actual inserts have disjoint XY footprints, so order is independent.
    # Since each footprint is strictly inside a constant open-top cavity, its
    # whole vertical sweep is contained in the cavity or above the top plane.
    for p,e,(footprint,_,_) in zip(parts,evidence,regions):
        envelope=prism(_offset(footprint,g*.5),floor,top)
        envelope_residual=_intersect(base,envelope)
        max_overlap=max(_intersect(base,p.mesh.copy().apply_translation([0,0,float(dz)]))
                        for dz in np.linspace(0,c.depth_mm+.5,21))
        if envelope_residual>1e-4 or max_overlap>1e-4 or not _one(p.mesh):
            raise ValueError("Insertion path is not clear.")
        e.update(checked_poses=21,max_overlap_mm3=round(max_overlap,8),
                 path_envelope_residual_mm3=round(envelope_residual,8))
    whole=[Part(base,tuple(int(x) for x in base_color),"base"),*parts]
    report={"strategy":"polygonal-top-inlays-experimental" if c.allow_polygon else "rectangular-top-inlays-experimental",
            "status":"accepted_geometry",
            "physical_printed":False,"actual_slicing_performed":False,"parts":len(whole),
            "placement_order_independent":True,"top_mm":top,"min_backing_mm":backing,
            "gap_mm_each_side":g,"nozzle_mm":c.nozzle_mm,"insert_evidence":evidence,
            "warning":"Geometric experiment only. No physical fit, adhesion, retention, or strength claim. Verify slice and print a fit sample."}
    return whole,report
