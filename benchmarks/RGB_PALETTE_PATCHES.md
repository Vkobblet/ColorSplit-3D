# Projected color islands after palette fitting

The previous [palette budget audit](RGB_PALETTE_BUDGET.md) scores RGB
agreement without requiring a spatially usable color assignment.
This experiment reuses the better of its two measured palettes at
8 and 15 colors, without retuning them to this run. Avocado uses Lloyd;
Corset and SheenChair use greedy coverage. These are the same three
pinned opaque source assets and exact importer tree as that audit,
not an independent model holdout. The coarse half-cell phase exactly
reproduced the six previous matched-vote counts.

At 65 mm model size, each of six orthographic views was sampled at
0.2 and 0.4 mm pitches and two grid phases, for 24 aggregate conditions.
Only first hits carrying a supported base-color UV sample enter the
RGB calculation. Each is assigned the nearest palette RGB byte triplet.
The CSV reports both all assigned labels and the subset still within
Euclidean RGB distance 24. Unsupported and out-of-tolerance hits do
not join a matched color patch.

Patches are four-connected same-label pixels whose neighboring depths
differ by at most 0.8 mm. We count the matched hits in patches that lack
even one location where the same patch covers every sampled center in
a disk of diameter 0.4, 0.8 or 1.2 mm. The 0.4 mm disk is omitted at
0.4 mm pitch because it would inspect just one pixel. This probe is
discrete and view-dependent, not a continuous width, a nozzle-size
requirement, or a slicer/assembly test. Adjacent steep facets may be
split, separate views can see the same surface, and tiny regions may
look different at other phases. A wide patch can still contain thin
branches; this measurement counts only patches with no qualifying core
anywhere. The source texture and geometry are never altered.

Tests confirm a thin stripe differs from a wide patch, a depth step
splits identical RGB, and out-of-tolerance pixels cannot provide
a false matched core. Reproduce using the palette budget command but
substitute `benchmarks/audit_rgb_palette_patches.py`.

## Result

At 0.2 mm pitch (range over the two phases):

| Model | RGB match, 8 → 15 colors | Share of matched hits in patches without a 0.8 mm sampled core, 8 → 15 colors |
| --- | ---: | ---: |
| Avocado | 89.08–89.10% → 98.14–98.15% | 3.10–3.17% → 4.07–4.09% |
| Corset | 97.82–97.84% → 99.63–99.66% | 29.00–29.06% → 30.49–30.57% |
| SheenChair | 99.87–99.89% → 99.98–99.99% | 6.44–6.51% → 15.25–15.28% |

Corset illustrates why a high RGB score is insufficient: almost every
sample can be assigned a close RGB, but about three in ten matched votes
land in patches without a sampled 0.8 mm core. Coarser sampling returns
a similar 30.53–30.66% on Corset at 15 colors, but 12.19–12.34% on Avocado
instead of 4.07–4.09%. Neither grid is an exact physical answer. Adding
colors can fragment a nearest-color map even as RGB agreement improves.
A later audit should test whether adjacent compatible colors can absorb
fine regions without sacrificing matching votes. Do not equate any
component counts to numbers of separate printed parts. No printing or
slicing was done. Raw counts: `rgb_palette_patch_results.csv`.
