# Seven structure and texture validation inputs

Seven independently authored CC BY 4.0 or CC0 Khronos samples bring the public
manifest to **50 inputs**, plus three generated controls. These seven are
deliberate format stress tests, not seven more figurines or a random sample.
Their source revision, exact file hashes, creators and rights are pinned in
`inputs.csv`. No source model or textures are redistributed.

## Strict and opt-in repair outcomes

Tested beta.1 source `7f5e0d3c3dcfc8162bcc8700baa0dea28499110f` (the same
tree as the release) and draft importer
`6a28e83ec89e6ca75f8acf18ddcd440736495757`, both at 65 mm, two colors,
0.4 mm nozzle and a 40 s attempt cap. Across 28 attempts all were controlled
refusals; both revisions gave the same gate reason in each case.

| Khronos sample | Strict | Opt-in repair |
| --- | --- | --- |
| AlphaBlendModeTest | No single solid | No assemblable cut |
| MorphPrimitivesTest | No single solid | No assemblable cut |
| MorphStressTest | No single solid | Shape P95 2.050 mm |
| NormalTangentTest | No single solid | Repaired geometry not a single solid |
| RiggedFigure | Monochrome | Monochrome |
| TextureCoordinateTest | No single solid | Color threshold |
| TextureSettingsTest | No single solid | Color threshold |

The alpha test had OPAQUE, MASK and BLEND entries; alpha is not composited.
Morph targets and animation poses are not applied. The rigged figure is
monochrome in the imported rest geometry. Normal maps are not base color.
See [attempts](khronos_structure_holdout_results.csv) for times and metrics.

## Independent check of clamp and mirror

The official [TextureSettingsTest description](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/TextureSettingsTest/README.md)
explains its clamp and mirror cases. The benchmark reads the SHA-pinned raw
indices, UVs and PNG texels, folds **discrete** texel indices by the glTF
mode and registers the six affected primitives to the imported faces by
triangle geometry. At centroid locations away from texel-grid edges,
beta.1 matched 14/22 nearest RGB texels; the draft matched 22/22. Two
centroids on or near edges are excluded and reported. Two additional
off-center probes per triangle matched 48/48 in the draft; the beta did
not expose projected spans for this mixed-wrap fixture and is unmeasured
there. This does not cover the default-repeat primitives, back-face
visibility, GPU filtering, or all possible UV layouts.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/run.py \
  --filter structure-holdout__ --output /tmp/structure --download --timeout 40 --jobs 2
PYTHONPATH=/path/to/checkout/src python benchmarks/check_core_sampler_reference.py \
  /tmp/structure/inputs/structure-holdout__TextureSettingsTest.glb
```

[Raw per-primitive comparisons](khronos_core_sampler_reference_results.json).
The draft improves texture sampling on this file but still refuses output.
No parts, slicer results, or physical validation are claimed.
