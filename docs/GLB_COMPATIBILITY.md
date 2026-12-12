# Experimental compressed-texture import

This branch imports core GLB geometry with embedded, single-frame `EXT_texture_webp` texture images. The loader bounds-checks the GLB and image buffer views, checks media type/frame count/pixel budget, and maps the embedded image to the local reader in memory. It does not write or modify the input. The original binary image and mesh buffers are not re-encoded.

The application still samples a texture at each face's UV centroid. Texture detail within a triangle, runtime material effects, alpha compositing, WebP sidecars and animated WebP are not supported here. Draco-compressed geometry remains unsupported by this branch. Prefer an uncompressed geometry export if that extension is required; do not strip the required extension without decoding it.

Generated regression fixture: a colored, textured box exported with embedded WebP, mesh bounds and sampled RGB verified. Negative controls: image index out of bounds and binary view extending beyond the declared buffer.
