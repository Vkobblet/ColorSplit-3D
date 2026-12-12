# Optional local Draco decompression

ColorSplit's normal Python split command works without Node and does not invoke this tool. For a static embedded GLB 2.0 with required Draco geometry compression, use Node 20+ and the pinned dependencies once:

```sh
cd tools/gltf-compat
npm ci --ignore-scripts
npm test
node normalize-draco.mjs /path/input.glb /path/output.glb
```

The converter reads a local file, decompresses existing Draco geometry with the upstream decoder, and rewrites to a **new** GLB path without Draco. It compares all decoded index and vertex attribute arrays, texture bytes with material bindings and base texture sampler, and model matrix/scene references after reading the output back. It never writes over the source or any other existing output. The original compressor's prior quantization cannot be reversed. Colored images are neither resampled nor uploaded; if embedded WebP remains, use the WebP-capable ColorSplit import branch. Other tools may handle different extension combinations.

The deliberately small scope is embedded single-buffer static triangle GLBs only. It rejects URI-backed buffers/images, animation/skin/morph/sparse primitives, unknown extensions, and overly large inputs. It does not repair geometry, separate the model, infer a printable palette, or generate STL. Reading this code changes neither the Python defaults nor the packaging. The bundled tests generate geometry from code and do not include licensed third-party assets. Dependencies have their own licensing; only their exact metadata and integrity-pinned lockfile are committed.
