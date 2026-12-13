# Localized visible changes after mesh repair

Global agreement can improve while one visible defect grows. The
read-only `--patches` option in `audit_repair_projection.py` and
`audit_voxel_isolevel.py` groups problem pixels on each of the six
registered source/candidate views. It separates four distinct cases:
new and missing silhouette pixels, inward depth shifts and outward depth
shifts. Common pixels are only counted when the shift exceeds 0.5 mm.

Each case reports its total pixels, number of 4-connected components,
area of the largest component and its bounding box in that view's
camera coordinates. The reported area is projected pixel area, not
triangle surface area. Areas on different views overlap and must not
be added together. The raster can miss sub-pixel or occluded features.
This diagnostic does not change any repair or export decision.

```sh
python benchmarks/audit_voxel_isolevel.py --patches /path/to/sha-pinned.glb
python benchmarks/audit_repair_projection.py --patches /path/to/sha-pinned.glb
```

A shifted-box control checks signs and conserves all existing counts.
A same-area control separates an edge-connected block from four
isolated pixels. Diagonal contact alone does not join patches.

## Results on pinned inputs

Settings: 65 mm model extent, fixed 0.60 mm voxel grid, 0.40 mm raster,
0.50 mm depth tolerance. For each category, the table uses the **largest
single component found in any one of the six views**.

| Model | Global depth match, .50 → .90 occupancy | Largest missing-silhouette patch | Largest outward-depth patch |
| --- | ---: | ---: | ---: |
| BoomBox | 37.09% → 76.52% | 0 → 6.88 mm² | 1,877.12 → 481.76 mm² |
| Lantern | 74.48% → 90.89% | 0.16 → 6.24 mm² | 39.84 → 24.48 mm² |
| BarramundiFish | 49.26% → 81.91% | 0 → 1.28 mm² | 346.24 → 128.32 mm² |
| Kenney cat | 50.31% → 88.04% | 0 → 9.28 mm² | 842.88 → 47.04 mm² |
| Kenney orc | 60.69% → 85.08% | 0.16 → 3.68 mm² | 482.88 → 144.96 mm² |
| Kenney female-A | 51.29% → 79.57% | 0.16 → 2.40 mm² | 393.44 → 43.36 mm² |

[All 24 variants and their SHA-pinned inputs](repair_patch_results.csv).

Even the more accurate outer depth can come with lost silhouette. The
existing aggregate counts and depth match are unchanged by enabling the
patch report. Trimesh/Manifold binary repair variants here are diagnostic,
not automatically selected by ColorSplit.

Using the earlier original one-voxel rib as a positive reference at .50
occupancy, a .40 mm raster reports a missing patch of 8.32 mm² at .80 and
22.24 mm² at .90. At .20 mm raster both variants show 13.60 mm² despite
different true cross-section widths in the independent rib test. Sampling
density/phase can hide changes; interpretation should not conflate mesh
raster pitch, nozzle width and actual toolpaths. No new slicing or printing
was run.
