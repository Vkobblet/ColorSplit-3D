# glTF alpha coverage is not measured by the opaque split score

The [glTF material specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#alpha-coverage)
uses three behaviors: OPAQUE ignores alpha; MASK shows a fragment only
at or above the cutoff (default 0.5); BLEND composites its contribution
with the background. A base RGB color does not express these behaviors.

The original synthetic fixture is the format-parity tapered solid.
Its blue upper half never changes. The eight GLBs have bit-identical
geometry chunks and base RGB, varying only the red lower material's
alpha factor, mode, and cutoff. They contain no textures, vertex color,
transmission materials or extensions. The independent expectation in
the results applies to the red material's rendered contribution, not
physical mesh removal or a proposal to print a hollow shape.

```sh
python benchmarks/gltf_alpha_control.py /tmp/glb-alpha
python -m colorsplit split /tmp/glb-alpha/mask_below.glb \
  --size 48 --colors 2 --nozzle 0.4 -o /tmp/mask-below.zip
```

[Sixteen actual split attempts](gltf_alpha_results.csv) compared the
released beta tree and the draft UV-transform tree at a 48 mm target
with a 0.4 mm nozzle setting. Both accepted all eight cases with
48 input faces, 100% RGB agreement according to the program, and no
alpha-specific warning. Reopened ZIPs contained two single-material
STLs whose payload hashes were identical for all variants in both
trees. This result is appropriate for the five opaque controls but
misses coverage in three cases: discarded MASK (.25 with default
cutoff), discarded BLEND (zero), and background-dependent BLEND (.5).
Neither the zero shape distance nor 100% reported color is proof that
the visible contribution was matched.

A conservative follow-up should explicitly qualify or refuse cases
where the importer cannot verify opaque coverage. Keep the opaque
default, explicit opaque with zero alpha, MASK at the cutoff, and
MASK cutoff zero distinct; do not strip mesh faces or invent fill
geometry silently. Alpha texture samples, per-vertex alpha, and
transmissive PBR effects need their own controls. This change only
records QA evidence; it does not change the importer, export policy,
or slicer, and the fixtures were not physically printed.

## Texture, vertex, and material alpha together

The stronger original control adds a two-texel RGBA PNG to the lower
part. Both texels have the same red RGB and alphas 192/255 and 1.
Nearest filtering and clamping are explicit. The GLB probe reads the
PNG, material factor and actual vertex attributes independently of
ColorSplit, at triangle centroids registered to UV (0.25, 0.5) and
(0.75, 0.5). With MASK cutoff 0.50 and alpha 0.75 in both the material
factor and COLOR_0 VEC4, the products are **0.423529 and 0.562500**.
The first fragment is discarded and the second kept. Dropping any one
multiplier would keep both. The controls (OPAQUE, COLOR_0 VEC3, factor
alpha one, or full texture alpha) keep both probes.

```sh
python benchmarks/gltf_alpha_product_control.py /tmp/glb-alpha-product
python -m colorsplit split /tmp/glb-alpha-product/mask_vec4.glb \
  --size 48 --colors 2 --nozzle 0.4 -o /tmp/mask-multilayer.zip
```

[All ten exact beta/draft runs](gltf_alpha_product_results.csv) accepted
with score 1.0; each produced the same two print STL payload hashes, and
none mentioned alpha specifically. The generic centroid-color warning
was present even for the opaque control. Import initially estimating
opaque face color and verifying print volume does not verify the
coverage of the original material.

This fixed two-point oracle does not test GPU sampling on edges or
arbitrary transparency. It does not interpret alpha as a mechanical
hole, change the importer, or run a slicer.

## Coverage qualification without rendering

The independent GLB audit enumerates core primitives reachable from the default
scene (first scene as a documented fallback, or all nodes when no scenes are
declared). It counts unique mesh primitives, not instances. Following the
[glTF alpha rules](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#alpha-coverage),
it classifies OPAQUE by mode; BLEND remains unqualified. For MASK it multiplies
material alpha by the minimum over all vertex alphas and all base-color texels.
Missing or VEC3 vertex color and absent base-color texture each imply an alpha
multiplier of one. A lower bound at or above the cutoff proves opaque coverage
for the supported inputs. A lower bound below cutoff is **not** proof that
a used fragment is discarded: the two minima might not occur together or UVs
may never reach a low-alpha texel.

```sh
python benchmarks/audit_gltf_alpha_bounds.py /path/to/structure-holdout/inputs/*.glb \
  /tmp/glb-alpha-product/*.glb > /tmp/alpha-bounds.json
```

[Hash-pinned results](gltf_alpha_bounds_results.csv): 14 Khronos GLBs from
the [structure holdout](STRUCTURE_HOLDOUT.md), 148 reachable primitives.
Of these, 143 were OPAQUE, three MASK bounds fell below cutoff (0.25, 0.50,
0.75), and two BLEND primitives were unqualified. All five non-opaque
primitives came from AlphaBlendModeTest. On the layered controls, the three
keep-both MASK variants were proven opaque and the discard/keep variant
was not. The latter finding agrees with the independent registered probes.

This diagnostic is for well-formed core GLB only, with bounded embedded
8-bit PNG/JPEG and dense float or normalized unsigned vertex alpha. External
or alternative texture sources, sparse VEC4 and unsupported MASK inputs
are reported unmeasured. Material variants are not evaluated. This only
qualifies alpha coverage, not transmission, appearance, rendering,
geometry, color fidelity or printability. It changes no production gates
and does not propose converting transparent pixels into physical openings.

## A UV island can avoid transparent texels

Four original controls reuse the same 48-triangle solid, red RGB everywhere
in the mask texture, and alpha texels 0 and 1. Cutoff is 0.8. The sampler
is clamped, explicitly non-mipmapped, and uses the same min/mag filter.
An independent oracle reads the encoded image, face indices, and UVs.
For this two-texel 1D fixture, the alpha function is monotonic under either
filter; the interval between used UV vertex extrema bounds every face.
It also records each red triangle centroid independently.

| Filter and used U range | Sampled alpha bounds | Red centroids kept |
| --- | ---: | ---: |
| Nearest, 0.625–0.875 | 1–1 | 24/24 |
| Linear, 0.625–0.875 | 0.75–1 | 20/24 |
| Linear, 0.8125–0.9375 | 1–1 | 24/24 |
| Nearest, 0.125–0.375 | 0–0 | 0/24 |

The whole-image bound cannot prove opacity in any of the four cases. A
warning should say opacity could not be verified, not that holes were found.
Conversely, assuming nearest filtering would misclassify the second case.
This is not a GPU oracle for mipmapping, anisotropy, material extensions
or general UV atlases.

```sh
python benchmarks/gltf_alpha_uv_island.py /tmp/glb-alpha-islands
python -m colorsplit split /tmp/glb-alpha-islands/linear_island.glb \
  --size 48 --colors 2 --nozzle 0.4 -o /tmp/linear-island.zip
```

[Eight exact beta/draft runs](gltf_alpha_uv_island_results.csv) accepted at
score 1.0, with identical sets of two print STL payload hashes and no
alpha-specific warning. No importer, export policy, slicer or physical
print changes were made.
