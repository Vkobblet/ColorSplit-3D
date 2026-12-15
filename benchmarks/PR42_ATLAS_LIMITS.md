# PR #42: when rectangle coalescing loses its advantage

A follow-up to [the synthetic repeat-atlas experiment](PR42_COALESCED_FOOTPRINTS.md).
Both footprint implementations run against pinned PR #42 commit
`2fa71f405bcfc213de0d4e01d859d5eb378e8852`. This is QA code only.

## Real GLB controls

The [input manifest](inputs.csv) records attribution, checksums, and source
links. No input geometry or texture is included in this change.

| CC0 input | Atlas and coverage | Matched face/color keys in bounded iterator test |
|---|---|---:|
| Kenney Cube Pets Cat | 512², 7 spans, 28 selected faces | 450 / 450 |
| Khronos Avocado | 2048², oversized-atlas cell fallback, 4 faces | 595 / 595 |
| Khronos BarramundiFish | 2048², oversized-atlas cell fallback, 4 faces | 1,971 / 1,971 |
| RobotExpressive | No sampled texture span, negative control | Not applicable |

The bounded scan selects up to four evenly spaced faces per texture span among
faces with at most 4,000 bounding-box cells. For the cat, independently
aggregated visible face/color areas differed by at most 9.4e-12 mm²; coordinate
extents differed by at most 2.3e-13 mm. Equal results for the oversized textures
are fallback parity, not evidence that coalescing handles those atlases.
Both untouched PR #42 and the rectangle CLI refused all four assets at
`single_volume_required`, before reaching either texture audit. No export.
These standalone iterator tests do not bypass that gate in the application.

## Counterexample and adaptive choice

The cat's full iterator scan has 16,320 bounding-box cells but a coarse
upper bound of 1,264,032 rectangle candidates, because fairly small UV
footprints repeatedly select among 1,848 atlas rectangles. Rectangles alone
hit the 250,000-work cap after emitting 1,465 footprints; the original
finishes with 16,320. The adaptive prototype uses the smaller work bound per
face and caches up to four small prepared images per scan. On the cat it
completed all 16,320 footprints with the same byte fingerprint as the original.
It did not make the cat printable. Candidate counts bound the clipping loops,
not total input decoding or processing time.

## Extremely small UV paint slivers

A 4×4 synthetic atlas has one yellow column spanning a V boundary.
For a triangle corner at `U=-δ` and the opposite edge at `U=.5`, the yellow
area in a reference triangle of area .5 is `.5 * (δ/(δ+.5))²`.
The original per-footprint epsilon drops both halves at δ=6e-8 and 7e-8;
the union and adaptive check detect both colors. At smaller deltas neither
check detected the patch; at larger deltas both detected it. This is a
documented conservative disagreement at the existing numerical cutoff,
not a new printable feature or proof of arbitrary positive-area coverage.

## Reproduction and follow-up

```sh
PYTHONPATH=/path/to/pr42/src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 \
  python benchmarks/audit_pr42_atlas_limits.py --new /path/to/pr42 \
  --work /tmp/pr42-atlas-limits-NEW /path/to/cube-pets__animal-cat.glb \
  /path/to/objects-holdout__Avocado.glb \
  /path/to/materials-holdout__BarramundiFish.glb \
  /path/to/threejs__RobotExpressive.glb
```

The [JSON data](pr42_atlas_limits_results.json) identifies exact inputs and
separates direct checks from the unmodified geometry gate. Use the same
dependency environment for both processes. No change to release or production
default. Next, look for a real, texture-mapped single-volume source that
reaches the texture gate at standard settings, and check whether larger
atlases benefit from indexed, budgeted spans rather than a global rectangle
scan. Do not relax single-volume validation just to obtain a ZIP.
