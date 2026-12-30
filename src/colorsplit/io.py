"""Read local triangle-mesh sources and material colors without network access."""
from __future__ import annotations

import base64
import binascii
import io
import json
import shlex
import struct
import zipfile
import zlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import unquote, urlsplit

import numpy as np
from defusedxml.ElementTree import fromstring as safe_xml
from defusedxml.common import DefusedXmlException
from PIL import Image, UnidentifiedImageError
import trimesh

from .texture_samples import fold_constant_vertex_rgb, texture_vertex_rgb

_MAX_FILE = 128 * 1024**2
_MAX_TOTAL = 256 * 1024**2
_MAX_VERTS = 2_000_000
_MAX_FACES = 2_000_000
_MAX_PIXELS = 16_000_000
_MAX_COORD = 1e9
_CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
_UNITS = {"micron": .001, "millimeter": 1., "centimeter": 10., "inch": 25.4, "foot": 304.8, "meter": 1000.}
_MISSING = (-1, -1, -1)


@dataclass
class Model:
    mesh: trimesh.Trimesh
    face_rgb: np.ndarray | None = None
    warnings: list[str] = field(default_factory=list)
    units: str = "mm"
    texture_spans: list = field(default_factory=list)
    unchecked_texture: bool = False
    base_color_filter: str | None = None


def _read(path: Path, limit=_MAX_FILE) -> bytes:
    if not path.is_file():
        raise ValueError(f"Not a regular source file: {path.name}")
    if path.stat().st_size > limit:
        raise ValueError(f"Source exceeds the file-size limit: {path.name}")
    with path.open("rb") as file:
        data = file.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"Source exceeds the file-size limit: {path.name}")
    return data


def _reference(raw: str, root: Path, relative_to: Path) -> Path:
    decoded = unquote(raw)
    uri = urlsplit(decoded)
    p = PurePosixPath(decoded.replace("\\", "/"))
    if (uri.scheme or uri.netloc or uri.query or uri.fragment or "\x00" in decoded or p.is_absolute()
            or PureWindowsPath(decoded).drive or not decoded):
        raise ValueError(f"External or absolute references are not allowed: {raw!r}")
    path = (relative_to / Path(*p.parts)).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Reference escapes the input directory: {raw!r}")
    return path


def _image(data: bytes):
    with Image.open(io.BytesIO(data)) as img:
        if img.width * img.height > _MAX_PIXELS:
            raise ValueError("Material texture exceeds the pixel limit")
        return np.asarray(img.convert("RGB"))


def _sample(image, uv):
    h, w = image.shape[:2]
    u, v = np.mod(uv, 1)
    # A tiny negative UV can produce a remainder rounded up to one.
    col, row = min(int(u * w), w - 1), min(int(v * h), h - 1)
    return image[h - 1 - row, col]


def _rgb(value, *, normalized=False):
    a = np.array(value[:3], dtype=float)
    if a.shape != (3,) or not np.isfinite(a).all() or np.any(a < 0):
        raise ValueError("Invalid color channels")
    return np.clip(np.rint(a * 255 if normalized else a), 0, 255).astype(np.uint8)


def _assemble(meshes, colors, warnings, units="mm"):
    if not meshes:
        raise ValueError("Source has no triangle mesh")
    vc = sum(len(mesh.vertices) for mesh in meshes)
    fc = sum(len(mesh.faces) for mesh in meshes)
    if not fc:
        raise ValueError("Source has no triangle faces")
    if vc > _MAX_VERTS or fc > _MAX_FACES:
        raise ValueError("Source exceeds the mesh-complexity limit")
    vertices, faces, offset = [], [], 0
    for mesh in meshes:
        v, f = np.asarray(mesh.vertices), np.asarray(mesh.faces)
        if not len(v) or not np.isfinite(v).all() or np.max(np.abs(v)) > _MAX_COORD:
            raise ValueError("Source coordinates are non-finite or exceed the bounds limit")
        if f.ndim != 2 or f.shape[1] != 3 or f.min(initial=0) < 0 or f.max(initial=0) >= len(v):
            raise ValueError("Source triangle references an invalid vertex")
        vertices.append(v); faces.append(f + offset); offset += len(v)
    joined = trimesh.Trimesh(vertices=np.vstack(vertices), faces=np.vstack(faces), process=False)
    cols = None
    if colors is not None:
        c = np.vstack(colors).astype(np.int16)
        missing = np.any(c < 0, axis=1)
        if np.any(~missing) and np.any(missing):
            warnings.append(f"{int(missing.sum())} faces have no source color; incomplete color map was not accepted. No fallback color was fabricated.")
        elif len(c) and not np.any(missing):
            cols = c.astype(np.uint8)
    return Model(joined, cols, list(dict.fromkeys(warnings)), units)


def _words(line):
    return shlex.split(line, comments=True, posix=True)


