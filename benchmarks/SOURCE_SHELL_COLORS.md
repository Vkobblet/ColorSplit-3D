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

## More colors per shell, before any geometric constraint

At 0.4 mm raster pitch (not a nozzle or layer setting), also
relax the problem so **every** source shell gets its own palette
of up to four arbitrary RGBs. The upper bound replaces each
one-dimensional window with the best union of K equal-width
windows, found by dynamic programming on the projected
integer histogram. The lower bound adds one actual RGB at a
time by scoring the remaining unmatched hits. A weighted small
comparison against all candidate interval unions verifies the
projection calculation. This is a color-only relaxation:
hits may use any of a shell's colors, even if they cannot be
separated, printed or assembled as real parts. In particular,
a budget of four per shell does not mean four spools total.

| Asset | Two colors per shell | Three colors per shell | Four colors per shell |
| --- | ---: | ---: | ---: |
| Kenney cat | 93.93–99.93% | 99.95–100% | 99.99–100% |
| Kenney chest | 72.61–75.63% | 97.99–98.92% | 99.76–100% |
| RobotExpressive | 100–100% | 100–100% | 100–100% |
| Avocado | 71.75–75.59% | 78.91–88.16% | 84.33–94.33% |
| BarramundiFish | 55.06–59.52% | 69.47–77.10% | 82.91–91.05% |

Each row brackets the digital assignments on the two grids
(minimum tested score through maximum certified ceiling).
Even four free colors per fish or avocado shell could not
reach 95% of the projected hits on these samples. For
RobotExpressive, two colors per shell already cover all
imported hits in this metric, but only 94.37–94.60% of hits
were on positive closed shells. The cat's closed-only
shape-and-color ceiling was about 93.10% with two or more
colors per shell; the chest had no closed shells. No printing,
repair, cutting, or assembly is implied. ToyCar was not
measured due to the existing input cap.

Use `--palette-budget 4 --pitch 0.4` with the same audit;
the report includes budgets one through four. See
`source_shell_color_budget_04.csv`.

### RobotExpressive: removing open shells changes the silhouette

The diagnostic [audit_shell_loss.py](audit_shell_loss.py) renders exactly the
same six opaque first-hit grids before and after dropping non-positive shells
from the pinned 65 mm RobotExpressive input, using the release engine. A lost
first hit can have no replacement (silhouette hole), a deeper replacement, or
a same-depth replacement within 0.00001 mm. These are counts of projected
pixels, not surface-area, watertightness or collision measurements.

| Pitch / phase | Original hits | Removed hits | Silhouette holes | Deeper replacements | Same depth |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.8 / 0 | 6,317 | 356 | 156 | 200 | 0 |
| 0.8 / ½ | 6,330 | 329 | 121 | 208 | 0 |
| 0.4 / 0 | 25,387 | 1,429 | 599 | 830 | 0 |
| 0.4 / ½ | 25,293 | 1,366 | 546 | 820 | 0 |

A pair of 33- and 34-triangle shells accounts for 948 and 909 removed
hits at 0.4 mm (about two thirds of the loss in each phase). Dropping
them is not equivalent to losing a few stray triangles: the most affected
view loses about 12% of its original first hits, and the maximum
per-view P95 recess is about 28.2 mm. Prefer investigating these two
shells before a whole-model repair. Repair success, additional Boolean
overlap and physical printability remain untested.

Reproduce with `PYTHONPATH=<release-checkout>/src python benchmarks/audit_shell_loss.py --source-tree <release-checkout> --output <new.json> <models>/threejs__RobotExpressive.glb`.
The [report](robot_shell_loss.json) includes the version, input hash and
welded geometry fingerprints, not model geometry. Two different Python hash
seeds generated identical reports on Linux; the internal numeric shell
indices alone were not stable across processes.

### Exact zero-area cleanup restores both RobotExpressive shells

The [cleanup audit](audit_zero_area_shells.py) removed only triangles with
exactly zero area in both the raw and position-welded mesh. It does not
drop a nonzero raw triangle that happened to collapse in the weld. It also
refuses cleanup unless the result is a closed, consistently wound positive
volume. In the 65 mm RobotExpressive control the two target shells needed
one and two such deletions, respectively. Both became watertight with 32
triangles and about 73.14 mm³ each. Neither shell moved any vertices in
the weld. Cat and Avocado were negative controls: no accepted deletion,
and their closed-shell coverage did not improve.

