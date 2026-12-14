# When the number of filament colors is the bottleneck

This audit isolates palette approximation from repair, cut placement, and
assembly. It does not change the splitter or its acceptance threshold.

Three SHA-pinned opaque Khronos assets (see the existing object and material
holdout records) were loaded with UV capture on importer tree
`aeaa68abac021e0ffba95cae1a132fc0fb8e03d1` (PR #35). Six orthographic
first-hit grids use 0.4 mm pitch at 65 mm model size. Supported base-color UV
hits in the unshifted grids fit palettes. Separate half-cell-offset grids
evaluate them. This is a grid holdout on the **same assets and textures**,
not a new model holdout. The evaluated subset is 49,983/49,983 Avocado,
51,433/51,433 Corset and 66,028/66,182 SheenChair first hits.
A vote counts if the source sample is at Euclidean distance ≤24 from any
palette byte RGB. View-projected votes are not surface area, visual judgments,
a physical filament gamut, or the splitter's full score.

| Model | Two colors: Lloyd / max-coverage greedy | Two colors: any palette, upper bound | Best feasible coverage at 4 / 8 / 15 colors |
| --- | ---: | ---: | ---: |
| Avocado | 27.46% / 64.73% | ≤85.45% | 74.10% / 89.02% / 98.16% |
| Corset | 60.48% / 69.65% | ≤100% | 87.31% / 97.80% / 99.65% |
| SheenChair | 95.57% / 96.44% | ≤100% | 99.32% / 99.88% / 99.98% |

Avocado's actual prior 0.60 mm selective-repair solver palette covers 27.19%
on this held-out grid. Greedy selection improved it substantially in the
geometry-free comparison, but even an optimal two-color palette cannot cover
95% of these sampled RGB votes. The upper count is 42,706 of 49,983 before
percentage rounding. The same calculation is inconclusive for that target
on Corset; on SheenChair a feasible palette already clears it. For four or
more colors this bound is trivial on all three assets. None of these
results certifies geometric segmentation, printable inserts, or assembly.
No parts were generated, sliced, or physically printed in this audit.

The greedy search maximizes new fit-grid coverage per step over observed
RGB and two staggered byte lattices. Lloyd uses the importer's existing
weighted clustering on the same fit votes. The arbitrary-palette upper
bound partitions all RGB byte centers into inclusive boxes of side 8 or 16
bytes. A box claims a demand color if its exact minimum Euclidean distance
to that box is ≤24. Every legal center is in exactly one box; taking the
sum of the K largest individual box coverages (capped by the total vote
count) ignores overlaps, so cannot underestimate. It can overestimate
badly: a box claims all RGB reach from its different possible centers,
although only one center may be chosen. Tests include that case, the
inclusive distance boundary, and a palette whose best first center is
not an observed RGB.

See `rgb_palette_budget_results.csv` for raw counts and candidate palettes.
Reproduce with `PYTHONPATH=<PR35 checkout>/src python benchmarks/audit_rgb_palette_budget.py
--root <object assets directory> <material assets directory>
--source-tree <PR35 checkout> --output <csv>`. The runner verifies asset
hashes and records the source tree.

## Tightening the upper bound without trusting an optimizer

On the exact same votes, split each demand weight into two nonnegative
pieces: the residual weight and a reweighted portion. Count the entire
residual weight (even if it is never covered); bound the other portion by
the sum of the K largest reweighted cell coverages. Taking the minimum
of this new bound and the original bound cannot exclude any byte palette.

A bounded SciPy/HiGHS LP proposes a reweighting on a small active set of
cells. Additional high-weight cells are added between attempts. Every
candidate is rounded and clipped to a 1/1024-vote fixed-point reweighting;
the verifier checks the weight range and sums **all** cell coverages with
integer arithmetic. The bound is valid even if the LP terminates early or
the active set is incomplete. An exhaustive small-set test compares it
with exact unions. The LP is a proposal engine, not the proof.

| Model | 2 colors: new upper | 4 colors: new upper | 8 colors: new upper |
| --- | ---: | ---: | ---: |
| Avocado | ≤70.55% | ≤82.05% | ≤97.61% |
| Corset | ≤73.35% | ≤93.89% | ≤100% |
| SheenChair | ≤96.95% | ≤99.65% | ≤100% |

Upper percentages are rounded upward; exact counts are in
`rgb_palette_tight_results.csv`. No two- or four-color palette can
reach 95% of these votes on Avocado or Corset. This still does not rule
out an eight-color palette reaching 95% on Avocado, and says nothing
about whether the color regions can be built as printable pieces.
All previously measured feasible palette counts are unchanged.
Reproduce with the command above plus `--tighten`. The bounded solver
may find different reweightings depending on runtime; the verification
rule stays the same. Measured using SciPy 1.17.0. No production change.
