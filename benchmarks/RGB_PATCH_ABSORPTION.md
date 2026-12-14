# Absorbing small projected color islands without new RGB misses

This follow-up to [the projected color island audit](RGB_PALETTE_PATCHES.md)
keeps the same 24 conditions, meshes, palettes, views, and RGB24 match
criterion. It operates on each matched projected view separately.
An original patch without a 0.8 mm sampled disk core may take the color
of an immediately adjacent **original** core-bearing patch, but only
when every donor vote stays within RGB distance 24 of the new color.
Adjacent pixels must satisfy the same 0.8 mm depth step limit. When
several anchor colors work, select the smallest summed squared RGB error,
with color index as a deterministic tie break. This is a single pass;
original anchors are never changed and uncovered pixels stay uncovered.

The runtime audit checks that no matched vote is lost and no moved vote
remains coreless under the same 0.8 mm test. Separate sums report added
RGB error within the allowed tolerance. This tests a local label-map
operation, not an actual change to a source texture or print model.
Silhouettes, joints, slicing, and physical print were not tested.
Run the command from the preceding audit with
`benchmarks/audit_rgb_patch_absorption.py` instead.

At 15 colors and 0.2 mm pitch (range over the two phases):

| Model | Matched votes without a 0.8 mm sampled core, before → after | Matched votes relabeled | Total squared RGB error change |
| --- | ---: | ---: | ---: |
| Avocado | 4.07–4.09% → 3.10–3.14% | 0.85–0.86% | +0.76–0.79% |
| Corset | 30.49–30.57% → 29.90–30.01% | 0.37% | +0.10–0.11% |
| SheenChair | 15.25–15.28% → 5.66–5.74% | 9.05–9.12% | +2.22–2.24% |

The 0.4 mm grid preserves the pattern: SheenChair improves by about
9.5 percentage points, Corset by less than one. The baseline matched
counts and patch statistics agree exactly with the preceding audit in
all 24 conditions. No threshold-matched votes were lost, but their RGB
error can increase. This is worth exploring for some inputs, not a
general solution to fragmenting color regions and not production code.
The next step is to check whether changes chosen independently from
different views agree on the same underlying surface.
See `rgb_patch_absorption_results.csv` for raw values.