| 0.4 mm phase | Closed-shell coverage before | After |
| --- | ---: | ---: |
| 0 | 23,958 / 25,387 (94.37%) | 24,906 / 25,387 (98.11%) |
| ½ | 23,927 / 25,293 (94.60%) | 24,836 / 25,293 (98.19%) |

Removing the three raw faces caused no first-hit, silhouette, 0.00001 mm
depth, or sampled RGB changes across all 63,327 projected hits in the four
grids. RGB uses the original face mapping and color samples; this is not a
claim that a printable palette retains all colors. Two of four candidate
Boolean pairings involving the recovered shells still overlap (4.11 and
4.20 mm³). Thus the repair is locally shape-preserving, but does not
supply disjoint parts or prove assembly. No slicer run, export, production
default or physical test was involved.

Run the same pinned command above with `audit_zero_area_shells.py` instead.
The [numeric result](robot_zero_area.json) was byte-identical across two
Python hash seeds; it contains no redistributable model geometry.

### Static trimming does not determine how pieces go together

For each of the two repaired-shell pairs, the
[pair audit](audit_robot_pair_overlap.py) tried two Boolean differences:
give the overlap to the repaired gray shell, or give it to the neighboring
gold shell. This diagnostic uses just the two bodies involved in each
collision, not the full model. Both orders retained two connected positive
solids and gave residual measured overlap no greater than 0.00000003 mm³.
On these pairs all original faces are uniform RGB per shell, so changes in
first-hit mesh ownership proxy for sampled color changes.

| Owner of overlap | Silhouette changes across the two 0.2 mm phases | First-hit color changes | Sampled clear withdrawals per pair |
| --- | ---: | ---: | ---: |
| Gray (repaired) | 0 and 0 | 0 and 0 | 14/26 and 14/26 |
| Gold (neighbor) | 19 and 36 | 0 and 0 on common hits | 0/26 and 0/26 |

Gray ownership also preserved depth within 0.00001 mm on all 14,277
projected source hits. Gold ownership changed depth in three common hits
in one pair. This raster and Boolean result is for the pinned engine and
model; it is not an exact statement about continuous coverage.

Moving the gray shell along each of 26 fixed directions was sampled
approximately every 0.36 mm. With gray ownership, both pairs sampled
clear along −Z; with gold ownership, every direction tested collided in
both pairs. Sampling cannot rule out between-step collisions or prove that
other directions or rotation would fail. No manufacturing clearance was
added; full-model neighbors, continuous paths, slicing and physical fit were
not tested. Do not export these pairs as printable parts.

Use the same pinned command with `audit_robot_pair_overlap.py`.
[Numeric report](robot_pair_overlap.json); no mesh or proprietary assets
were added.

### Continuous clearance: paired pockets pass, full-model certification does not

The [clearance trial](audit_robot_clearance.py) uses the release's
double-precision `face_envelope` to cover the continuous −Z withdrawal
path with a conservative cubic clearance around each gray shell. Both gold
hosts were cut to that path plus 0.015 mm cutting margin. A pass here means
at most 0.00001 mm³ measured inner intersection with the tested solid; it
does not measure manufacturing tolerances.

| Nominal clearance | Removed from each gold host | Pair-only envelope | Envelope overlap with another shell, per side |
| --- | ---: | --- | ---: |
| 0.10 mm | 4.956–5.049 mm³ | 2/2 clear | 0.00983 and 0.00996 mm³ |
| 0.25 mm | 6.071–6.163 mm³ | 2/2 clear | 0.28294 and 0.32356 mm³ |
| 0.40 mm | 7.151–7.239 mm³ | 2/2 clear | 1.00519 and 1.08975 mm³ |

The full-scene test included the other 23 positive shells for each mover;
none of the 39 unresolved shell bounds reached either swept envelope.
In every trial a third closed shell (one per side) intersected the
clearance envelope. This blocks certification for the tested clearance
and direction, not proof that the actual part will collide
or that a different path cannot work. The cube is more conservative than
a Euclidean ball near corners. No physical fit, full-model assembly order
or slicer run was tested.

Unlike the static zero-clearance trim, adding practical clearance changed
the pair silhouette. At 0.10 mm the 0.2 mm projections had 19–20
silhouette pixel changes per phase per pair; at 0.40 mm, 72–73.
These are local projected effects, not a whole-figure fidelity score.
The [numeric report](robot_clearance.json) was byte-identical across two
Python hash seeds. Run the same pinned command with
`audit_robot_clearance.py`; no print artifacts were produced.

