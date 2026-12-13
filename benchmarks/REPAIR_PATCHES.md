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

## Raster phase sensitivity
`python benchmarks/audit_voxel_isolevel.py --phases /path/to/sha-pinned.glb`

Use the optional `--phases` flag on either diagnostic to compare the
canonical grid against three grids shifted by half a pixel along camera X,
Y or both. On every grid the source and candidate remain registered, with
enclosing bounds recalculated for that phase. Canonical metrics, and the
per-view records requested by `--patches`, are unchanged. The four results
are **separate measurements**, not pooled samples and not a finer raster.
A sample on a silhouette edge can change which pixels join a patch.

On the one-voxel rib STL roundtrip, using the .50 occupancy mesh as reference
and keeping the raster settings fixed, the largest missing-silhouette patch
measured from **5.12 to 13.60 mm²** at .80 occupancy and from **13.60 to
24.52 mm²** at .90 on the 0.20 mm raster. The unshifted grid alone gave
the same 13.60 mm² in both cases. At 0.40 mm, the corresponding ranges
were 5.28–8.48 and 16.16–27.20 mm². The rounded STL vertices and
pre-export floating-point vertices are not assumed identical at silhouette
edges. These are diagnostic projected areas, not dimensions of the
printed rib or proof that any toolpath survives.

### Matched six-model rerun

The same six SHA-pinned inputs and 24 repair variants in the previous table
were rerun at 0.40 mm with four offsets (96 grid-phase reports). Every
canonical per-view record and aggregate matched the preceding results
exactly. In [the min/max results](repair_phase_ranges.csv), each reported
patch is the largest component in any of the six views *at that phase*;
patches or sample counts are not summed across phases. These are ranges of
four measurements, not guaranteed bounds.

- At .90 occupancy, all six models gain global depth agreement relative to
  .50 at every offset, but all six also acquire a larger missing-silhouette
  patch, even comparing the least affected .90 phase with the most
  affected .50 phase.
- The cat's .90 missing patch is 9.28 mm² at every offset. BoomBox is
  less stable: 2.08–6.88 mm² for the same mesh. An illustrative 5 mm²
  cutoff would classify that mesh differently across offsets; this is not
  a proposed acceptance threshold.

No geometry policy, slice, or physical validation changed in this rerun.

### Finer grids on width-calibrated ribs

This separate control compares **the same reimported STL meshes** at three
raster pitches (0.40, 0.20, 0.10 mm), with four phases per pitch. Each
candidate is compared with its original .50-occupancy rib, using one,
two, or three occupied cells across the rib. The distal cross-section
width is measured directly from the mesh and checked against the
previous [calibration and slicer inputs](voxel_rib_slicer_results.json)
by SHA-256. A raster pitch is not a nozzle or a model wall thickness.

```sh
python benchmarks/measure_isolevel_rib.py --stl-dir /tmp/rib-controls
python benchmarks/audit_rib_projection_resolution.py /tmp/rib-controls
```

Across [nine STL comparisons and 108 grid-phase reports](rib_projection_resolution.csv),
the 0.10 mm raster separated the .80 and .90 occupancy cases on all three
rib widths. For the one-cell rib the two ranges were 13.57–13.60 mm²
and 14.87–19.07 mm². The corresponding 0.20 mm ranges touched at
13.60 mm². Finer grids improved separation in this comparison, but did
not make all measurements independent of phase: the .65 case still
ranged from 2.56 to 6.82 mm² at 0.10 mm.

More importantly, at .90 occupancy, **all three ribs have the same
14.87–19.07 mm² range** at 0.10 mm even though their distal cross-section
widths are **0.12, 0.72, and 1.32 mm**. The largest missing patch describes
the difference in silhouette, not the material left at the rib. At the
narrowest width, the same earlier Orca A1 G-code retained 120 recognized
distal moves at 0.2 mm nozzle and zero at 0.4 mm, verified here by exact
STL hash. No slicer run exists in this table for the wider ribs. These
values do not support estimating printable width or nozzle suitability
from projected loss alone. No new toolpaths or physical prints were made.
