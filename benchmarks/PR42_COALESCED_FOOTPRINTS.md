# PR #42: independent rectangle-sweep experiment

The prior [repeat-atlas audit](PR42_REPEAT_ATLAS.md) found a one-texel color
loss and a large time cost in the new exhaustive check. This experiment runs
the exact same pinned PR #42 CLI, then replaces only its private footprint
iterator in a separate Python process. It changes no product code, release,
threshold, or slicer setting.

## Method

The prototype combines horizontally and vertically adjacent texels only when
their original RGB values are identical. It clips each rectangle in
barycentric space within each repeat tile and applies the same material color
factor. It does not merge approximate colors. Half-open floor bounds avoid
giving two colors to a surface whose U or V is exactly on a texel boundary.
Noisy or oversized atlases fall back to the cell iterator; candidate rectangles
and fallback cells share one 250,000-work-unit budget. A run's diagnostic
`texel_cells` field counts visited positive-area polygons, not physical texels,
under the QA replacement.

In the differential audit, 77 UV maps include randomized signed repeats,
constant U/V, and exact boundaries. The test compares per-color barycentric
area and min/max extents against the existing check, requires total area 0.5,
and requires each candidate color/texel witness to exist in the original
positive-area records. A noisy texture exercises exact fallback; extreme
repeats check the work cap in both modes.

## Reproduction

From an independent checkout of the QA branch, using the same installed Python
dependencies as PR #42, point at a clean checkout pinned to
`2fa71f405bcfc213de0d4e01d859d5eb378e8852`:

```sh
PYTHONPATH=/path/to/pr42/src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 \
  python benchmarks/audit_pr42_coalesced.py --new /path/to/pr42 --work /tmp/pr42-coalesced-NEW
```

The work directory must not exist. Source GLBs are generated locally.
Each CLI call runs in a fresh process, with a 60-second timeout and Linux peak
RSS. A ZIP is checked on disk. Where both paths complete successfully, the
harness checks SHA-256 equality for the print and fit STL bytes, human-readable
instructions, assembly diagram, and contents of the embedded 3MF, excluding
ZIP metadata and the diagnostic counters in the report.

## Observed results

| Synthetic repeat fixture | PR #42 per cell | QA rectangles | Comparison |
|---|---:|---:|---|
| repeat-32-clean | 6.683 s | 3.907 s | 9 identical payload entries |
| repeat-64-clean | 14.432 s | 1.900 s | 9 identical payload entries |
| repeat-96-clean | 35.551 s | 1.873 s | 9 identical payload entries |
| repeat-128-clean | 45.414 s | 2.185 s | 9 identical payload entries |
| repeat-256-clean | 54.137 s | 1.851 s | PR #42 exhausted its texel budget; candidate wrote a valid ZIP |
| repeat-64-marked | 9.316 s | 1.862 s | Both refused the same yellow texel (14,52); no ZIP |

On the 128 px fixture, the original completed this run; it timed out in the
prior run. Treat this as a paired observation, not a repeatable speed ratio.
Peak RSS stayed between 90 and 92 MiB. The [JSON results](pr42_coalesced_results.json)
include exact source fingerprints and payload hashes.

## Limits and next step

These are low-entropy synthetic repeat textures and a noisy iterator control,
not representative production throughput or new printable characters.
Wall times are single observations, not controlled repeat medians.
The prototype's budget uses a different work unit, so matching results on the
completed controls do not establish equivalence for all inputs. In particular,
small-cell numerical area thresholds, noisy mixed materials, span
preprocessing/cache cost, and large real atlases need independent tests before
a product change. No Windows UI, slicing, physical printing, or fit was run.
