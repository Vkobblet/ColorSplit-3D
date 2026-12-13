# Experimental compressed-texture import

This branch imports core GLB geometry with embedded, single-frame `EXT_texture_webp` texture images. The loader bounds-checks the GLB and image buffer views, checks media type/frame count/pixel budget, and maps the embedded image to the local reader in memory. It does not write or modify the input. The original binary image and mesh buffers are not re-encoded.

The application still samples a texture at each face's UV centroid. Texture detail within a triangle, runtime material effects, alpha compositing, WebP sidecars and animated WebP are not supported here. Draco-compressed geometry remains unsupported by this branch. Prefer an uncompressed geometry export if that extension is required; do not strip the required extension without decoding it.

Generated regression fixture: a colored, textured box exported with embedded WebP, mesh bounds and sampled RGB verified. Negative controls: image index out of bounds and binary view extending beyond the declared buffer.

## 4K glTF base-color images

The base-color limit for glTF/GLB is 16,777,216 pixels per image, which
includes a standard 4096 × 4096 image. It also applies to the experimental
projected-UV path. Images above the bound are still refused; no implicit
resize or compression is applied. The existing combined embedded WebP
budget stays at 32,000,000 pixels. OBJ limits and encoded file/resource
limits did not change.

The regression control stores one differently colored texel in a
4096 × 4096 PNG. Both transformed centroid sampling and a projected hit
return that exact color. A 4097 × 4096 fixture is refused, and a separate
WebP test exercises the combined limit.

In a local Linux CLI run, the Khronos CC BY model
[MosquitoInAmber](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/MosquitoInAmber/README.md)
went from a texture-size error to importing 14,349 triangles. The peak
process RSS was about 410 MiB in that strict run (old early refusal:
192 MiB). This is one measurement, not a resource guarantee. The strict
split still refused because the mesh did not form one solid; opt-in
repair also refused (shape P95 15.8002 mm at 65 mm size). No bundle,
slicing, physical printing, or reproduction of transparent material
effects is claimed.