### Rounded clearance confirms the obstruction is not a cube-corner artifact

The optional `--round-buffer` diagnostic leaves both gold cuts identical
and brackets a Euclidean clearance ball with two convex polyhedra. The
inscribed hull lies entirely inside the requested radius; the
circumscribed hull contains the ball. The sweep of each hull is a union of
triangle prisms expanded by that hull. A positive-volume overlap with the
inner envelope rules out the requested clearance, while a clear outer
envelope can certify it to the checked numerical tolerance. Outcomes in
between are inconclusive.

| Nominal clearance | Inscribed overlap, left / right | Circumscribed overlap, left / right |
| --- | ---: | ---: |
| 0.10 mm | 0.00370 / 0.00285 mm³ | 0.00530 / 0.00448 mm³ |
| 0.25 mm | 0.16408 / 0.19640 mm³ | 0.20610 / 0.24396 mm³ |
| 0.40 mm | 0.64538 / 0.72469 mm³ | 0.76660 / 0.85539 mm³ |

The same two non-host shells intersected even the inner bounds in all six
tests. Thus this −Z withdrawal does not keep a round gap of 0.10 mm or
greater with the tested cuts. This does not show that the unexpanded part
collides or that no other route exists. A synthetic diagonal blocker
separately verifies that the box approximation can falsely flag a round
gap; this occurred in the control, not on this robot. A second synthetic
location tests the inconclusive state.

[Numeric report](robot_clearance_round.json), reproduced byte for byte
with two Python hash seeds. No slicer run, printable output or physical
test. Run the same pinned command with `--round-buffer` added.

### Tilting cannot fix insufficient clearance at the same installed pose

The `--pose-buffer` diagnostic tests the stationary, fully installed pose
before searching for a direction. It uses the same 0.10 mm cube-cut hosts
and dilates the solid with separate convex buffers around its individual
triangles, not one hull that could fill real concavities. Positive
intersections with inscribed buffers are geometric witnesses of a shortfall.
Volumes are maximum single-piece witnesses, never sums.

| Tested round radius | Negative-X shell | Positive-X shell |
| --- | --- | --- |
| 0.05 mm | No witness at pose | No witness at pose |
| 0.06 mm | Insufficient | No witness at pose |
| 0.07 mm | Insufficient | Insufficient |
| 0.08 mm | Insufficient | Insufficient |
| 0.10 mm | Insufficient | Insufficient |

At 0.10 mm the lower witnesses were about 0.00335 and 0.00266 mm³,
against the same two non-host shells. A change of approach direction
alone cannot supply a gap that is absent in the final configuration.
No-witness rows are not exact lower bounds on the gap and do not imply
a clear path, given finite numerical tolerances. Next candidates are a
local cut on the obstructing shells or a different installed pose, with
shape comparison. No new approach directions were swept in this follow-up.
[Numeric report](robot_clearance_pose.json), byte-identical across two
Python hash seeds. No export or physical result.

### Small relief cuts clear both foot paths, but not the whole assembly

The `--secondary-cut` trial cuts the two additional obstructing shells
along the same −Z envelope. It refuses to modify a second shell if more
than one known blocker is found per foot, if the blocked geometry is
unresolved, if the shell disconnects, or if more than 5% of its volume
would be removed. Both reliefs were made before testing either foot.
Unchanged raw faces, including open shells, remain in the full-scene
projection reference and preview.

| Nominal clearance | Removed per secondary shell | Both foot envelopes against whole scene | Missing silhouette pixels, two phases |
| --- | ---: | --- | --- |
| 0.10 mm | 0.01775–0.01941 mm³ (0.026–0.029%) | Clear to the audit tolerance | 24 / 20 of about 101,000 per phase |
| 0.25 mm | 0.33633–0.38108 mm³ (0.499–0.566%) | Clear to the audit tolerance | 60 / 54 of about 101,000 per phase |

At 0.10 mm the primary cuts alone lost 21 / 20 silhouette pixels,
so the secondary cuts account for 3 / 0 more in these projections.
Depth changed by more than 0.10 mm at 22 / 13 common hits after both
cuts, versus 15 / 13 after the primary cuts alone. These sample counts
do not establish exact shape, color, wall thickness or physical fit.

Four static overlaps (maximum about 1.74 mm³) still involve the changed
shells elsewhere in the scene. The result only clears continuous
translations for two feet with all other geometry held fixed; it does not
verify the complete model can be printed and assembled. No STL, 3MF,
slicer run or physical test. Use the same pinned command with
`--secondary-cut`. [Numeric report](robot_clearance_secondary.json).

