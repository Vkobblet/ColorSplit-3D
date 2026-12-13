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

### Avoiding duplicate decoded materials

The scene assembly now copies the geometry without materials. The source
primitive still supplies colors and projected UV spans; there is no resize
and the image and file budgets are unchanged.

On the same pinned MosquitoInAmber byte stream, median Linux process peak RSS
of three fresh runs per case changed as follows (Python 3.12.16, Pillow 13.0.0,
Trimesh 5.2.4; prior draft `d703a815`):

| Import path | Before | After |
| --- | ---: | ---: |
| `load_model`, centroid colors | 410.2 MiB | 364.5 MiB |
| `load_model(capture_uv=True)` + 4,096 sampled surface colors | 552.5 MiB | 378.6 MiB |
| `load_geometry_groups`, materials skipped at load | 152.6 MiB | 152.7 MiB |

For the 13 Khronos object and material holdout files in the benchmark manifest,
all three import paths matched the baseline: vertex and face arrays, geometry
groups, warnings, centroid RGB, UV spans and sampled RGB as applicable.
The strict 65 mm / 2-color / 0.4 mm CLI run still refused the amber model at
the single-volume gate with no output. These measurements are not general
memory requirements or proof of printability.

## Core texture wrapping and UV sets

In addition to transformed base colors, the importer honors ordinary
[glTF sampler wrapping](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#wrapping)
and explicit base-color UV-set selection. Repeat on the default UV0 path is
unchanged. Adapted UV sets currently require dense FLOAT VEC2 data; unsupported
coordinates are refused instead of being replaced by UV0. Color lookup remains
nearest-texel, not GPU filtering or transparency compositing.

On an original 48 mm closed two-color fixture, clamped and mirrored-repeat
coordinates accidentally resolved to a single color on draft `bdf2121`. Both
now match the independently chosen texels and export two parts at Z = 24 mm.
Independent re-import found two watertight STLs and zero 3MF overlap volume
in both cases. Both have the same print STL payloads as the default repeat
positive control. The default repeat monochrome refusal still behaves the
same. This is a digital test, not a physical print or a slicer check.

### Material transparency warnings

glTF and GLB imports warn when the active scene uses BLEND or a MASK whose
opacity cannot be verified. An ordinary untextured MASK with constant alpha
at or above its cutoff, absent vertex color or RGB-only vertex color, and no
alternate material extensions does not warn. The same proof applies to a
core embedded 8-bit RGB or grayscale PNG when its chunk structure rules out
a transparency key or animation. The [PNG transparency rule](https://www.w3.org/TR/png-3/#11tRNS)
allows even RGB PNGs to carry a transparent color. The advisory reads at most
256 chunks per image and considers at most 128 distinct embedded images. It
does not copy or decode image pixels. Other textures and RGBA vertex alpha
remain unqualified for a positive cutoff. Transparent texels may lie outside
the UV island, so the warning does not assert that holes exist. Geometry-only
loading does not evaluate these warnings.
The desktop shows a separate notice beside ZIP export. It stays visible
while analyzing or exporting the same model, and clears on a new opaque file.

The splitter still treats the surface as solid RGB. No alpha clipping,
compositing, geometry changes or automatic export refusal are added. Inspect
the source and export visually before using a color score as evidence of
appearance.

Paired check against importer revision `6a28e83`: 19 inputs at 48 mm,
two colors and a 0.4 mm nozzle, including 17 original alpha controls and
two Khronos structure holdouts. The candidate kept all 17 accepted split
decisions with byte-identical print parts and both single-volume refusals.
AlphaBlendModeTest now reports both warnings; TextureSettingsTest does not.
The texture-based controls include two provably opaque UV islands that
still warn, an intentional limitation of the conservative advisory.
No slicer or physical print was run.

The PNG follow-up compared four encodings of one original control at 48 mm,
two colors and a 0.4 mm nozzle. Only opaque RGB with sufficient factor alpha
lost its warning. RGB with a transparency key, RGBA and RGB with insufficient
factor alpha still warned. All four accepted results retained identical print
payloads before and after the change. The PNG metadata check is not a
general image-validation, alpha-rendering or UV-coverage routine.
