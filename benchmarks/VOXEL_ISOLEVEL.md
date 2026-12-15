# Subvoxel surface placement in the repair mesh

This experiment holds the original voxel grid, morphological closing and
hole fill fixed. It changes only the marching-cubes surface from the
existing occupancy midpoint of 0.50 to 0.65, 0.80 or 0.90. On a
binary grid edge, 0.80 retreats by 0.18 mm at 0.60 mm pitch; this is not
a uniform Euclidean offset on an arbitrary surface.

```sh
PYTHONPATH=/path/to/importer-checkout/src python benchmarks/audit_voxel_isolevel.py \
  /path/to/inputs/materials-holdout__*.glb
```

The importer was `1aabc53a0486ca05e4e681ba1f1e3044af462610`. The inputs,
65 mm normalization, opaque six-view 0.4 mm raster, and 0.5 mm first-hit
tolerance match [the earlier repair diagnostic](REPAIR_PROJECTION.md).
Fox is a closed-mesh no-repair control. Candidates must be single positive
solids before and after the same validation Boolean as the existing
repair. The box regression checks that midpoint bounds and volume match
the existing Trimesh extractor and that a higher isovalue recedes on both
sides of each axis.

These are geometry-only trials; no texture scoring, splitting, connector
or wall-thickness validation, slice, or physical print was performed. A
higher first-hit score does not rule out eroded detail between raster
pixels, and volume change must not be interpreted as filament savings.

## Results

All 28 model/isolevel cases finished as single positive solids. The
midpoint reproduces earlier source-hit, common-hit and within-tolerance
counts for all seven repaired models; BarramundiFish has one more
candidate-only raster hit at the midpoint. For the shared source pixels
and missing-source penalty, the fraction within 0.5 mm improved as
follows (one global isolevel per column, no per-model tuning):

| Model | 0.50 | 0.65 | 0.80 | 0.90 |
| --- | ---: | ---: | ---: | ---: |
| BarramundiFish | 49.26% | 66.16% | 77.84% | 81.91% |
| BoomBox | 37.09% | 52.82% | 68.06% | 76.52% |
| GlamVelvetSofa | 62.01% | 76.01% | 83.78% | 86.71% |
| Lantern | 74.48% | 88.25% | 91.29% | 90.89% |
| MaterialsVariantsShoe | 48.58% | 65.73% | 76.70% | 81.18% |
| SheenChair | 54.62% | 71.48% | 81.13% | 84.33% |
| WaterBottle | 54.11% | 70.74% | 78.28% | 84.00% |

Silhouette IoU increased on all seven at 0.90 versus the midpoint.
Lantern did slightly better on depth at 0.80 than at 0.90, and the 0.90
variant reduced its volume by 17.1% versus the midpoint. The reference
includes raw open surfaces; neither lower volume nor a depth score proves
that thin walls survived. Validate narrow features, raw surface drift,
and final color and assembly on an independent set before considering
a production preset. Do not silently replace the existing repair.

See `khronos_voxel_isolevel_results.json` for hashes and complete metrics.
