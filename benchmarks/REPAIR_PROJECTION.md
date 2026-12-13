# Opaque silhouette and first-hit depth after voxel repair

This diagnostic does not change the mesh repair, export, or acceptance code.
It tests the eight hash-pinned Khronos material holdout files with the
importer from `1aabc53a0486ca05e4e681ba1f1e3044af462610`:

```sh
PYTHONPATH=/path/to/importer-checkout/src python benchmarks/audit_repair_projection.py \
  /path/to/inputs/materials-holdout__*.glb
```

All meshes are normalized to 65 mm longest side before the existing repair
runs at 0.60, 0.85, and 1.20 mm pitch. Triangles are treated as opaque.
The same source-anchored 0.4 mm pixel centers are used for six orthographic
views of each candidate. The metric counts first-hit depths within 0.5 mm
over all source-hit pixels, counting a missing output hit as a mismatch.
Silhouette IoU also penalizes pixels where only the candidate has a hit.
Depth P95 is for shared hits only; it does not include missed pixels.
The raw nearest-surface metric uses 2,000 deterministic samples per
direction and can include interior or occluded surfaces.

This is a fixed-resolution geometry diagnostic, not continuous surface or
print validation. Glass/alpha are not simulated, coordinates may repeat
across viewpoints, and a thin feature can fit between pixels. No color
score, split, slice, or physical print is attempted. Two analytic
regression controls distinguish an invisible buried shell from a shifted
exterior that introduces both lost and extra silhouette.

## Results

All 21 repair trials (seven meshes × three pitches) gave a single positive
solid. Fox was a weld-only control: no geometric mismatch at any pitch.
All seven repaired meshes improved on the first-hit measure at the smaller
pitch, but none reached 75% of source pixels within 0.5 mm even at 0.60 mm.
All seven at 0.60 mm had raw bidirectional P95 below 1.50 mm on the
independent sample. Those are diagnostic scores, not solver acceptance:

| Repair pitch | Raw P95 range | Source pixels within 0.5 mm | Silhouette IoU |
| --- | ---: | ---: | ---: |
| 0.60 mm | 0.565–1.405 mm | 37.1–74.5% | 86.8–97.2% |
| 0.85 mm | 0.811–1.739 mm | 16.8–41.6% | 78.2–95.6% |
| 1.20 mm | 1.157–2.115 mm | 5.1–23.3% | 73.7–94.3% |

For example, BoomBox at 0.60 mm had 97.2% silhouette IoU and raw P95
0.581 mm, yet only 37.1% of source view hits stayed within 0.5 mm in depth.
Nearest-surface distance can be small when the first hit along a view
moves substantially, and silhouette alone cannot measure that change.
Do not infer printing or visible detail preservation from a closed solid
or loosen the production gates on this evidence. Per-model counts and
input hashes are in `khronos_repair_projection_results.json`.