def _obj(path, data):
    root, materials, warnings = path.parent, {}, ["OBJ has no standard length unit; interpreted as millimeters."]
    vv, vt, ff, records, vertex_rgb = [], [], [], [], []
    sources, material = [], None
    for line in data.decode("utf-8-sig", "replace").splitlines():
        p = line.strip().split()
        if not p or p[0].startswith("#"):
            continue
        op = p[0]
        if op == "v":
            if len(p) < 4: raise ValueError("Malformed OBJ position")
            vv.append([float(x) for x in p[1:4]])
            cv = [float(x) for x in p[4:7]] if len(p) in (7,8) and not p[4].startswith("#") else []
            vertex_rgb.append(_rgb(cv, normalized=max(cv)<=1) if cv else None)
        elif op == "vt":
            uv = np.array([float(x) for x in p[1:3]], dtype=float)
            if uv.shape != (2,) or not np.isfinite(uv).all(): raise ValueError("Malformed OBJ texture coordinate")
            vt.append(uv)
        elif op == "mtllib":
            sources.extend(_words(line)[1:])
        elif op == "usemtl":
            material = " ".join(_words(line)[1:])
        elif op == "f":
            def parse(ref):
                q = ref.split("/")
                i = int(q[0]); j = int(q[1]) if len(q)>1 and q[1] else None
                if i == 0 or j == 0: raise ValueError("OBJ indices cannot be zero")
                return (i-1 if i>0 else len(vv)+i, None if j is None else j-1 if j>0 else len(vt)+j)
            inds = [parse(q) for q in p[1:] if not q.startswith("#")] if "#" not in line else [parse(q) for q in line.split("#",1)[0].split()[1:]]
            if len(inds) < 3: raise ValueError("Malformed OBJ polygon")
            if len(inds)>3 and "OBJ polygons use fan triangulation; concave polygons should be triangulated before import." not in warnings:
                warnings.append("OBJ polygons use fan triangulation; concave polygons should be triangulated before import.")
            for j in range(1,len(inds)-1):
                tri = [inds[0], inds[j], inds[j+1]]
                ff.append([t[0] for t in tri]); records.append((material,[t[1] for t in tri]))
        if len(vv)>_MAX_VERTS or len(ff)>_MAX_FACES:
            raise ValueError("OBJ exceeds the mesh-complexity limit")
    for f in ff:
        if any(i<0 or i>=len(vv) for i in f): raise ValueError("OBJ face references a missing position")
    total = len(data)
    for spec in dict.fromkeys(sources):
        p = _reference(spec,root,root)
        if not p.exists():
            warnings.append(f"OBJ material library is missing: {spec}")
            continue
        raw = _read(p); total += len(raw)
        if total > _MAX_TOTAL: raise ValueError("OBJ resources exceed the total-size limit")
        current = None
        for line in raw.decode("utf-8-sig","replace").splitlines():
            if not line.strip() or line.lstrip().startswith("#"): continue
            t = _words(line)
            if not t: continue
            if t[0]=="newmtl":
                current = materials.setdefault(" ".join(t[1:]),{})
            elif current is not None and t[0]=="Kd":
                current["rgb"] = _rgb([float(q) for q in t[1:4]],normalized=True)
            elif current is not None and t[0]=="map_Kd":
                if len(t)<2 or t[1].startswith("-"):
                    # Reject malformed or unsafe references even in unsupported map options.
                    if len(t)>1: _reference(t[-1],root,p.parent)
                    warnings.append("OBJ map_Kd options are unsupported; used constant material when available.")
                    continue
                tex = _reference(" ".join(t[1:]),root,p.parent)
                if tex.exists():
                    d = _read(tex); total += len(d)
                    if total>_MAX_TOTAL: raise ValueError("OBJ resources exceed the total-size limit")
                    try: current["texture"] = _image(d)
                    except (UnidentifiedImageError, OSError): warnings.append(f"Unsupported material image: {tex.name}")
                else: warnings.append(f"Missing material texture: {tex.name}")
            elif t[0].lower().startswith(("map_","bump","disp","decal","refl")):
                warnings.append("OBJ non-diffuse material maps are ignored.")
    colors = []
    for face, (mat, ids) in zip(ff,records):
        m = materials.get(mat,{})
        if "texture" in m and all(j is not None and 0<=j<len(vt) for j in ids):
            color = _sample(m["texture"],np.mean([vt[j] for j in ids],axis=0))
        elif "rgb" in m:
            color = m["rgb"]
        elif all(vertex_rgb[j] is not None for j in face):
            color = _rgb(np.mean([vertex_rgb[j] for j in face],axis=0))
        else:
            color = _MISSING
        colors.append(color)
    if any("texture" in m for m in materials.values()): warnings.append("Diffuse textures are sampled once per triangle at the UV centroid; details smaller than a triangle can be lost.")
    return _assemble([trimesh.Trimesh(vv,np.asarray(ff).reshape(-1,3),process=False)] if ff else [],[np.array(colors)] if colors else None,warnings)


