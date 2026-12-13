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
    wrap: tuple[int, int] | None = None


def source_texture_span(mesh, faces, start, pixel_limit, uv_override=None, wrap=None, linear_factor=None):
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
    coords = visual.uv if uv_override is None else uv_override
    uv=np.asarray(coords[faces],dtype=np.float64)
    if not np.isfinite(uv).all():
        raise ValueError("Non-finite texture coordinates.")
    if linear_factor is None:
        material_factor = getattr(mat, "baseColorFactor", None)
        factor = np.ones(3) if material_factor is None else np.asarray(material_factor[:3], dtype=float)/255.
    else:
        factor = np.asarray(linear_factor, dtype=float)
    colors=getattr(visual,"vertex_attributes",{}).get("color")
    vertex=None
    if colors is not None:
        colors=np.asarray(colors)
        vertex=colors[faces,:3].astype(float)
        if not np.issubdtype(colors.dtype,np.floating) or vertex.max(initial=0)>1:
            vertex/=255.
    return TextureSpan(start,start+len(faces),uv,image,factor,vertex,wrap)


def gather(model,ids,weights,pixels):
    rgb=model.face_rgb[ids].copy()
    for span in model.texture_spans:
        use=(ids>=span.start)&(ids<span.end)
        if not use.any():
            continue
        uv=span.uv_at_corners[ids[use]-span.start]
        texcoords=np.einsum("ni,nij->nj",weights[use],uv)
        # Trimesh UVs use V-up; image memory uses row-down. This deliberately
        # uses repeat/nearest, not a reconstruction of a glTF GPU sampler.
        key=id(span.image)
        if key not in pixels:
            pixels[key]=np.asarray(span.image.convert("RGB"))
        im=pixels[key]
        if span.wrap is not None:
            from .gltf_uv import sample_rows
            u=sample_rows(im,texcoords,span.wrap).astype(float)/255.
        else:
            uv_repeat=np.mod(texcoords,1.)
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
