# Can existing shells be printed in their own solid colors?

A repair-free route would print each existing shell in one solid
filament. As a triage question, can that retain the imported
surface color even with a separate freely chosen RGB for every
shell? This is not a test of the beta's two-output splitter.

Six manifest-pinned GLBs (Kenney cat and chest, Khronos ToyCar,
BarramundiFish and Avocado, and RobotExpressive from the three.js
gallery) were checked on beta.1 tree `1229b760` and the draft UV
importer tree `aeaa68ab`. Consult `inputs.csv` for rights and
creators; the source GLBs are not distributed. Both revisions had
the same measurements, and neither measured ToyCar: its per-hit
UV import exceeded the existing 100,000-triangle cap.

Normalize to 65 mm and trace six opaque orthographic first-hit
grids at 0.8 mm pitch, twice with different grid origins. Assign
hits to the unchanged edge-connected shells from
[the geometry audit](VISIBLE_SHELLS.md). Sample the imported RGB
with per-hit UV where available, face RGB otherwise. For any
pair on the same shell separated by more than 48 on a single
RGB channel, no one color can be within RGB distance 24 of
both. For each shell, greedily match distinct opposing hits and
use the strongest channel, never summing the channels. Each
pair guarantees at least one mismatched hit. This produces a
conservative score ceiling, not the best achievable score.
A separate ceiling also counts hits on open or nonpositive
shells as not reproduced. Neither ceiling assumes a limit on
the number of filament colors; overlaps are reported separately.

| Asset | All shell color ceiling | Closed-only shape and color ceiling | Positive overlaps |
| --- | ---: | ---: | ---: |
| Kenney cat | 96.56–96.58% | 90.66–90.79% | 5 |
| Kenney chest | 67.08–67.54% | 0% | No closed shells to compare |
| RobotExpressive | 75.31–75.78% | 70.11–70.14% | 17 |
| Avocado | 73.85–73.86% | 66.10–66.27% | No pair to compare |
| BarramundiFish | 66.62–66.76% | 66.62–66.76% | 2 |

BarramundiFish is the clearest counterexample to a geometry-only
shortcut: **all** sampled hits landed on positive closed shells,
yet at least one third cannot match if every shell must have a
single RGB. Repairing the two overlaps alone does not address
that limitation. The chest has an independent topology problem.
On the cat the centroid-only comparison found 682–683 mandatory
mismatches, while UV probes found 690–692. On Avocado the centroid
bound was more pessimistic (3,343–3,345 versus 3,263–3,272).
RobotExpressive used imported face colors, not UV probes.

The percentages refer to sampled projected hits, not true
surface area or perceptual agreement under a render. No
visibility through transparent objects, material appearance,
newly exposed shell surfaces, geometry changes, printability,
assembly or physical fit was validated. These bounds do not
apply to cutting a shell into further parts, adding inserts,
painting, or changing filament within a shell.

```sh
PYTHONPATH=<checkout>/src python benchmarks/audit_source_shell_colors.py \
  --source-tree <checkout> --root <directories with inputs.csv assets> \
  --output /tmp/source-shell-colors.csv
```

See `source_shell_colors_beta_results.csv` and
`source_shell_colors_uv_results.csv`.

## Tighter optimistic bound and a tested assignment

The disjoint-pair ceiling can be loose when many distinct tones
are too far apart. For any one RGB within distance 24 of a set
of hits, projecting those hits onto any direction `d` must
place them in an interval of width at most `48 * ||d||`. Project
onto 13 integer axial and diagonal directions and take the
smallest maximum window count for each shell. This is still
optimistic: different projections may choose different hits.
The integer width is floored exactly since projected RGB codes
are integers. Separately evaluate a deterministic set of RGBs
from frequent colors, populated bins, mean and median, then
bounded coordinate refinements. The best actual hit count is a
lower bound on the best digital assignment, not a physical
filament specification. The exhaustive small-grid test verifies
both inequalities against a known optimum.

On the exact beta tree, the intervals below enclose the tested
limits across two grid origins and pitches 0.8 and 0.4 mm
(minimum tested score through maximum certified ceiling).
They concern **all** existing shells, before checking their
geometry or overlaps.

| Asset | Tested score to optimistic ceiling |
| --- | ---: |
| Kenney cat | 79.35%–82.81% |
| Kenney chest | 40.88%–42.61% |
| RobotExpressive | 75.31%–75.78% |
| Avocado | 40.50%–42.38% |
| BarramundiFish | 30.52%–31.71% |

Within each grid the bounds coincide for RobotExpressive. Its
range across grids is sampling variation, not optimizer
uncertainty. Fish has only 0.43–0.53 percentage points between
the tested color assignment and the ceiling within each grid.
The previous 66.62–66.76% bound was safe but too optimistic;
cutting the colored regions matters much more here than finding
a better single RGB for the shell. ToyCar was still not measured.
No fixtures were printed or emitted from this audit.

Rerun the same command with `--interval --pitch 0.8` or
`--interval --pitch 0.4`, into separate output files. See
`source_shell_color_interval_08.csv` and
`source_shell_color_interval_04.csv`.
