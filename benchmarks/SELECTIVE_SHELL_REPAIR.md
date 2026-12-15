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

## Does the geometry improvement unlock the existing split?

A follow-up injects each same-frame repaired body only at mesh preparation,
then runs the exact draft split with all remaining gates unchanged:
65 mm, two colors, 4,000 scoring samples, 0.4 mm nozzle, 1.50 mm
P95 shape limit and 95% color threshold. Both connected candidate models,
both pitches and both repair strategies produce eight trials. BoomBox
was excluded because its selective repair was disconnected.

| Model | Whole shape P95 at 0.60 / 0.85 mm | Selective shape P95 | Remaining gate |
| --- | ---: | ---: | --- |
| GlamVelvetSofa | 0.634 / 0.910 mm | 0.223 / 0.348 mm | No qualifying opposing-color planes; one cluster covers 98.4–99.0% of scoring samples |
| Avocado | 1.828 / 2.137 mm | 0.469 / 0.673 mm | 16 planes considered per selective repair, best score 29.675% / 25.775% |

The Avocado whole repairs stopped at the shape gate. Both selective
repairs passed that gate but stopped at the color gate, before attempting
joints. All eight trials refused and produced **zero parts**. The
[results](selective_split_gate_results.csv) also record independent
2,000-point surface probes per direction with different seeds.

On 50,067 visible Avocado UV hits (six opaque views at 0.4 mm pitch),
even assigning each hit independently to its nearest color from
the **actual two-color solver palette** puts only 27.00% / 26.55%
within RGB distance 24. This is a ceiling for those particular palettes
and sampled source colors, not for all possible palettes or for a printed
result. GlamVelvetSofa had no supported UV base-color hits for this check;
its normal-map texture is not a base-color texture. No model was exported,
sliced or printed.

Reproduce with `PYTHONPATH=DRAFT/src python
benchmarks/audit_selective_split_gates.py --source-tree DRAFT --manifest
benchmarks/inputs.csv --root STAGED_INPUT_DIRS --output results.csv`.
