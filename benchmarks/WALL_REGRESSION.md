# Comparative thin-feature screen

This diagnostic compares two already aligned positive single solids in the
same assumed print orientation. Use the same dimensions and registration;
it does not fit one mesh to the other. It is not in the production solver
or print planner.

```sh
python benchmarks/audit_wall_regression.py /tmp/rib-stls/r1-50.stl \
  /tmp/rib-stls/r1-90.stl --width 0.4
```

On 16 shared-height XY sections it intersects the part of the candidate
removed by circular opening with the part the reference opening retained.
That finds regions now too narrow for the chosen geometric width, without
flagging an unchanged thin feature simply because it already exists.
A minimum patch area of half the squared width suppresses small corner
artifacts. Missing sections produce an explicit incomplete result; short
features between samples and entirely deleted patches can go undetected.

The 24 comparisons use the [same synthetic ribs](VOXEL_RIB_HOLDOUT.md)
and their unchanged midpoint fixtures as references. All used 16 shared
sections. The only three flags were for the one-voxel rib. Each flag
occurred in all 16 samples:

| Width chosen for check | Reconstructed rib width | Earlier matching Orca distal moves |
| --- | ---: | ---: |
| 0.4 mm | 0.12 mm | 0 |
| 0.4 mm | 0.24 mm | 60 |
| 0.2 mm | 0.12 mm | 120 |

Exact synthetic STL hashes link the six previously sliced variants to the
comparisons. The screen detected the known missing-path case but flagged
two others that retained paths. This supports an advisory or conservative
experimental veto, not prediction that a particular slicer will omit the
rib. These were existing toolpaths, not new slicing or physical prints.
For the width checks and hashes see `voxel_rib_wall_regression.json`.

## Three independently sourced Kenney models

```sh
PYTHONPATH=/path/to/importer-checkout/src python benchmarks/audit_voxel_isolevel.py \
  --compare-walls /path/to/cube-pets__animal-cat.glb \
  /path/to/mini-dungeon__character-orc.glb /path/to/mini-characters__character-female-a.glb
```

Using the same pinned importer and input hashes as the preceding holdout,
all 18 real-mesh pairings had 16 shared-height sections. Three pairings
flagged: the cat at 0.80 with 0.4 mm width, and at 0.90 with both widths,
two sampled heights for each. The two other models did not flag, but
that does not show acceptable shape or digital printability: the raw
geometry test still found large deviations. No new real-model slice or
print was performed and the repair default is unchanged. See
`kenney_wall_regression_results.json`.

## Optional missing-footprint report

The default screen still compares only surviving material. Add
`--removed` to separately measure reference section area that is absent
even after padding the candidate by 0.05 mm in XY. The result uses the
same sampled heights and area floor, and breaks each loss down into
material kept or rejected by the reference circular opening. Rejected
regions can include sharp corners, not necessarily a distinct thin
feature. The 0.05 mm slack is an evaluation tolerance, not automatic
registration or a printing tolerance. Lost footprints are evaluated
even if the candidate is empty at a sampled Z; features that fall
between sample heights can still be missed.

On an original 0.12 mm distal rib, trim away the protrusion at
X = 7.25 mm with a closed half-space cut (keep X ≤ 7.25 mm). The
legacy width-0.4 screen gave no new-thin flags. The optional report
found rejected-region loss at 16/16 heights, with a largest patch of
0.729 mm² reaching the distal edge. A uniformly shrunken wide box also
lost footprint, but only in the opening-retained category above the
area floor. Identical fixtures and the 0.025 mm XY translation control
had no missing flags. Across the 24 earlier rib pairings, all six
identities gave no missing flags; the 18 thinner variants lost
opening-retained footprint, so counting any missing patch would be
too broad for an automatic veto. The preceding legacy results are
unchanged numerically.

[Summary of the 26 comparisons](removed_rib_footprint.csv). These
measure registered geometry in sampled sections, not printable wall
width or the physical survival of a part. No new slicer run or
physical print was performed.
