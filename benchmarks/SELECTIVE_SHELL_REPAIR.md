# Selective repair while preserving already closed pieces

This experiment takes three fixed models from the visible-shell audit:
BoomBox, GlamVelvetSofa and Avocado. It keeps the same 65 mm registration,
uses the draft importer tree `aeaa68abac021e0ffba95cae1a132fc0fb8e03d1`,
and compares 0.60 and 0.85 mm voxel pitch. The control is the existing
whole-model repair at the same pitch, not the released application's
complete split pipeline.

* Keep each positive closed component in its original position after a
  Boolean validity check. Use the existing repair on each open component
  independently, without changing its scale or position. Do not repair
  inward closed cavities, omit small components or use the visibility
  measurements to drop occluded components.
* Union the full set only if every component has a valid candidate.
  Distinguish a positive-volume union from a single connected body. Do not
  export either.
* Compare six registered directions at 0.4 mm raster pitch in two phases,
  counting source hits within 0.5 mm, missing/extra hits and common-depth
  P95. This treats the object as opaque and does not check UV agreement or
  physical manufacturability.

Reproduce with `PYTHONPATH=DRAFT/src python
benchmarks/audit_selective_shell_repair.py --source-tree DRAFT --manifest
benchmarks/inputs.csv --root STAGED_INPUT_DIRS --output details.json
--csv selective_shell_repair_results.csv`.

## Measured result

All six combinations validated every individual shell. The selective
Boolean result was connected only on GlamVelvetSofa and Avocado.
[BoomBox and both other models](selective_shell_repair_results.csv)
improved on the depth metric, but this was not a color-split trial.

| Input | Whole repair, source depth match at 0.60 mm | Selective, same pitch | Selective connected bodies at 0.60 / 0.85 mm |
| --- | ---: | ---: | ---: |
| BoomBox | 37.09–37.15% | 99.15% | 8 / 3 |
| GlamVelvetSofa | 62.01–62.18% | 98.62–98.78% | 1 / 1 |
| Avocado | 44.63–44.86% | 93.31–93.34% | 1 / 1 |

At 0.85 mm the selective results were 98.76–98.80%, 98.02–98.08%
and 90.54–90.61%, respectively. Neither method missed a sampled source
ray in these grids, but that does not constrain the added silhouette.
Even the 0.60 mm selective GlamVelvetSofa candidate added 867–984
projected hits across six views, and Avocado added 261–277. The many
unchanged exterior hits can mask changes to small components. The
disconnected BoomBox candidates are not a replacement for the existing
single-volume input. None of these candidates justified removing a color,
shape, or assembly gate. No export, slicer, or physical print was tested.
