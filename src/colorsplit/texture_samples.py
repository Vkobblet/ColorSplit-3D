"""Experimental glTF base color sampling at projected surface points."""
from dataclasses import dataclass

import numpy as np


def identity_texture_info(ref):
    """Allow explicit identity transforms without silently ignoring a real one."""
    extensions=ref.get("extensions",{})
    if ref.get("texCoord",0)!=0 or set(extensions)-{"KHR_texture_transform"}:
        return False
    transform=extensions.get("KHR_texture_transform",{})
    return (not set(transform)-{"texCoord","offset","rotation","scale"}
            and transform.get("texCoord",0)==0 and transform.get("offset",[0,0])==[0,0]
            and transform.get("rotation",0)==0 and transform.get("scale",[1,1])==[1,1])


@dataclass
class TextureSpan:
    start: int
    end: int
    uv_at_corners: np.ndarray
    image: object
    factor: np.ndarray
    vertex_at_corners: np.ndarray | None


def source_texture_span(mesh, faces, start, pixel_limit):
    visual=mesh.visual
    if visual.kind!="texture" or visual.uv is None:
        return None
    mat=visual.material
    image=getattr(mat,"baseColorTexture",None)
    if image is None:
        image=getattr(mat,"image",None)
    if image is None:
        return None
    if image.width*image.height>pixel_limit:
        raise ValueError("Material texture exceeds the pixel limit.")
    uv=np.asarray(visual.uv[faces],dtype=np.float64)
    if not np.isfinite(uv).all():
        raise ValueError("Non-finite texture coordinates.")
    factor=getattr(mat,"baseColorFactor",None)
    factor=np.ones(3) if factor is None else np.asarray(factor[:3],dtype=float)/255.
    colors=getattr(visual,"vertex_attributes",{}).get("color")
    vertex=None
    if colors is not None:
        colors=np.asarray(colors)
        vertex=colors[faces,:3].astype(float)
        if not np.issubdtype(colors.dtype,np.floating) or vertex.max(initial=0)>1:
            vertex/=255.
    return TextureSpan(start,start+len(faces),uv,image,factor,vertex)


def gather(model,ids,weights,pixels, *, spans=None):
    rgb=model.face_rgb[ids].copy()
    selected_spans = model.texture_spans if spans is None else spans
    for span in selected_spans:
        use=(ids>=span.start)&(ids<span.end)
        if not use.any():
            continue
        uv=span.uv_at_corners[ids[use]-span.start]
        texcoords=np.einsum("ni,nij->nj",weights[use],uv)
        # Trimesh UVs use V-up; image memory uses row-down. This deliberately
        # uses repeat/nearest, not a reconstruction of a glTF GPU sampler.
        uv_repeat=np.mod(texcoords,1.)
        key=id(span.image)
        if key not in pixels:
            pixels[key]=np.asarray(span.image.convert("RGB"))
        im=pixels[key]
        h,w=im.shape[:2]
        col,row=(uv_repeat*[w,h]).astype(int).T
        u=im[h-1-row,col].astype(float)/255.
        linear=np.where(u<=.04045,u/12.92,((u+.055)/1.055)**2.4)*span.factor
        if span.vertex_at_corners is not None:
            v=span.vertex_at_corners[ids[use]-span.start]
            linear*=np.einsum("ni,nij->nj",weights[use],v)
        linear=np.clip(linear,0,1)
        rgb[use]=np.rint(255*np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)).astype(np.uint8)
    return rgb


def audit_print_texture(model, source, axis, cut, colors):
    """Probe seven interior points per textured face using the nearest-texel sampler."""
    probes = [[1/3]*3]
    for w in (.5, .75):
        probes.extend(np.roll([w, (1-w)/2, (1-w)/2], i) for i in range(3))
    checked = 0
    for span in model.texture_spans:
        pixels = {}
        for start in range(span.start, span.end, 2048):
            ids = np.arange(start, min(start+2048, span.end))
            coords = source.triangles[ids,:,axis]
            for bary in probes:
                weights = np.broadcast_to(bary, (len(ids),3))
                rgb = gather(model, ids, weights, pixels, spans=(span,))
                side = coords @ bary >= cut
                flat = np.all(coords == cut, axis=1)
                side[flat] = source.face_normals[ids[flat],axis] < 0
                expected = colors[side.astype(int)]
                error = np.linalg.norm(rgb.astype(float)-expected, axis=1)
                bad = np.flatnonzero(error > 24)
                checked += len(ids)
                if len(bad):
                    i = bad[0]
                    return {"probes": checked, "face": int(ids[i]), "source_rgb": rgb[i].tolist(),
                            "output_rgb": expected[i].tolist(), "barycentric": list(bary)}
    return {"probes": checked, "points_per_face": len(probes)}
