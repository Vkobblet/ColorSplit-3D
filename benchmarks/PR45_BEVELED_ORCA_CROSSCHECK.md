# PR #45 QA: OrcaSlicer cross-check of socket-up A1 plates

This repeats the [Bambu Studio comparison](PR45_BEVELED_A1_SLICES.md) on
the same two original synthetic upper socket parts, matching the exact
STL hash per pose. OrcaSlicer 2.5.3 slices one object and one material per
A1 plate at 0.2 or 0.4 mm nozzle diameter, with 0.1 or 0.2 mm nominal
layers respectively. Automatic normal support was enabled at 30°, bridge
exclusion was off, and Arachne was used. The existing independent
centerline audit registers each slicer's actual arranged mesh to the
ColorSplit assembly and uses the same inset mating peg core.

| Upper part | Nozzle | Orca support segments in core, down → up | Orca time, down → up | Orca support estimate, down → up |
|---|---:|---:|---:|---:|
| Straight | 0.2 mm | 633 → 0 | 2:29:38 → 2:28:40 | 0.0077 → 0 g |
| Straight | 0.4 mm | 326 → 0 | 0:37:59 → 0:37:39 | 0.0126 → 0 g |
| Offset/sheared | 0.2 mm | 610 → 0 | 2:44:04 → 2:43:08 | 0.0074 → 0 g |
| Offset/sheared | 0.4 mm | 308 → 0 | 0:41:34 → 0:41:13 | 0.0121 → 0 g |

All eight plates were warning-free single-color jobs; no model
extrusion centerline entered the nominal peg core. The two slicer
engines agreed on all eight presence/absence decisions, though their
path counts and estimates differed. On these controls, turning the
socket up keeps the part height unchanged and increases its planar bed
contact area from around 1,351.73 to 1,359.75 mm². The measured pose
changes the socket opening normal from −Z to +Z. This is not a general
bed adhesion or overhang guarantee.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 PYTHONPATH=src \
  python benchmarks/audit_beveled_orca_crosscheck.py \
    --orca /path/to/OrcaSlicer/AppRun --presets /path/to/a1/presets \
    --fixtures /path/to/beveled/seam/run \
    --bambu-results /path/to/beveled/bambu/run --work /new/output/directory
```

The two small control geometries establish a reason to consider an
**optional** print pose for narrow supported connector types after a
larger holdout. They do not justify globally flipping an output or
rewriting the assembly 3MF. No printer connection, material use,
physical fit, or release change. Generated toolpaths are not published.

Both executions reproduced the same eight input hashes, statuses and
centerline hit counts, including the four positive controls.