### Remaining overlaps: same-color fusions are candidates, not a complete fix

The `--secondary-cut --overlap-graph` audit evaluates all pairs of the
24 positive shells, not just pairs touching the modified hosts. It records
the two original 0.4 mm projected first-hit counts per shell for visibility
context. A face-color label counts as known uniform RGB only when there is
one RGB value and no captured texture span covers any face of that shell.
Unknown color is not a match.

| Stage | Positive overlap edges | Same uniform RGB | Different uniform RGB | Color unknown |
| --- | ---: | ---: | ---: | ---: |
| After zero-area cleanup, before pocket cuts | 19 | 7 | 2 | 10 |
| After both sets of cuts, 0.10 mm | 17 | 7 | 0 | 10 |
| After both sets of cuts, 0.25 mm | 17 | 7 | 0 | 10 |

No Boolean pair returned an unresolved result at the diagnostic threshold.
Three same-color components (4, 4 and 2 shells, all RGB 202,147,56) cover
the seven same-color edges, including the four remaining near modified
shells. The ten edges with unknown colors require separate treatment;
the largest remaining measurable intersection is about 98.22 mm³.
Neither the 39 unresolved source shells nor any new union was evaluated as
a printable solid in this audit. Fusing same-color candidates still needs
a shape, appearance, overlap and path recheck, and it cannot resolve the
whole figure on its own.

[Numeric graph](robot_overlap_graph.json) records the source colors, the
shell fingerprints and the positive overlap edges. Use the same pinned
command with both flags; the graph is the `overlap_graph` member.

### Three same-color unions reduce the remaining overlap graph

The `--secondary-cut --overlap-graph --fuse-uniform` trial joined
each of the three verified uniform-gold groups into one connected positive
solid by double-precision Boolean union. Mixed or unknown RGB and any
disconnected union are refused. Unchanged faces keep their original UV
mapping in the before/after raster; rebuilt faces must have a verified
constant color. Comparison starts from the already-relieved model, not
from the original uncut scene.

| Clearance cut | Positive shells | Positive overlap edges | First-hit appearance changes after union |
| --- | ---: | ---: | --- |
| 0.10 mm | 24 → 17 | 17 → 8 | No silhouette, >0.00001 mm depth or RGB changes in 202,650 hits |
| 0.25 mm | 24 → 17 | 17 → 8 | No silhouette, >0.00001 mm depth or RGB changes in 202,580 hits |

Counts use both phases of the same six 0.2 mm projections. Two of the
ten preceding unknown-color overlap edges now share endpoints after the
unions; all eight remaining edges still have unknown color compatibility.
The largest overlap remains about 98.22 mm³. Both previously checked
−Z foot envelopes remain clear in each variant. None of the 39 unresolved
source shells was promoted to a positive solid. This is a geometric
simplification, not a demonstration of assembly or printability.
[Numeric report](robot_fusion_results.json); no mesh or print artifact.

### The two largest remaining overlaps are buried in the sampled exterior

The `--residual-audit` extension tries both Boolean ownership choices
for each of the two largest residual overlaps after fusion. Both involve
one 5,693.48 mm³ shell with two source RGB values and separate 220.56 mm³
shells with uniform RGB. The three original shells have no captured
texture spans. The two pairs were trimmed in **independent** trials, not
both at once.

| Choice in each pair | Volume removed from trimmed shell | Residual pair overlap |
| --- | ---: | ---: |
| Trim the smaller uniform shell | 44.53% | 0 mm³ measured |
| Trim the larger multicolor shell | 1.73% | 0 mm³ measured |

Both choices left two connected positive solids. For both clearance-cut
baselines and both phases of the six 0.4 mm projections, the overlap
volume never appeared at first-hit depth. All trim variants showed zero
silhouette, depth (>0.00001 mm), or same-depth shell ownership changes.
The endpoints themselves were visible: the larger shell received about
11,800 first hits per phase and the smaller ones 714–786 each. Thus the
absence of visible overlap is not simply because the whole bodies are
hidden.

Prototype priority is to try cutting the larger shell for both cavities
together. The volume percentages do not establish wall thickness or
strength. The audit does not assign RGB to Boolean-cut faces or verify UV
transfer, assembly paths, clearance, or printing. Owners at tied
projections are a diagnostic, not material provenance. Run with
`--secondary-cut --overlap-graph --fuse-uniform --residual-audit`.
[Numeric report](robot_residual_results.json).
