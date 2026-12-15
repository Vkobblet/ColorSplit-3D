# Do independent color cleanups agree across views?

The [patch absorption experiment](RGB_PATCH_ABSORPTION.md) only simplified
each view in isolation. Here the exact same 15-color palettes on the same
three pinned assets are checked against 30,000 deterministic area-weighted
source surface probes per model. The same probes are used in two grid
phases. Six cameras at 0.2 mm pitch and 65 mm model size use the prior method.

A probe can use the nearest sampled pixel only if that camera's first hit
is on the same source triangle and the depths differ by at most 0.4 mm.
Two screens are reported separately:

* **Exact texture RGB:** the actual barycentrically sampled source probe
  and pixel must have identical RGB, within distance 24 of a palette color.
* **Near texture RGB:** the RGB distance between source probe and pixel
  may be up to 8, but both must be in tolerance and have the same nearest
  palette index before cleanup. If a cleaned label is then outside RGB24
  at the source probe, it remains in the comparison and is counted separately.

For any surface probe seen by at least two eligible views, check if their
chosen palette indices differ after cleanup. Report distinct probes and
pairs of views separately: one probe can disagree in several pairs.
The baseline is zero disagreement by construction, not a claim that the
raw camera views or their sampled RGBs always match. Opaque first-hit
registration excludes occluded points, different triangles, and many
texture boundaries. This is diagnostic evidence of differing choices on
the same patch of source surface; neither screen is an unbiased estimate
for an entire model. No parts were generated or sliced.

Reproduce with the [palette budget audit](RGB_PALETTE_BUDGET.md) command
using `benchmarks/audit_rgb_cross_view.py` instead. Test controls cover a
tilted triangle and a closer occluder, and distinguish one conflicting
surface probe from multiple conflicting view pairs.

## Result

Conflicting distinct surface probes / distinct probes with multiple
eligible views, separately for phases (0, 0.5) and (0.5, 0.5):

| Model | Exact RGB, both phases | Near RGB, both phases |
| --- | ---: | ---: |
| Avocado | 6/2895, 9/3365 | 110/17696, 100/17410 |
| Corset | 0/2665, 0/2467 | 3/5819, 3/5857 |
| SheenChair | 0/25, 1/53 | 6/2863, 9/3254 |

The exact screen excluded too many SheenChair probes to interpret its
zero confidently. The relaxed screen has more evidence and finds
conflicts on all three assets. It also finds 5–12 affected view votes per
condition where the new color leaves tolerance at the actual source
probe, although it was valid at the raster pixel center. Thus shared
labels and checks at original surface points are needed before treating
a per-view proposal as a geometry instruction. These counters do not
measure the rate on all surface points or certify any print. Exact counts
(including compared pairs and excluded-vote denominators) are in
`rgb_cross_view_results.csv`.

## Can a witness-based consistency check fix it?

The optional `--consensus` pass either keeps or reverts each original
whole-patch proposal. At an eligible registered point, all views started
with the same label. If two views propose the same new label, their
patch decisions must agree. If they propose different labels, or only
one proposes a change, revert the conflicting moves. Also revert moves
that leave tolerance at a source probe. Those rejections propagate along
linked patch decisions. This is a feasibility check on the supplied
proposals and sampled points, not a new 3D segmenter.

Choose moves using the 30,000 original probes (seed 81531). Check them
with another 30,000 probes (seed 91531), without modifying the decisions.
The second set is independent of the first **within the same model and
phase**, not a different set of assets. The two phase runs use the same
two sets of 3D probe coordinates. The original measurements were
reproduced before applying the new check.

| Model | Proposed pixel changes kept, two phases | Held-out conflicts before → after, two phases | Held-out over-tolerance view votes before → after |
| --- | ---: | ---: | ---: |
| Avocado | 83.52–87.21% | 95→40, 117→49 | 7→4, 14→10 |
| Corset | 98.70–98.95% | 1→1, 6→5 | 14→14, 10→9 |
| SheenChair | 99.88% | 11→11, 10→9 | 10→10, 6→5 |

All six fitted runs have zero remaining conflicts and zero RGB24
violations on their fitted witnesses. None is clean on the independent
probe set. The test removes some bad proposals on Avocado and leaves
most simplification intact on SheenChair, but a sampled check does not
prove global agreement. Do not promote it to a production acceptance
rule. See `rgb_cross_view_consensus_results.csv` for denominators and
full counts. Regression controls verify transitive veto propagation and
conflicting choices against an unchanged view.