def _visual(mesh, warnings, *, uv_override=None, linear_factor=None):
    v = mesh.visual
    if v.kind == "face" and v.defined:
        return np.asarray(v.face_colors[:, :3], dtype=np.uint8)
    if v.kind == "vertex" and v.defined:
        return np.rint(v.vertex_colors[mesh.faces, :3].mean(axis=1)).astype(np.uint8)
    if v.kind == "texture":
        m = v.material
        factor = getattr(m, "baseColorFactor", None)
        im = getattr(m, "baseColorTexture", None)
        if im is None: im = getattr(m, "image", None)
        try:
            corners = texture_vertex_rgb(v, mesh.faces)
        except (AttributeError, IndexError):
            corners = None
        if im is not None and v.uv is not None:
            if im.width * im.height > _MAX_PIXELS:
                raise ValueError("Material texture exceeds the pixel limit")
            pix = np.asarray(im.convert("RGB"))
            coords = v.uv if uv_override is None else uv_override
            uv = np.mod(coords[mesh.faces].mean(axis=1),1)
            if not np.isfinite(uv).all():
                raise ValueError("Non-finite texture coordinates")
            h,w = pix.shape[:2]
            j,i = np.minimum((uv * [w,h]).astype(int), [w-1,h-1]).T
            row = h-1-i if uv_override is None else i
            srgb = pix[row,j].astype(float)/255.
            c = np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
            warnings.append("Texture color uses the UV centroid of each triangle; texture details smaller than a triangle can be lost.")
        elif factor is not None or corners is not None:
            c = np.ones((len(mesh.faces),3))
            if im is not None: warnings.append("Material image has no supported texture coordinates.")
        else:
            return np.full((len(mesh.faces),3),-1,dtype=np.int16)
        if corners is not None:
            material_rgb = np.ones(3) if factor is None else np.asarray(factor[:3], dtype=float) / 255.
            if linear_factor is not None:
                material_rgb = np.asarray(linear_factor)
            material_rgb, corners = fold_constant_vertex_rgb(material_rgb, corners)
            c = c * material_rgb
            if corners is not None:
                c = c * corners.mean(axis=1)
        elif linear_factor is not None: c = c * np.asarray(linear_factor)
        elif factor is not None: c = c*np.asarray(factor[:3],dtype=float)/255.
        c = np.clip(c,0,1)
        return np.rint(255*np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)).astype(np.uint8)
    return np.full((len(mesh.faces),3),-1,dtype=np.int16)


def _gl_header(data, suffix):
    if suffix=="gltf":
        return json.loads(data)
    if len(data)<20 or data[:4]!=b"glTF":
        raise ValueError("Invalid GLB header")
    _, version, total, length, kind = struct.unpack_from("<4sIIII",data)
    if version!=2 or total!=len(data) or kind!=0x4E4F534A or length>len(data)-20:
        raise ValueError("Unsupported or malformed GLB")
    return json.loads(data[20:20+length])


