# How much one RGB sample per triangle can miss

Refs #32. This source-only diagnostic also works when the splitter cannot
export. It uses ColorSplit's experimental nearest base-color sampler. At
two independent seeded sets of 8,192 area-weighted source points, it compares:

1. Point UV color vs. the **same sampler at that face centroid**.
2. Point UV color vs. the actual imported face RGB.
3. The two centroid methods, to separate a sampler mismatch from
   within-face variation.

The denominator is sampled points in supported texture spans only. Exact RGB
differences and RGB Euclidean distances strictly above 24 are separate
counts. Supported source area is also reported; unqualified materials do
not enter the denominator as matches. Hidden and overlapping source faces
may be sampled; these are not visible-view, perceptual, renderer, or
print fidelity measurements.

## Held-out GLBs

Use importer revision `6a28e83ec89e6ca75f8acf18ddcd440736495757`. The
[corpus manifest](inputs.csv) pins hashes and credits for five object, seven
structure, and eight material holdouts. With just those 20 GLBs under
`inputs/`, for example:

```sh
PYTHONPATH=/path/to/importer-checkout/src python benchmarks/audit_source_uv_variation.py \
  --manifest benchmarks/inputs.csv /path/to/inputs/*.glb
```

[Measured counts](source_uv_variation_results.csv): 17/20 inputs had
supported UV samples; 16 of those 17 exceeded distance 24 on at least one
point in both seeds. No compared centroid pairs exceeded 24. This shows
that the variation counts cannot be explained by that magnitude of
centroid-to-centroid mismatch.

| Example | Supported source area | Points above 24 / supported points, seeds 2831 and 907 |
| --- | ---: | --- |
| Avocado | 100% | 1,865/8,192; 1,911/8,192 |
| BarramundiFish | 100% | 2,880/8,192; 2,871/8,192 |
| MosquitoInAmber | 97.31% | 3,034/7,952; 3,063/7,981 |
| SheenWoodLeatherSofa | 38.88% | 1,419/3,173; 1,347/3,182 |
| TextureSettingsTest | 3.91% | 168/315; 178/317 |
| IridescenceLamp | 100% | 0/8,192; 0/8,192 |

Do not extrapolate a large fraction from a small supported area to a whole
model. No solver changes, new splits, slicing, reports of actual color
retention, or physical prints were made. Source bytes are not redistributed.