def _embedded_webp_glb(gl, data, suffix):
    """Adapt only embedded WebP texture indices for the local Trimesh reader.

    Image payload bytes, buffer views, accessors and meshes remain unchanged.
    This is an in-memory adapter, not an exported core-spec GLB.
    """
    ext="EXT_texture_webp"
    if suffix!="glb":
        raise ValueError("WebP extension support is currently limited to embedded GLB images")
    length=struct.unpack_from("<I",data,12)[0]
    offset=20+length
    if offset+8>len(data):
        raise ValueError("Embedded WebP requires a GLB binary chunk")
    bin_len,kind=struct.unpack_from("<I4s",data,offset)
    if kind!=b"BIN\0" or offset+8+bin_len!=len(data):
        raise ValueError("Invalid GLB binary chunk for WebP")
    buffers=gl.get("buffers",[])
    if len(buffers)!=1 or buffers[0].get("uri") or type(buffers[0].get("byteLength")) is not int:
        raise ValueError("WebP requires one embedded GLB buffer")
    declared=buffers[0]["byteLength"]
    if not 0<=bin_len-declared<=3:
        raise ValueError("WebP GLB buffer length does not match the binary chunk")
    images=gl.get("images",[])
    views=gl.get("bufferViews",[])
    checked=set()
    combined_pixels=0
    count=0
    for tex in gl.get("textures",[]):
        ext_map=tex.get("extensions",{})
        if ext not in ext_map:
            continue
        entry=ext_map.pop(ext)
        image_index=entry.get("source") if isinstance(entry,dict) else None
        if type(image_index) is not int or not 0<=image_index<len(images):
            raise ValueError("Invalid embedded WebP image index")
        im=images[image_index]
        if im.get("uri") or im.get("mimeType")!="image/webp":
            raise ValueError("Expected embedded image/webp bytes")
        view_index=im.get("bufferView")
        if type(view_index) is not int or not 0<=view_index<len(views):
            raise ValueError("Invalid embedded WebP buffer view")
        view=views[view_index]
        at,n=view.get("byteOffset",0),view.get("byteLength")
        if view.get("buffer")!=0 or type(at) is not int or type(n) is not int or not (0<=at<at+n<=declared):
            raise ValueError("Embedded WebP buffer view is out of bounds")
        if image_index not in checked:
            try:
                payload=io.BytesIO(data[offset+8+at:offset+8+at+n])
                with Image.open(payload) as picture:
                    if picture.format!="WEBP" or getattr(picture,"n_frames",1)!=1:
                        raise ValueError("Expected a single-frame WebP image")
                    pixels=picture.width*picture.height
                    combined_pixels+=pixels
                    if not 0<pixels<=_MAX_PIXELS or combined_pixels>2*_MAX_PIXELS:
                        raise ValueError("Embedded WebP exceeds the image pixel budget")
            except (OSError, Image.DecompressionBombError) as exc:
                raise ValueError("Unable to decode the embedded WebP image header") from exc
            checked.add(image_index)
        tex["source"]=image_index
        if not ext_map:
            tex.pop("extensions",None)
        count+=1
    if not count:
        raise ValueError("WebP extension was declared without a texture mapping")
    for key in ("extensionsUsed","extensionsRequired"):
        if key in gl:
            gl[key]=[name for name in gl[key] if name!=ext]
            if not gl[key]:
                gl.pop(key)
    head=json.dumps(gl,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    head+=b" "*((-len(head))%4)
    if 20+len(head)+len(data)-offset>_MAX_FILE:
        raise ValueError("Adapted GLB exceeds the input size limit")
    return struct.pack("<4sIIII",b"glTF",2,20+len(head)+len(data)-offset,len(head),0x4E4F534A)+head+data[offset:],count


def _gl(path, data, suffix, *, geometry_only=False,capture_uv=False):
    gl = _gl_header(data,suffix)
    if not isinstance(gl, dict) or not isinstance(gl.get("asset"), dict):
        raise ValueError("glTF metadata must contain an asset object.")
    if str(gl["asset"].get("version", "")).split(".")[0] != "2":
        raise ValueError("Only glTF 2.x is supported")
    warnings = ["glTF scene coordinates converted from meters/Y-up to millimeters/Z-up."]
    used = list(gl.get("extensionsUsed",[]))
    supported={"KHR_materials_unlit","EXT_texture_webp","KHR_texture_transform"}
    if "EXT_texture_webp" in used or "EXT_texture_webp" in gl.get("extensionsRequired",[]):
        other_required=set(gl.get("extensionsRequired",[]))-supported
        if not other_required:
            data,count=_embedded_webp_glb(gl,data,suffix)
            warnings.append(f"Read {count} embedded WebP texture mapping(s) locally without changing image bytes.")
    required=sorted(set(gl.get("extensionsRequired",[]))-supported)
    if required:
        raise ValueError("Unsupported required glTF extensions: "+", ".join(required))
    if used:
        ignored=sorted(set(used)-supported)
        if ignored: warnings.append("Optional glTF extensions may not be reproduced: "+", ".join(ignored))
    if gl.get("skins") or gl.get("animations"):
        warnings.append("glTF skinning/animations are not evaluated; imported static mesh and node transforms only.")
    meshes = gl.get("meshes", [])
    if not isinstance(meshes, list):
        raise ValueError("glTF meshes must be an array.")
    primitive_count=0
    for mesh in meshes:
        if not isinstance(mesh, dict):
            raise ValueError("Each glTF mesh must be an object.")
        primitives = mesh.get("primitives", [])
        if not isinstance(primitives, list):
            raise ValueError("glTF mesh primitives must be an array.")
        for p in primitives:
            if not isinstance(p, dict):
                raise ValueError("Each glTF mesh primitive must be an object.")
            primitive_count+=1
            if p.get("extensions",{}).keys() & {"KHR_draco_mesh_compression","EXT_meshopt_compression"}:
                raise ValueError("Compressed glTF primitives are unsupported; export uncompressed triangles")
            if p.get("mode",4) not in (4,5): warnings.append("Non-triangle glTF primitives are ignored.")
            if p.get("targets"): warnings.append("glTF morph targets are not applied.")
    if primitive_count>10000 or len(gl.get("nodes",[]))>10000:
        raise ValueError("glTF has too many primitives or nodes")
    nodes = gl.get("nodes",[])
    counts = [0]*len(nodes)
    for it in nodes:
        ch = it.get("children",[])
        if len(ch)>len(nodes): raise ValueError("Invalid glTF child-node count")
        for child in ch:
            if type(child) is not int or not 0<=child<len(nodes): raise ValueError("Invalid glTF child-node index")
            counts[child]+=1
            if counts[child]>1: raise ValueError("Multiple-parent glTF node graph is unsupported")
    pending=[(i,0) for i, count in enumerate(counts) if not count]
    visited=0
    while pending:
        i,depth=pending.pop(); visited+=1
        if depth>64: raise ValueError("glTF scene exceeds the transform depth limit")
        pending.extend((child,depth+1) for child in nodes[i].get("children",[]))
    if visited!=len(nodes): raise ValueError("Cyclic glTF node graph")
    for sc in gl.get("scenes",[]):
        if any(type(i) is not int or not 0<=i<len(nodes) or counts[i] for i in sc.get("nodes",[])):
            raise ValueError("Invalid glTF scene roots")
    if any(not isinstance(i.get("count"),int) or not 0<=i["count"]<=_MAX_FACES*3 for i in gl.get("accessors",[])):
        raise ValueError("glTF accessor exceeds the item-count limit")
    if sum(max(0,int(i.get("count",0))) for i in gl.get("accessors",[]))>_MAX_FACES*12:
        raise ValueError("glTF accessors exceed the combined item-count limit")
    if sum(int(b.get("byteLength",0)) for b in gl.get("buffers",[]))>_MAX_TOTAL:
        raise ValueError("glTF buffers exceed the declared total-size limit")
    refs={}; total=len(data)
    missing_images = set()
    for record in [*gl.get("buffers",[]),*gl.get("images",[])]:
        uri=record.get("uri")
        if not uri or uri in refs: continue
        if uri.startswith("data:"):
            if ";base64," not in uri: raise ValueError("Unsupported embedded glTF URI encoding")
            continue
        r=_reference(uri,path.parent,path.parent)
        if r.exists():
            refs[uri]=_read(r);total+=len(refs[uri])
        elif record in gl.get("buffers",[]):
            raise ValueError(f"Missing glTF buffer: {r.name}")
        else:
            missing_images.add(uri)
            warnings.append(f"Missing glTF image: {r.name}")
        if total>_MAX_TOTAL:raise ValueError("glTF resources exceed the total-size limit")
    meshes=[];colors=[];spans=[];vcnt=fcnt=0
    unchecked_texture = False
    uv_compatible = True
    from .gltf_uv import EXT, adapt_base_uv, preserve_base_uv, repeat_equivalent_uv, transformed_uv
    from .texture_samples import (active_triangle_materials, base_color_filter_scope,
                                  constant_texture_scope, linear_neighborhoods_uniform, mipmapped_faces_uniform,
                                  requires_base_level_bilinear_proof, small_image_extrema)
    materials = [] if geometry_only else active_triangle_materials(gl)
    checked_images = set()
    image_stats = {}
    data_buffers = {}
    bin_header = 20 + struct.unpack_from("<I", data, 12)[0] if suffix == "glb" else None
    for mat in materials:
        ref=mat.get("pbrMetallicRoughness",{}).get("baseColorTexture",{})
        if ref:
            texture = gl["textures"][ref["index"]]
        if ref and (image_index := texture.get("source")) is not None and image_index not in checked_images:
            checked_images.add(image_index)
            image_ref = gl["images"][image_index]
            uri = image_ref.get("uri")
            payload = refs.get(uri)
            if uri in missing_images:
                unchecked_texture = True
            if uri and uri.startswith("data:"):
                try:
                    payload = base64.b64decode(unquote(uri.partition(",")[2]), validate=True)
                except (ValueError, binascii.Error):
                    unchecked_texture = True
                    warnings.append("Invalid base64 in a glTF base-color image.")
            if "bufferView" in image_ref:
                views, buffers = gl.get("bufferViews", []), gl.get("buffers", [])
                view_index = image_ref["bufferView"]
                if type(view_index) is not int or not 0 <= view_index < len(views):
                    raise ValueError("Invalid glTF base-color image buffer view index")
                view = views[view_index]
                buffer_index = view.get("buffer")
                if type(buffer_index) is not int or not 0 <= buffer_index < len(buffers):
                    raise ValueError("Invalid glTF base-color image buffer view buffer index")
                buffer = buffers[buffer_index]
                start, size = view.get("byteOffset", 0), view.get("byteLength")
                if type(start) is not int or type(size) is not int or start < 0 or size <= 0:
                    raise ValueError("Invalid glTF base-color image buffer view range")
                end = start + size
                buffer_uri = buffer.get("uri")
                buffer_bytes = refs.get(buffer_uri)
                if buffer_uri and buffer_uri.startswith("data:"):
                    if buffer_uri not in data_buffers:
                        data_buffers[buffer_uri] = base64.b64decode(
                            unquote(buffer_uri.partition(",")[2]), validate=True)
                    buffer_bytes = data_buffers[buffer_uri]
                if buffer_bytes is not None:
                    if not 0 <= start < end <= min(len(buffer_bytes), buffer["byteLength"]):
                        raise ValueError("Invalid glTF base-color image buffer view")
                    payload = buffer_bytes[start:end]
                    del buffer_bytes
                elif bin_header is not None and view["buffer"] == 0 and not buffer.get("uri"):
                    length, chunk_type = struct.unpack_from("<I4s", data, bin_header)
                    if (chunk_type != b"BIN\0" or not 0 <= start < end <= length
                            or bin_header + 8 + length > len(data)
                            or end > buffer["byteLength"]):
                        raise ValueError("Invalid embedded GLB base-color image buffer view")
                    payload = data[bin_header+8+start:bin_header+8+end]
            if payload is not None:
                try:
                    with Image.open(io.BytesIO(payload)) as image:
                        if image.width * image.height > _MAX_PIXELS:
                            raise ValueError("Material texture exceeds the pixel limit")
                        image.load()
                        if (stats := small_image_extrema(image)) is not None:
                            image_stats[image_index] = stats
                except OSError:
                    unchecked_texture = True
                    warnings.append("Could not decode a glTF base-color image.")
        uv_compatible=(uv_compatible and mat.get("alphaMode","OPAQUE")=="OPAQUE"
                       and not set(ref.get("extensions", {})) - {EXT})
    data_buffers.clear()
    fixed_face_materials = []
    base_color_filter = base_color_filter_scope(gl, materials, image_stats, fixed_face_materials)
    if base_color_filter == "unsupported":
        warnings.append("glTF base-color filter is not supported by the nearest-only audit. Export stopped.")
        uv_compatible = False
        unchecked_texture = True
    bounded_wrap_materials = []
    if uv_compatible:
        for material in materials:
            pbr = material.get("pbrMetallicRoughness", {})
            ref = pbr.get("baseColorTexture")
            if not ref:
                continue
            texture = gl["textures"][ref["index"]]
            if "sampler" in texture:
                sampler = gl["samplers"][texture["sampler"]]
                wraps = tuple(sampler.get(key, 10497) for key in ("wrapS", "wrapT"))
                allowed_wraps = (10497,)
                if constant_texture_scope(texture, image_stats, pbr):
                    allowed_wraps = (10497, 33071, 33648)
                elif ((base_color_filter == "linear_uniform_neighborhood"
                       and requires_base_level_bilinear_proof(sampler))
                      or (base_color_filter in ("optional_magnification_proof", "linear_uniform_neighborhood")
                          and sampler.get("minFilter") == 9728 and "magFilter" not in sampler)
                      or (base_color_filter in ("nearest_declared", "linear_uniform_neighborhood")
                          and (sampler.get("minFilter"), sampler.get("magFilter")) == (9728, 9728))):
                    allowed_wraps = (10497, 33071, 33648)
                    if wraps != (10497, 10497):
                        bounded_wrap_materials.append(material)
                if any(type(mode) is not int or mode not in allowed_wraps for mode in wraps):
                    uv_compatible = False
                    warnings.append("Base-color texture uses an unsupported wrap mode.")
                    break
    plans = adapt_base_uv(gl, materials, {id(material) for material in fixed_face_materials}) if uv_compatible else {}
    fixed_face_names = {material["name"] for material in fixed_face_materials} if uv_compatible else set()
    fixed_face_pending = fixed_face_names.copy()
    fixed_face_failed = False
    bounded_wrap_names = {material.get("name") for material in bounded_wrap_materials} if uv_compatible else set()
    wrap_pending = bounded_wrap_names.copy()
    wrap_failed = False
    uv_attribute = preserve_base_uv(gl, materials) if uv_compatible else None
    if plans or uv_attribute:
        header = json.dumps(gl, separators=(",", ":")).encode("utf-8")
        if bin_header is None:
            data = header
        else:
            header += b" " * (-len(header) % 4)
            tail = data[bin_header:]
            data = struct.pack("<4sIIII", b"glTF", 2, 20+len(header)+len(tail),
                               len(header), 0x4E4F534A) + header + tail
    scene=trimesh.load_scene(io.BytesIO(data),file_type=suffix,resolver=refs,process=False,
                             merge_primitives=geometry_only,skip_materials=geometry_only)
    z_up=np.array([[1.,0.,0.,0.],[0.,0.,-1.,0.],[0.,1.,0.,0.],[0.,0.,0.,1.]])
    for name in sorted(scene.graph.nodes_geometry):
        tf, key=scene.graph[name]
        g=scene.geometry[key]
        if not isinstance(g,trimesh.Trimesh) or not len(g.faces): continue
        vcnt+=len(g.vertices); fcnt+=len(g.faces)
        if vcnt>_MAX_VERTS or fcnt>_MAX_FACES: raise ValueError("Instanced glTF scene exceeds the mesh-complexity limit")
        if not np.isfinite(tf).all(): raise ValueError("Non-finite glTF node transform")
        material = getattr(g.visual, "material", None)
        material_name = getattr(material, "name", None)
        plan = plans.get(material_name)
        authored = g.vertex_attributes.get(uv_attribute)
        if authored is not None and authored.dtype.kind == "u":
            # The preserved accessor is raw and still uses glTF's top-left origin.
            authored = authored.astype(np.float64) / np.iinfo(authored.dtype).max
        uv = None
        if plan is not None:
            if getattr(g.visual, "uv", None) is None or getattr(material, "baseColorTexture", None) is None:
                unchecked_texture = True
            else:
                uv = transformed_uv(g.visual.uv if authored is None else authored, plan,
                                    top_left=authored is not None)
        elif authored is not None:
            uv = np.asarray(authored, dtype=np.float64)
        elif getattr(g.visual, "uv", None) is not None:
            # Restore glTF row-down coordinates before rounding to a texel.
            uv = np.array(g.visual.uv, dtype=np.float64, copy=True)
            uv[:, 1] = 1 - uv[:, 1]
        factor = plan.linear_rgb if plan is not None and uv is not None else None
        if material_name in bounded_wrap_names:
            image = getattr(material, "baseColorTexture", None)
            equivalent = (repeat_equivalent_uv(uv, g.faces, image.size, plan.wrap)
                          if plan is not None and uv is not None and image is not None else None)
            if equivalent is None:
                wrap_failed = True
            else:
                uv = equivalent
                wrap_pending.discard(material_name)
        if not geometry_only:
            colors.append(_visual(g, warnings, uv_override=uv, linear_factor=factor))
        c=g.copy();c.apply_transform(z_up@tf);c.apply_scale(1000);meshes.append(c)
        if capture_uv is True and fcnt>100_000:
            raise ValueError("Per-hit UV projection is bounded to 100,000 triangles.")
        textured = (getattr(material, "baseColorTexture", None) is not None or
                    getattr(material, "image", None) is not None)
        if not geometry_only and textured:
            if capture_uv is False or not uv_compatible or fcnt > 100_000:
                unchecked_texture = True
                continue
            from .texture_samples import source_texture_span
            span=source_texture_span(g,c.faces,fcnt-len(c.faces),_MAX_PIXELS, uv_override=uv, linear_factor=factor)
            if span is not None:
                spans.append(span)
                if material_name in fixed_face_names:
                    # Equal authored corners imply zero UV derivatives under interpolation
                    # and under the same affine texture transform at all three corners.
                    if authored is None:
                        fixed_face_failed = True
                    else:
                        corners = authored[g.faces]
                        fixed_face_failed |= not np.all(corners == corners[:, :1])
                        fixed_face_pending.discard(material_name)
            else:
                unchecked_texture = True
    if geometry_only:
        # Keep transforms and real instance boundaries; never infer groups from
        # material name or loader-generated primitive identifiers.
        joined = _assemble(meshes,None,warnings)
        # Trimesh's per-node insertion order can use synthetic primitive IDs.
        # Sort by geometry so report indices are stable across reads.
        meshes.sort(key=lambda m:(tuple(m.bounds.ravel()),len(m.faces),len(m.vertices)))
        return meshes, joined.warnings
    if wrap_failed or wrap_pending:
        unchecked_texture = True
        warnings.append("Base-color UVs with clamp or mirror wrapping could not be mapped to equivalent repeat UVs.")
    if fixed_face_failed or fixed_face_pending:
        if not fixed_face_pending and not unchecked_texture and mipmapped_faces_uniform(spans):
            base_color_filter = "mipmapped_uniform_faces"
            warnings.append("Proved that material and vertex color mask all mipmapped texture variation on each face.")
        else:
            base_color_filter = "unsupported"
            warnings.append("The nearest-only audit could not prove fixed glTF base-color UVs on every mipmapped triangle. Export stopped.")
            spans = []
            unchecked_texture = True
    if base_color_filter in ("optional_magnification_proof", "nearest_declared") and bounded_wrap_materials:
        # Require equal bilinear contributors after mapping, including ties
        # where reflection can change which neighbor a nearest lookup selects.
        base_color_filter = "linear_uniform_neighborhood"
    if base_color_filter == "linear_uniform_neighborhood" and (
        not uv_compatible or unchecked_texture or not linear_neighborhoods_uniform(spans)
    ):
        base_color_filter = "unsupported"
        warnings.append("The nearest-only audit could not prove uniform glTF bilinear neighborhoods. Export stopped.")
        spans = []
        unchecked_texture = True
    if base_color_filter == "optional_magnification_proof":
        # Minification is explicitly nearest. Prove that either possible
        # magnification filter also yields the nearest sample on every face.
        if uv_compatible and not unchecked_texture and linear_neighborhoods_uniform(spans):
            base_color_filter = "linear_uniform_neighborhood"
        else:
            base_color_filter = "nearest_assumed"
    if base_color_filter == "nearest_assumed":
        warnings.append("glTF base-color min/mag filter is unspecified; color matching assumes nearest filtering.")
    result=_assemble(meshes,colors,warnings)
    result.texture_spans=spans
    result.unchecked_texture=unchecked_texture
    result.base_color_filter=base_color_filter
    return result


def load_geometry_groups(path):
    """Geometry-only scene nodes in world millimeters; formats without node data are one group."""
    p=Path(path).expanduser().resolve()
    ext=p.suffix.lower().lstrip(".")
    if ext not in {"glb","gltf"}:
        m=load_model(p)
        return [m.mesh],m.warnings
    try:
        return _gl(p,_read(p),ext,geometry_only=True)
    except (OSError, KeyError, TypeError, IndexError, UnicodeError, struct.error) as error:
        raise ValueError(f"Cannot load {ext.upper()} model: {error}") from error


def _tag(q):
    return q.rsplit("}",1)[-1]


def _color_hex(s):
    if len(s) not in (7,9) or not s.startswith("#"):
        raise ValueError("Invalid 3MF material color")
    return [int(s[i:i+2],16) for i in (1,3,5)]


def _package_name(name):
    pure=PurePosixPath(name.lstrip("/"))
    if not pure.parts or ".." in pure.parts or "\\" in name or ":" in name:
        raise ValueError("Unsafe 3MF package path")
    return pure.as_posix()


def _xml(raw):
    upper=raw.upper().replace(b"\x00",b"")
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("DTD and XML entities are not accepted")
    try:
        return safe_xml(raw, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except DefusedXmlException as error:
        raise ValueError("DTD and XML entities are not accepted") from error


def _three(path, data):
    warnings=[]
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos=archive.infolist()
        if len(infos)>1024 or sum(i.file_size for i in infos)>_MAX_TOTAL:
            raise ValueError("3MF archive exceeds the expanded-size limit")
        names=[_package_name(i.filename) for i in infos]
        if len(names)!=len(set(names)):
            raise ValueError("Duplicate 3MF archive entries")
        name="3D/3dmodel.model"
        if "_rels/.rels" in names:
            rels=_xml(archive.read("_rels/.rels"))
            for entry in rels:
                if entry.get("Type","").endswith("/3dmodel"):
                    if entry.get("TargetMode","Internal")!="Internal":
                        raise ValueError("External 3MF model relationships are not supported")
                    name=_package_name(entry.attrib["Target"])
                    break
        if name not in names:
            raise ValueError("3MF package does not contain its model part")
        if archive.getinfo(name).file_size>_MAX_FILE:
            raise ValueError("3MF model part exceeds the size limit")
        root=_xml(archive.read(name))
    unit=root.get("unit","millimeter")
    if unit not in _UNITS: raise ValueError(f"Unsupported 3MF units: {unit}")
    factor=_UNITS[unit]
    if root.tag != "{"+_CORE+"}model": raise ValueError("Unsupported 3MF core namespace")
    if root.get("requiredextensions"): warnings.append("3MF declares required extensions; only core objects and supported colors are interpreted.")
    ns="{"+_CORE+"}"
    resources=root.find(ns+"resources");build=root.find(ns+"build")
    if resources is None or build is None: raise ValueError("3MF is missing resources or build")
    materials={}; objects={}
    for e in resources:
        t=_tag(e.tag)
        if t in ("basematerials","colorgroup"):
            colors=[]
            for q in e:
                c=q.get("displaycolor") if t=="basematerials" else q.get("color")
                if c is not None: colors.append(_color_hex(c))
            materials[e.get("id")]=colors
        elif t=="object":
            ident=e.attrib["id"]
            if ident in objects: raise ValueError("Duplicate 3MF object ID")
            objects[ident]=e
        else: warnings.append(f"Unsupported 3MF resource ignored: {t}.")
    def xf(v):
        if not v:return np.eye(4)
        a=np.array([float(x) for x in v.split()])
        if a.size!=12 or not np.isfinite(a).all():raise ValueError("Invalid 3MF object transform")
        out=np.eye(4);out[:3,:]=a.reshape(4,3).T;return out
    cache={};mesh_list=[];color_list=[];instances=vertex_count=face_count=0
    def add(ident,matrix,active):
        nonlocal instances,vertex_count,face_count
        instances+=1
        if instances>10000 or len(active)>64: raise ValueError("3MF exceeds instance/depth limit")
        if ident in active: raise ValueError("Cyclic 3MF components")
        e=objects.get(ident)
        if e is None: raise ValueError("Unknown 3MF object reference")
        o=e.find(ns+"mesh"); c=e.find(ns+"components")
        if o is not None:
            if ident not in cache:
                verts=o.find(ns+"vertices"); tris=o.find(ns+"triangles")
                if verts is None or tris is None or len(verts)>_MAX_VERTS or len(tris)>_MAX_FACES:
                    raise ValueError("3MF mesh has invalid or excessive vertex/triangle count")
                vertices=np.array([[float(v.attrib[k]) for k in ("x","y","z")] for v in verts])
                faces=np.array([[int(t.attrib[k]) for k in ("v1","v2","v3")] for t in tris],dtype=int).reshape(-1,3)
                if not len(vertices) or not np.isfinite(vertices).all() or faces.min(initial=0)<0 or faces.max(initial=0)>=len(vertices):
                    raise ValueError("3MF mesh has invalid vertex data or face indices")
                cols=[]
                for t in tris:
                    pid=t.get("pid",e.get("pid"))
                    base=t.get("p1",e.get("pindex"))
                    colors=materials.get(pid)
                    if colors is None or base is None:
                        if pid is not None and colors is None and "3MF uses a material group that is not supported." not in warnings:
                            warnings.append("3MF uses a material group that is not supported.")
                        cols.append(_MISSING);continue
                    refs=[int(base),int(t.get("p2",base)),int(t.get("p3",base))]
                    if any(i<0 or i>=len(colors) for i in refs): raise ValueError("3MF material index is out of range")
                    cols.append(_rgb(np.mean([colors[i] for i in refs],axis=0)))
                cache[ident]=(vertices,faces,np.array(cols).reshape(-1,3))
            v,f,cols=cache[ident]
            if not len(f): return
            vertex_count+=len(v); face_count+=len(f)
            if vertex_count>_MAX_VERTS or face_count>_MAX_FACES:
                raise ValueError("Instanced 3MF scene exceeds the mesh-complexity limit")
            m=trimesh.Trimesh(v.copy(),f.copy(),process=False);m.apply_transform(matrix);m.apply_scale(factor)
            mesh_list.append(m);color_list.append(cols)
        elif c is not None:
            for x in c.findall(ns+"component"):
                if any(_tag(k)=="path" for k in x.attrib): raise ValueError("Cross-file 3MF components are unsupported")
                add(x.attrib["objectid"],matrix@xf(x.get("transform")),active | {ident})
        else: warnings.append(f"Unsupported 3MF object ignored: {ident}.")
    for item in build.findall(ns+"item"):
        add(item.attrib["objectid"],xf(item.get("transform")),set())
    return _assemble(mesh_list,color_list,warnings)


def load_model(path, *, capture_uv=None) -> Model:
    """Load STL, OBJ, GLB/glTF, PLY, or core 3MF, returning millimeters and face RGB."""
    p=Path(path).expanduser().resolve()
    ext=p.suffix.lower().lstrip(".")
    if ext not in {"stl","obj","gltf","glb","ply","3mf"}:
        raise ValueError(f"Unsupported mesh file type: {p.suffix or '(none)'}")
    try:
        data=_read(p)
        if ext=="3mf": return _three(p,data)
        if ext=="obj": return _obj(p,data)
        if ext in ("gltf","glb"):return _gl(p,data,ext,capture_uv=capture_uv)
        mesh=trimesh.load_mesh(io.BytesIO(data),file_type=ext,process=False)
        if not isinstance(mesh,trimesh.Trimesh):raise ValueError(f"{ext.upper()} does not contain a triangle mesh")
        warnings=[f"{ext.upper()} has no standard length unit; interpreted as millimeters."]
        if ext=="stl":
            if b"COLOR=" in data[:80]: warnings.append("Non-standard STL embedded colors are not supported.")
            return _assemble([mesh],None,warnings)
        if b"texturefile" in data.split(b"end_header",1)[0].lower():
            warnings.append("PLY external texture maps are not loaded; embedded face/vertex colors only.")
        return _assemble([mesh],[_visual(mesh,warnings)],warnings)
    except (OSError, KeyError, TypeError, IndexError, UnicodeError, ET.ParseError,
            zipfile.BadZipFile, struct.error, zlib.error) as error:
        raise ValueError(f"Cannot load {ext.upper()} model: {error}") from error
