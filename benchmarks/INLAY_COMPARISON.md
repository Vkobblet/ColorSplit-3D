# Inlay selection: independent digital evidence

The diagnostic CLI does not create a print-ready bundle. These runs verified a
candidate pair digitally or recorded why the diagnostic failed. They do not
establish sliceability, dry fit, or physical print success.

## Seven-input comparison

Pinned source commit: `e6f56c76a8fe4fa6f708c458dd3797c5b9a0072d`.
Linux, Python 3.12.16; manifest-verified CC0 inputs; target 65 mm; projection
grid 0.5 mm; five labels; nozzle 0.4 mm; UV source color sampling; nonconvex
inlay verification. Body pitch 0.65 mm except male-f (0.45 mm).
The cap was 100 s except cat (150 s) and potion (120 s). Result counts mean
projected source samples that matched **both** color label and depth tolerance,
out of all visible source samples from the six views. Views are not deduplicated.

| Model | Samples | Area matches | Coverage matches | Area s | Coverage s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Kenney cat | 51,459 | 9,111 | 9,428 | 19.74 | 79.14 |
| Kenney fox | 36,780 | refused | refused | 4.60 | 4.08 |
| Kenney potion | 55,574 | refused | refused | 4.62 | 4.24 |
| Kenney female-d | 40,524 | 8,077 | 8,077 | 19.68 | 62.52 |
| Kenney male-f | 36,487 | 11,566 | 11,566 | 32.89 | 79.70 |
| Kenney chest | 86,748 | 17,436 | timeout | 41.06 | >100 |
| Kenney orc | 35,175 | 6,143 | 6,723 | 16.23 | 51.84 |

Standard area: 5/7 digitally verified pairs; coverage: 4/7. Comparison inputs
were deliberately selected for debugging, not an unbiased sample of all
models. A timeout is not a geometric refusal. The differences versus the
area mode are different from gains versus the best screened *single* insert.

## Raster optimization follow-up

Pinned source commit: `a3b73661a6ec5f64a63e762de0e8fd55a4c787b7`.
Same settings and Orc matches and selected patches as above. Three trials
per mode gave 12.64–14.66 s (area) and 38.14–39.68 s (coverage). The last two
pairs switched execution order. On the chest the standard mode still found
17,436/86,748 matches and coverage still timed out at the 100 s cap.
Keep coverage opt-in; do not lower geometric acceptance checks to gain speed.

For example, use the same clean checkout twice to compare the two modes
on one commit. Put the asset under its manifest filename before running:

```sh
python benchmarks/inlay_pair_compare.py \
  --before /path/to/clean-checkout --after /path/to/clean-checkout \
  --before-selection area --after-selection coverage \
  --models /path/to/corpus --model mini-dungeon__character-orc.glb .65 \
  --timeout 100 --repeats 2 > paired.jsonl
```

See the manifest in [inputs.csv](inputs.csv) for SHA-256, license and credit.

## Stage timing on the chest

A separately instrumented run on the same optimization commit and input
completed near the cap: about 99 s after entry, with 17,880/86,748 matches.
Treat this as a borderline completion, not a replacement for the recorded
timeout. Timing calls around the stage functions measured 63.89 s in trial
color scoring (11 calls), 15.64 s in single and joint geometry (14 + 3 calls),
9.16 s preparing the solid, and 9.88 s producing the final report. Trial and
final scoring include rasterization: 78 raster calls totaled 72.92 s, so do not
add this total to the stage totals. Instrumentation tested the public
diagnostic command and did not modify the selector or its checks.

The performance target is projection work on candidate meshes, not an
argument for reducing clearance, floor thickness, or assembly checks.

## Axial seam control with a flat ledge

Generate a closed two-material stepped fixture with
`python benchmarks/two_tone_ledge.py /tmp/tutorial-robot.glb` and run
`python -m colorsplit split /tmp/tutorial-robot.glb --size 48 --output /tmp/robot.zip`.
It is original synthetic geometry, 48 mm high, with a 32 × 22 mm body and
24 × 18 mm upper section meeting at 30 mm.

On `cd117670dd39b44db955ec6a3b890e9e7801d256` the default solver chooses a
30.7 mm grid cut (3,962/4,000 color samples). The nominal color plane is found;
its initial score is 3,810/4,000 because the upward ledge's 190 coplanar
samples are classified as upper by the comparison `>=`. In a bench-only
test forcing only that candidate, the upper part retained the body's 32 × 22
mm bounds, indicating a numerical sliver near the ledge. Forcing a plane
0.00001–0.025 mm just above the detected seam retained the intended 24 × 18 mm
upper bounds and matched all 4,000 sampled colors; the normal joint and
insertion gate was left on. This is diagnostic evidence for a targeted fix,
not a changed production default. Test the inverted ledge and avoid
blind one-sided nudging when implementing candidate generation.

Both default-output STLs reopened as single solids. Each sliced on Bambu
Studio 02.09.02.65 with the A1 single-spool Generic PLA profile at both 0.4 mm
and 0.2 mm, no reported plate warnings or filament changes. No physical
print or fit was attempted. The two nozzle sizes refer to digital slice
profiles, not a physical test of the adjusted seam.

### Reflected ledge negative control

Generate the same shape flipped vertically (colors remain attached to their
original faces):

```sh
python benchmarks/two_tone_ledge.py /tmp/inverted.glb --inverted
python -m colorsplit split /tmp/inverted.glb --size 48 --output /tmp/inverted.zip
```

On the same revision, the inverted default lands at 17.95 mm rather than
18 mm (3,998/4,000 nearest-solid color matches). The isolated exact
boundary was refused despite a perfect initial plane score. Testing the
isolated ±0.001 mm candidates reveals why a fixed positive offset is unsafe:

| Fixture | Offset from detected seam | Nearest-solid matches | Bounds of narrow piece (XY, mm) |
| --- | ---: | ---: | ---: |
| Upright | −0.001 mm | 3,810/4,000 | 32 × 22 (strip on upper piece) |
| Upright | +0.001 mm | 4,000/4,000 | 24 × 18 |
| Inverted | −0.001 mm | 4,000/4,000 | 24 × 18 |
| Inverted | +0.001 mm | 3,840/4,000 | 32 × 22 (strip on lower piece) |

The fixture and exact CLI command above reproduce the default; the isolated
offset runs used the same joint verification, with candidate search limited
to the tested boundary neighborhood. The offsets are relative to the
weighted plane detected from source edges, before report rounding.

Agreement uses the nearest finished solid at each of the deterministic
4,000 source surface samples, not the pre-Boolean cut score. All four
offset runs passed the current joint gate and 26 sampled insertion poses.
That gate did not catch the unwanted color strip. These offsets are a
diagnostic fixture result, not a production change or a recommendation
about printer tolerances. No new slicer or physical test was done.

### Narrow two-color collar

Add a short band of the wide section's color above the step. The band and
the true color boundary now differ from the geometric ledge:

```sh
python benchmarks/two_tone_ledge.py /tmp/collar.glb --collar-mm 0.2
python -m colorsplit split /tmp/collar.glb --size 48 --output /tmp/collar.zip
python benchmarks/measure_ledge_collar.py /tmp/collar.zip --collar-mm 0.2
```

Use `--inverted` on both fixture generation and measurement for the inverted
case. The measurement reads the exported assembly 3MF and checks 12 points
in the collar and 12 just beyond the intended boundary. A distance tie is
reported separately, not counted as a color match. This targets a region
that can be missed by model-wide sampling.

| Collar height | Upright grid-only (collar / adjacent) | Inverted grid-only (collar / adjacent) | Boundary-aware, both orientations |
| --- | ---: | ---: | ---: |
| 0.05 mm | 12 / 0 | 12 / 12 | 12 / 12 |
| 0.20 mm | 12 / 0 | 0 / 12 | 12 / 12 |
| 0.40 mm | 12 / 0 | 0 / 12 | 12 / 12 |
| 0.80 mm | 12 / 12 | 12 / 12 | 12 / 12 |

Grid-only was `a3b7366`; boundary-aware was `cd11767`. Four points tied at
the seam for upright 0.40 mm (adjacent) and inverted 0.20 mm (collar) in the
grid-only run. The latter still scored 99.85% across the model while none of
the 12 targeted collar points were confirmed correct. The boundary-aware
revision passed all 192 targeted points (8 fixtures × 24); each run had 26
sampled insertion poses and zero reported overlap. This measures a digital
boundary aligned to source edges, not a feature printable at 0.05 mm.
No slicer, printer or physical fit was tested for these variants.

### Sloped paint line on a box

This independent scope check holds the shape fixed (24 × 18 × 48 mm) and
tilts only the straight two-color paint boundary. Generate it, run the
unmodified CLI, then check 32 targeted points in the exported 3MF:

```sh
python benchmarks/oblique_color_seam.py /tmp/slope.glb --angle 15
python -m colorsplit split /tmp/slope.glb --size 48 --output /tmp/slope.zip
python benchmarks/oblique_color_seam.py /tmp/slope.zip --angle 15 --measure
```

Points are 0.5 mm above or below the source boundary on each of the four
sides. Labels refer to the colors anchored on the top and bottom of the
box. The metric describes the seam neighborhood, not overall color
fidelity. On `cd11767`, the level line matched 32/32 and 4,000/4,000 global
samples. At 5°, 10° and 15°, the default accepted with 98.80%, 97.55%, and
96.65% global scores, but only 22/32, 18/32 and 18/32 near the edge. All
three used the same grid cuts and scores as `a3b7366`. At 25° and 45°, both
revisions refused under the 95% model-wide threshold. This is a known
limit of axial cuts, not an angle threshold that applies to other shapes.
No physical printing or slicing of these variants was attempted.

### Automatic material-edge sampling (research only)

The two-color edge benchmark also works without hardcoded fixture points:

```sh
python benchmarks/measure_material_edges.py /tmp/slope.glb /tmp/slope.zip --size 48
```

It welds exact duplicate vertex positions, selects shared triangle edges
with different face colors, and samples 128 positions by eligible edge
length. On each side it probes 0.5 mm into the incident triangle, or
20% of the triangle altitude if that is smaller. It reopens the assembly
3MF and reports RGB distance matches (≤24), ambiguous nearest-part ties,
and probes farther than 0.05 mm from either part separately.

At ±15° both revisions matched 140/256 near-edge probes (54.7%), with no
ties or off-surface probes. At 0° both matched 256/256 near the edge; the
0.1 mm grid error in the original revision was smaller than the selected
probe band's distance. This is a fixed-width warning signal, not a way to
prove perfect alignment. Imported colors are per-face values, not an
audit of texture interiors. Exact matching may miss split edges with
different vertex coordinates. A source without eligible edges is
unmeasured, not perfect; three or more source colors are not scored by
this prototype. Long edges get more probes, so this aggregate is not a
guarantee that very short seams are inspected.

The benchmark-only advisory `check_seam` triggers when **either** source
color falls below 90% of its probes (`--warn-below` changes the advisory
threshold, not split acceptance). Report counts distinguish a wrong color
from an ambiguous tie or a missing exterior surface. All three are
non-matches; a probe tied off the surface is counted only as missing. Pass the original source and its
matching export at the same target size; this benchmark does not identify
arbitrary unrelated bundles. Recognized UV-textured sources are labeled
`unmeasured`, even when sampling one point per triangle produced only two
RGB values.

| Paint-line tilt | Color A matches | Color B matches | Advisory |
| ---: | ---: | ---: | --- |
| 0° | 128/128 | 128/128 | no warning |
| +5° | 86/128 | 79/128 | check seam |
| +10° | 60/128 | 87/128 | check seam |
| +15° | 61/128 | 79/128 | check seam |
| −15° | 71/128 | 69/128 | check seam |

Values above are from the existing `cd11767` exported controls, with
source colors #68A2F6 and #F67789. The advisory detects a local discrepancy
without changing the solver, bundle, UI, or print acceptance.


### Held-out wavy seam on the released beta

The generated 48 mm cylinder keeps its outer geometry fixed while the
two-color boundary varies as `z = 24 mm + amplitude * cos(3θ)`. This tests
a nonplanar paint seam instead of a slanted plane on four flat sides.
The five source meshes are generated by `wavy_color_seam.py`; a test
re-imports three of them and checks the volume, extents and actual shared edges.

From the benchmark checkout with both checkouts available:

```sh
python benchmarks/wavy_color_seam.py /tmp/wavy.glb --amplitude 0.3
PYTHONPATH=/path/to/beta-checkout/src python -m colorsplit split \
  /tmp/wavy.glb --size 48 --nozzle 0.2 --output /tmp/wavy.zip
python benchmarks/measure_material_edges.py /tmp/wavy.glb /tmp/wavy.zip --band 0.1
```

Source revision for the split: released `7f5e0d3c3dcfc8162bcc8700baa0dea28499110f`.
All five amplitudes were run with the strict default and both nozzle
settings (ten runs). Within each amplitude both settings gave the same
classification, global score, and 0.5 mm probe results.

| Amplitude | Beta result | Global score | Near seam, 0.5 mm |
| ---: | --- | ---: | ---: |
| 0 mm | accepted | 100% | 256/256 |
| 0.3 mm | accepted | 99.725% | 256/256 |
| 1 mm | accepted | 98.925% | 174/256 |
| 3 mm | accepted | 96.925% | 146/256 |
| 6 mm | refused: color threshold | best candidate 94.325% | not exported |

In the eight successful bundles the independent STL/3MF round-trip
reported two positive single-shell print STLs and zero 3MF overlap
(Manifold). The source split also reported 26 sampled insertion poses.
Both nozzle values are solver settings; **these runs did not use a
slicer or a printer**.

A repeat of measurement alone on the **same 0.2 mm nozzle bundles**
illustrates why no-warning at one distance cannot clear the seam:

| Amplitude | 0.1 mm band | 0.25 mm band | 0.5 mm band | 1 mm band |
| ---: | ---: | ---: | ---: | ---: |
| 0 mm | 256/256 | 256/256 | 256/256 | 256/256 |
| 0.3 mm | 158/256 | 214/256 | 256/256 | 256/256 |
| 1 mm | 136/256 | 150/256 | 174/256 | 240/256 |

There were no ties or off-surface probes in this sweep. `--band` is the
maximum requested inward distance, capped per triangle by the sampler.
Report that distance and inspect at more than one scale rather than
treating a clean wide band as proof of accurate color placement.
The same measurement can now be run in one command:

```sh
python benchmarks/measure_material_edges.py /tmp/wavy.glb /tmp/wavy.zip \
  --band 0.1 --band 0.25 --band 0.5 --band 1.0
```

This reuses the same source-edge positions across distances, without
pooling the scores. The joint advisory is `check_seam` if any requested
band warns, and `warning_bands_mm` identifies those distances. Values
are sorted and limited to eight distinct bands. Each band records its
effective minimum and maximum after the triangle-altitude cap.
A missing or unsupported measurement still reports `unmeasured`.
Omitting `--band` retains the historical single 0.5 mm measurement.
For the 0.3 mm wave, the above command warns at 0.1 and 0.25 mm only.

These are original calibration meshes, not a population-wide acceptance
sample, and the measurements do not modify the beta or its solver.

### A1 slicer results on the same flat and wavy exports

Tested the two exact print STLs per export at 0 and 3 mm amplitude,
with each nozzle configuration in both Bambu Studio 02.09.02.65
and OrcaSlicer 2.5.3 (Linux CLI). Each input was a single part on
its own plate, using A1 / Generic PLA presets, 0.1 and 0.2 mm layer
heights for the respective nozzles, auto-arrange, and supports off.
No transformed replacement mesh, rescaling, or assembly project was
used. [Per-part results and SHA-256](wavy_a1_slicer_results.csv).

All 16 plates sliced without reported warnings. Both verifiers
independently checked that the packed and standalone G-code matched and
that the jobs used one filament without a filament change; Orca also
passed strict mode with actual single-filament layer toolpaths. Bambu
was checked using `colorsplit.a1_evidence.inspect_slice` and Orca using
`benchmarks/orca_slice_evidence.py`. Packed G-code may vary across runs
because metadata can include the run date; the input hashes identify the
exact exported STL data.

| Slicer / nozzle | Flat control (sum of 2 jobs) | 3 mm wave (sum of 2 jobs) |
| --- | ---: | ---: |
| Bambu 0.2 mm | 1h 58m 02s / 8.45 g | 1h 58m 05s / 8.45 g |
| Bambu 0.4 mm | 51m 46s / 8.48 g | 51m 53s / 8.51 g |
| Orca 0.2 mm | 1h 56m 23s / 8.41 g | 1h 56m 15s / 8.41 g |
| Orca 0.4 mm | 52m 20s / 8.50 g | 52m 21s / 8.52 g |

These are slicer estimates, not actual print measurements; they do not
include operator time between spool changes. The wave's color matched
only 146/256 points near the seam even though the same geometry passed
all eight slicer jobs. A clean toolpath does not validate the paint
boundary, bridge quality, or physical fit.

### Cross-slicer check: Creality SPARKX i7

The same two exported STL files used for the A1 control were sliced in
Creality Print 7.3.3.6465 (official Linux AppImage) with the bundled
SPARKX i7 / Generic PLA presets. Each plate contained a single part and
one filament. A 20 mm cube ran first with each nozzle as a profile
control. All six plates produced G-code; no plate warning was reported.
A direct CLI invocation used `--cli --load-settings "machine.json;process.json"
--load-filaments filament.json --slice 0 --need-gcode-file --outputdir out`,
where each JSON resolves the corresponding bundled preset's inheritance.

| STL | Nozzle | Preset layer | Creality estimate | Filament |
| --- | ---: | ---: | ---: | ---: |
| 01-base | 0.4 mm | 0.20 mm | 38m 51s | 7.84 g |
| 02-upper | 0.4 mm | 0.20 mm | 21m 29s | 3.19 g |
| 01-base | 0.2 mm | 0.10 mm | 1h 05m 38s | 7.71 g |
| 02-upper | 0.2 mm | 0.10 mm | 32m 31s | 3.19 g |

The G-code names the intended printer and nozzle. Bounds in XY match
32 × 22 mm and 24 × 18 mm. Each plate has only one initial T0 command,
no later tool selection, and no M600. The standard profiles used no
supports; this does not prove that support-free physical printing succeeds.
Times refer to the current slicer profiles, not a measured printer-speed
comparison. No printer connection, physical fit, or print was attempted.

Input STL SHA-256:
- `01-base.stl`: `e4590f0cbd018dd8550613a61e408b9977b9afa0fe12cfd66f9bfd1311befc7a`
- `02-upper.stl`: `f871647abeb2b19178a309c2b72e93dba82bf48556a498dc5d7e6fc8d7f9ba46`

### SPARKX i7: two previously prepared CC0 characters

The same Creality profiles also sliced the two-piece research outputs
derived from Kenney Cube Pets Cat and Mini Dungeon Orc (source credits:
[inputs.csv](inputs.csv)). These STL inputs were prepared separately from
the current axial engine, with deliberately simplified two-color
palettes. This tests downstream slicing only, not current import,
faithful color separation, or print quality.

In 16 controlled runs (4 pieces × 2 nozzles × supports off/on), all
generated G-code. However, **both upper parts produced a floating-region
warning at both nozzles with supports off**. Standard supports
(`enable_support=1`, otherwise same preset) produced support paths
and removed those warnings. No T-slot transition or M600 was detected.
The totals below sum the two separate plates with supports enabled:

| Character | 0.4 mm nozzle | 0.2 mm nozzle |
| --- | ---: | ---: |
| Cat | 1h 59m 11s / 39.42 g | 6h 51m 30s / 36.87 g |
| Orc | 1h 38m 24s / 20.14 g | 4h 17m 40s / 18.81 g |

`benchmarks/creality_slice_evidence.py <output-dir> --nozzle 0.4`
checks the actual G-code and preserves plate warnings even for exit zero.
No printer connection or physical fit was tested. Orient the part and
inspect the support near the mating surfaces rather than assuming
every ZIP that slices is ready to print.

Test STL SHA-256:
- Cat base: `e4aa38c6f881c5e094e3e6875d6d7568e4927ac3c5e5c3387bbf5f225c9928b3`
- Cat upper: `73295f923f94878a72c99bf7ee9b0edcbce45d1d6d51ed8822c11649b4a72dce`
- Orc base: `3f2e543b08cc147a81d9451b9824e531c24e7904d6ace46c0dbf67c06d0ad7a5`
- Orc upper: `3bff2957a8a1fbf93cafcd55508cb761c45c300ab86a943abbddacf053637064`

### SPARKX i7: orientation sweep on the Cat upper piece

Keep the STL and filament fixed and use
`python benchmarks/orient_print_control.py cat-upper.stl /tmp/poses`.
Six rigid poses reopened as positive volumes with no measurable volume
change at a 1e-6 relative tolerance. All 24 single-part Creality Print
runs (6 poses × 2 nozzles × support off/on) generated G-code. All 12
support-off runs warned of floating regions; the 12 support-on runs had
no reported warning. No tool transition or M600 was detected.

| Pose | 0.4 mm, supports on | 0.2 mm, supports on |
| --- | ---: | ---: |
| Original STL pose | 47m 51s / 14.85 g | 2h 51m 58s / 15.21 g |
| 180° around X | 1h 01m 49s / 21.05 g | 3h 17m 39s / 17.59 g |
| +90° around X | 1h 26m 54s / 18.06 g | 3h 18m 46s / 16.72 g |
| −90° around X | 1h 36m 14s / 22.33 g | 3h 31m 54s / 18.26 g |
| +90° around Y | 1h 17m 18s / 19.12 g | 3h 20m 48s / 16.97 g |
| −90° around Y | 1h 14m 04s / 18.30 g | 3h 14m 34s / 16.65 g |

The original pose used the least material and time on both profiles
among those tried. The generator reports the area of triangles fully
inside a 0.05 mm band above the bed, _not_ contact adhesion or a
complete printable footprint. It does not choose a pose, modify the
assembly, or establish that a mating surface remains clean after
support removal. No printer connection or physical fit was attempted.

### Support paths inside a mating socket

Inspected the upper part of the 48 mm robot and the earlier two-color Cat
upper part, each with automatic supports enabled in Creality Print
7.3.3.6465 (SPARKX i7 Generic PLA) and Bambu Studio 02.09.02.65 (A1
Generic PLA), at both nozzle sizes. The socket cylinder was measured at
the actual arranged XY coordinates, radius 1.60 mm and Z 0–3.35 mm.
Creality registration used the G-code object's polygon matched to the STL
convex footprint including yaw; Bambu used the packed 3MF build and
component transforms plus the STL bounds. For example, on the Creality
Cat plate the footprint matches +90° yaw, putting the socket at
(137.45, 130.175) rather than plate center.

| Upper part / slicer | 0.4 mm support centerlines entering socket | 0.2 mm |
| --- | ---: | ---: |
| Robot / Creality Print | 166 | 404 |
| Cat / Creality Print | 165 | 410 |
| Robot / Bambu Studio | 0 (no support moves) | 0 (no support moves) |
| Cat / Bambu Studio | 0 (506 linear moves, 872 arcs inspected) | 0 (1541 linear moves, 2751 arcs inspected) |

`benchmarks/support_socket_probe.py` checks positively extruding linear
support moves and XY relative-I/J centerline arcs. It marks unsupported
arc forms and coordinate conventions incomplete. A zero count is not
a clearance guarantee: extrusion width, removal and fit are not measured. A slicer reporting no plate warning does not mean there is no
support in the socket. Inspect and clear the pocket before trying to
assemble; do not globally turn supports off on the Cat (its upper part
warns about floating regions). No physical work was attempted.


With Creality's bridge-support exclusion (`bridge_no_support=1`) and
general supports still enabled, all four repeat plates kept the same
placement and had zero measured support centerline hits inside the
sockets. The Cat still generated 3,003 and 5,284 support moves elsewhere
(0.4 and 0.2 mm respectively), and neither repeat warned of floating
regions. The Robot repeats no longer generated supports. This setting
fixes the measured toolpath in these fixtures only; it has not been
verified to bridge cleanly, protect precise dimensions, or preserve
physical fit on either printer.

#### Checking the space around the toolpath

A support centerline can miss the socket while its nominal extrusion
reaches it. Add a conservative horizontal margin in millimeters, for
example half the largest nominal bead width you want to account for:

```sh
python benchmarks/support_socket_probe.py plate_1.gcode \
  --x 137.45 --y 130.175 --radius 1.6 --low 0 --high 3.35 --xy-margin 0.25
```

The `socket_margin_only_*` counts are additional hits, not duplicates
of the centerline hits. G-code without recognized feature annotations
now reports `incomplete` instead of implying a support-free socket.

Rechecked all 12 saved G-codes above (including the four bridge-exclusion
repeats) at a deliberately wider **0.50 mm radial margin**. No additional
tagged support moves entered the expanded horizontal cylinder. In these
profiles the support width was 0.22/0.42 mm and the first-layer width
0.25/0.50 mm (0.2/0.4 mm nozzle respectively). The original four generic
Creality counts remain nonzero. The eight other checks remain zero
inside both cylinders. This is a fixed XY envelope at the commanded
toolpath height, not a reconstruction of bead height, sag, scarring,
or real pin fit.

### OrcaSlicer 2.5.3: separate A1 plates

This comparison used the [official Linux AppImage](https://github.com/OrcaSlicer/OrcaSlicer/releases/tag/v2.5.3)
(SHA-256 `9f267beb0d6264d0326c888616d2a5a81461acb847de1c44a5a3178b3049b89a`)
and the tagged Orca Bambu Lab A1 / Generic PLA presets with inheritance
and templates resolved. The 0.4 mm nozzle used 0.20 mm Standard layers;
0.2 mm nozzle used 0.10 mm Standard layers. For each original Cat and
Robot piece and a cube control, two isolated runs differed only by
`enable_support` (normal auto support, otherwise unchanged):

```sh
AppRun --load-settings "machine.json;process.json" --load-filaments filament.json \
  --orient 0 --arrange 1 --slice 0 --export-statistics --outputdir "$out" \
  --export-3mf "a1.gcode.3mf" part.stl
python benchmarks/orca_slice_evidence.py "$out" --nozzle 0.4 --supports on --input-stl part.stl
```

All 20 normal-mode plates generated G-code. Eighteen reported no
warning; the Cat upper warned about floating regions with supports off
at **both** nozzles, despite exit zero. The same two cases rerun with
`--strict` returned nonzero with the floating warning. The verifier
checks the loose G-code and Orca statistics against their archived
copies, printer, nozzle, support setting and layer count. All 20
normal plates had one filament in Orca statistics and zero detected
in-layer tool changes or M600 commands. Profile macro tokens
(e.g. startup T1000 and end T255) are reported separately; the printer
did not execute them. Per-plate rows, including four extra tests below,
are in [orca_a1_253_results.csv](orca_a1_253_results.csv).

| Both pieces, normal supports | 0.4 mm nozzle | 0.2 mm nozzle |
| --- | ---: | ---: |
| Robot | 54m21s / 11.28 g | 2h19m38s / 10.77 g |
| Cat | 2h03m03s / 40.47 g | 7h26m32s / 36.08 g |

These sums are the slicer's estimates, not measured hardware timings.
The profiles are not identical between Orca, Bambu Studio and Creality
Print, so the results compare tested workflows, not isolated slicer
algorithm speed.

#### Orca: supports inside the sockets

With normal automatic supports, support paths entered both upper
sockets at both nozzle sizes, even though no plate warning was raised.
The packed model's component and instance transforms placed the Cat
socket near (128.15555, 120.65101); this is not the Bambu or Creality
coordinate. Registration was verified against the source vertices
(maximum distance 0.000004 mm). The test radius was 1.60 mm, height
0–3.35 mm; adding a 0.50 mm horizontal margin did not add hits.

| Upper piece | 0.4 mm nozzle, centerline hits | 0.2 mm nozzle, centerline hits |
| --- | ---: | ---: |
| Robot | 44 | 96 |
| Cat | 26 | 127 |

Changing only `bridge_no_support=1` (general supports still on) gave
zero hits in all four slices with the same registration and no warnings.
The Cat still had 0.8634 g / 0.4095 g of estimated support (0.4 / 0.2 mm);
the Robot did not need any support in these runs. This is a useful
candidate setting, not a recommendation to disable supports globally
or proof of real bridging, surface quality or pin fit.

#### Import and assembly distinction

Orca opened the original ColorSplit assembly 3MF and read both named
meshes with the expected dimensions. In the inspected print layout it
placed them separately at Z=0 (the source upper piece starts at
Z=30.70 mm in assembly coordinates). Neither preservation of the
assembly pose nor filament assignments should be inferred from this
import; use separate STL plates for monochrome jobs. A distinct test
re-opening a **Bambu Studio 02.09.02.65 sliced project** in Orca rejected
that version by default; `--allow-newer-file` then hit incompatible
profile fields. That is not a failure of the ColorSplit STL outputs.

### Assembly colors and slicer filament assignments are different

The two-part robot's ColorSplit 3MF includes standard object-level
`basematerials` (pink `#F67789`, blue `#68A2F6`). The
[3MF Core specification](https://3mf.io/wp-content/uploads/sites/55/2025/02/3MF_Core_Specification_v1.3.0.pdf#page=26)
defines the display color; it does not prescribe a physical spool
or a slicer's filament mapping. To test the actual CLI import, opened
and re-exported the 3MF as a native project in each slicer with the
A1 machine/process profile. Compared each named object's effective
`extruder` to the project's `filament_colour`, not the original
source XML alone or the triangle-paint inspector.

| Input control | OrcaSlicer 2.5.3 (base / upper slots) | Bambu Studio 02.09.02.65 |
| --- | --- | --- |
| Original two-color assembly | 1 / 1, 0 of 2 RGB matches | 1 / 2, 0 of 2 RGB matches |
| Source indices swapped; unchanged geometry | 1 / 1, 0 of 2 | 2 / 1, 0 of 2 |
| Both objects use base material index 0 | 1 / 1, 0 of 2 | 1 / 1, 0 of 2 |
| Separate STL inputs; explicit filament IDs 1,2 | 1 / 2, 0 of 2 | 1 / 2, 0 of 2 |
| Separate STL inputs; explicit filament IDs 1,1 | 1 / 1, 0 of 2 | 1 / 1, 0 of 2 |
| Native project, explicit IDs and palette | 1 / 2, 2 of 2 | 1 / 2, 2 of 2 |

Loading two copies of the Generic PLA preset on the unmodified assembly
did not change the default results. Bambu's automatic split into slots
followed the material index, but its saved palette contained only its
default green in slot 1 and no explicit RGB for slot 2. Orca used one
default-colored slot for both. In the native-project positive control,
the printer/process came from the respective slicer and the explicit
`filament_colour` palette was filled on a local copy. Both applications
reopened their own project with both correct RGB values. Bambu CLI also
reopened this *one* explicit Orca project with both values. Orca's
default CLI rejected the reverse exchange due to the newer project
version. These are configuration round trips, not general vendor
compatibility or hardware print tests.

Tested Creality Print 7.3.3.6465 separately: its SPARKX i7 CLI sliced
the two STLs together with one assigned slot. The generic assembly 3MF
instead returned "Filament nozzle mapping is incomplete" for the tested
CLI invocation. This neither tests all Creality GUI import workflows
nor invalidates the previously checked separate STL slicing.

Run the comparison on the original ColorSplit assembly and a
slicer-exported project with:

```sh
python benchmarks/audit_slicer_palette.py assembly.3mf project.3mf
```

The check is deliberately scoped to single-color named parts and reports
unknown or missing colors separately. The source assembly SHA-256 was
`02c10115f6a5cde9b3d52bb85216d16928a2b97dda0bf215e5cf4daaccdd2c45`.
Keep the generic assembly as the color/pose reference. For printing
without AMS/CFS, use the separate parts and choose the matching physical
spool per plate; importing a colorful assembly is not enough.

## First-print fit coupon: measurement and slicing

Use the two files inside `fit-coupon/` before spending material on the full
model. `01.stl` is the peg and `02.stl` is the socket. Print on separate
plates with the intended nozzle, filament and material profile; remove any
obstructions. Put the 9 mm square mating faces together with the pin above
its opening. Do not force the parts together. A loose or tight coupon is
a reason to adjust and retest, not proof that the full model will fit.

```sh
PYTHONPATH=/path/to/beta-checkout/src python -m colorsplit split flat.glb \
  --size 48 --nozzle 0.4 --gap 0.2 --output /tmp/fit.zip
python benchmarks/fit_coupon_audit.py /tmp/fit.zip
```

With the original flat 48 mm cylinder and exact released beta source
`7f5e0d3c3dcfc8162bcc8700baa0dea28499110f`, the audit reopened the coupon
STLs from eight bundles (four requested clearances × two nozzles). Both
STLs in each bundle were bed-aligned positive single solids. Across
three sections 0.25, 1.5 and 2.75 mm into the joint, the 2.7 mm peg's
circumscribed diameters and the corresponding socket diameters matched
the report. The 48-sided bore's face-to-face radial clearance measured
about 0.2% smaller than the vertex-to-vertex radial clearance, as
expected from the polygon. An axial ray measured pocket depth; it is
not the same measurement as bore diameter. The regression test also
catches a coupon from the wrong nominal gap.

| Specified gap per side | Pocket diameter | Pocket depth | Measured axial gap |
| ---: | ---: | ---: | ---: |
| 0.10 mm | 2.90 mm | 3.20 mm | 0.10 mm |
| 0.20 mm | 3.10 mm | 3.30 mm | 0.20 mm |
| 0.30 mm | 3.30 mm | 3.40 mm | 0.30 mm |
| 0.40 mm | 3.50 mm | 3.50 mm | 0.40 mm |

OrcaSlicer 2.5.3 (Linux CLI), A1 / Generic PLA, supports off, strict
mode: all sixteen single-part jobs passed without a warning. A pair
estimated **19m 21s–19m 24s and 0.66 g** at 0.4 mm, versus
**28m 34s–28m 35s and 0.61–0.62 g** at 0.2 mm. These are sums
of separate jobs, including start/end overhead but excluding operator
time. Packed and loose G-code and statistics were byte-matched, with
no in-layer filament change. A clean slice does not show whether the
pocket roof will sag, the first layer will close the opening, or the
printed parts will seat. No printer or physical tolerance was tested.

## Equivalent geometry across input formats

A generated 48 mm tapered octagonal solid (48 faces, 19,152 mm³) has red
below a flat boundary and blue above it. The generator provides equivalent
inputs as GLB and glTF (meters/Y-up, with local glTF buffers), OBJ+MTL
(diffuse materials), OBJ+MTL+PNG (one constant sample color per face),
PLY (face RGB), and core 3MF (per-triangle base materials). Plain STL is
the geometry-only negative control. Input assets are generated on demand.

```sh
python benchmarks/format_parity_control.py /tmp/format-parity
cd /tmp/format-parity
for model in same.glb same.gltf same.obj texture.obj same.ply same.3mf; do
  PYTHONPATH=/path/to/beta-checkout/src python -m colorsplit split "$model" --size 48 -o "$model.zip"
done
PYTHONPATH=/path/to/beta-checkout/src python -m colorsplit split plain.stl --size 48 -o plain.stl.zip
# The final command should exit 2 with no_source_colors and leave no ZIP.
```

The released beta `7f5e0d3c3dcfc8162bcc8700baa0dea28499110f` read the
same two RGB labels on the same 24 faces each. All six color encodings
were accepted, cut at Z=24 mm, and matched 4,000/4,000 sampled colors.
All twelve print STLs reopened as positive single solids and reimported
assembly pairs had zero overlap by Manifold. Sampled model-wide shape
P95 was 0.0000 mm at the report precision. Those four checks say
different things; none measures fit on a physical printer.

The GLB/glTF print STLs match each other byte-for-byte, and the two OBJ
variants, PLY and 3MF output match each other byte-for-byte. The two
groups are not byte-identical across the glTF coordinate encoding.
The current QA branch uses an earlier engine and reports 99.75% at
Z=23.9 mm on this fixture, consistently across formats; its regression
compares encodings on the **same revision** rather than pinning another
revision's exact cut.

This is one generated geometry, not six independent models. It does
not validate general image-texture precision, vendor-painted 3MFs,
other PLY dialects, slicer compatibility or physical printing.

## Interior texture detail lost before the split score

The same tapered solid now carries a blue stripe around its **lower**
side panels, centered at Z=12 mm. The upper half remains blue. The
eight lower side panels each have only two triangles, whose centroids
have Z=8 and Z=16 mm. The 1–6 mm stripe lies between those samples in
all cases; it does not change the mesh. The GLB and diffuse OBJ use
the same generated nearest-texel artwork with UV coordinates that vary
inside each triangle. This is not the previous face-constant texture
test, where a single sample was sufficient.

```sh
python benchmarks/subtriangle_texture_control.py /tmp/subtriangle --width 6
PYTHONPATH=/path/to/beta-checkout/src python -m colorsplit split /tmp/subtriangle/same.glb \
  --size 48 -o /tmp/subtriangle/out.zip
python benchmarks/subtriangle_texture_control.py /tmp/subtriangle --width 6 \
  --measure /tmp/subtriangle/out.zip
```

All ten strict runs on released beta source
`7f5e0d3c3dcfc8162bcc8700baa0dea28499110f` (five widths × GLB/OBJ)
exported at Z=24 mm with 100% in the solver's sampled color score.
Independent probes re-opened each assembly 3MF and checked 96 different
heights on each of the eight lower side panels. Both formats returned
the same measurements, with zero equidistant points.

| Source stripe width | Main split score | Lower panel matches | Blue stripe matches |
| ---: | ---: | ---: | ---: |
| 0 mm (control) | 100% | 768/768 | not applicable |
| 1 mm | 100% | 736/768 | 0/32 |
| 2 mm | 100% | 704/768 | 0/64 |
| 4 mm | 100% | 640/768 | 0/128 |
| 6 mm | 100% | 576/768 | 0/192 |

The panel denominator excludes the ends and the upper half, so 576/768
is **not** a whole-model reproduction rate. This failure occurs before
geometry optimization: the default import's centroid labels do not
include that blue region. A separate GLB diagnostic using per-hit UV
data sees blue on all 16 lower-side triangles at barycentric positions
at Z=12 mm even though their centroid labels are all red. This does
not make the current exported stripe printable. Report the scope of
the existing score and distinguish broad centroid agreement from
verified within-triangle color fidelity. No physical print or slicer
was used in this experiment.

### UV audit without using a fixture's stripe location

```sh
python benchmarks/audit_uv_surface.py /tmp/subtriangle/same.glb \
  /tmp/subtriangle/out.zip --samples 4096 --size 48 --surface-mm 0.05
```

This independent post-export tool draws a repeatable area-weighted
sample of the source surface, keeps the subset with supported imported
UV maps, and compares each interpolated UV color to the nearest
part of the re-opened assembly. A distance beyond 0.05 mm or an
ambiguous tie does not count as a color match. The same source points
also receive a separate match count using their triangle's centroid
RGB, so the two totals have the same denominator. Nearest/repeat UV
sampling is a diagnostic approximation, not the original GPU shader;
untextured faces and unsupported mappings are not declared accurate.
Use the matching source and export with the same target size.

| Blue stripe width | Centroid matches | Within-triangle UV matches | False centroid matches |
| ---: | ---: | ---: | ---: |
| 0 mm | 4,096/4,096 | 4,096/4,096 | 0 |
| 1 mm | 4,096/4,096 | 4,011/4,096 | 85 |
| 2 mm | 4,096/4,096 | 3,947/4,096 | 149 |
| 4 mm | 4,096/4,096 | 3,784/4,096 | 312 |
| 6 mm | 4,096/4,096 | 3,618/4,096 | 478 |

These are all samples of the exact GLB beta exports above, now over
their whole texture-backed surface, not the hand-selected panel probes.
This run had zero off-surface points and ties. The separate solid-color
GLB control correctly reported no supported texture samples; OBJ is
explicitly unsupported in this UV audit. These diagnostics neither change
the split nor make it eligible or ineligible for printing on their own.

### Same artwork, more triangles

The fixture generator now has `--subdivisions 0..3`: each pass replaces
one triangle with four coplanar triangles and maps the new vertices to
exactly the same UV positions on the same image. Shared midpoints are
reused across the two material groups. The final images are byte
identical across levels. Tests check volume, bounds, closure, and
colors at fixed inside/outside points after reimport. This isolates
the centroid sampling effect from changes to the visible artwork.

```sh
python benchmarks/subtriangle_texture_control.py /tmp/dense-stripe --width 6 --subdivisions 3
PYTHONPATH=/path/to/beta-checkout/src python -m colorsplit split /tmp/dense-stripe/same.glb \
  --size 48 -o /tmp/dense-stripe/out.zip
```

The released beta was run on GLB at four resolutions (48, 192, 768 and
3,072 triangles) for each width. For each accepted ZIP, the independent
probe revisits the very same 768 points across all resolutions.

| Width | 48 faces | 192 faces | 768 faces | 3,072 faces |
| ---: | --- | --- | --- | --- |
| 0 mm | 100.00% | 100.00% | 100.00% | 100.00% |
| 2 mm | 100.00%; stripe 0/64 | 100.00%; stripe 0/64 | 100.00%; stripe 0/64 | 97.10%; stripe 0/64 |
| 4 mm | 100.00%; stripe 0/128 | 100.00%; stripe 0/128 | refused (93.95%) | refused (90.95%) |
| 6 mm | 100.00%; stripe 0/192 | 100.00%; stripe 0/192 | refused (87.60%) | refused (87.85%) |

Percentages are the original solver's scores; the parentheses show the
best unexported candidate on refusal. The stripe samples are measured
in the resulting 3MF, not from its report. The physical shape and
artwork were fixed at each width, yet the 4 and 6 mm inputs switched
from a clean-looking acceptance to refusal when the triangles were
refined. A finer mesh can reveal the loss to the solver, but does
not restore the stripe: every accepted striped case still missed
all of its stripe probes. This is diagnostic evidence, not a workflow
recommendation to subdivide every input, and no prints were attempted.

### Rigid input orientation

The strict splitter examines planes perpendicular to the input axes.
This control rotates the **whole** 48 mm tapered octagonal GLB (48
triangles, two uniform face colors, 19,152 mm³), not just its paint.
No mesh or color is added or removed. We compare the same geometry
after a diagnostic pre-alignment: fit the shared planar color boundary
and rotate its normal onto Z, rejecting nonplanar boundaries and
colors that span both sides. Alignment operates on the original
fixture data before GLB encoding, not arbitrary imported GLB files.

```sh
python benchmarks/rigid_orientation.py --checkout /path/to/beta-checkout \
  --output-dir /tmp/new-orientation-evidence
```

All 12 runs use beta.1 source tree `1229b7605653e2ba61ec97bb41d6e5993b22c08f`,
48 mm target, 0.4 mm nozzle and the 95% threshold.

| Whole-model X rotation | As imported | After planar alignment |
| ---: | --- | --- |
| 0° | accepted, 100.00%, Z | accepted, 100.00%, Z |
| 15° | accepted, 95.73%, Z | accepted, 100.00%, Z |
| 30° | refused, best 91.48% | accepted, 100.00%, Z |
| 45° | refused, best 86.03% | accepted, 100.00%, Z |
| 90° | accepted, 100.00%, Y | accepted, 100.00%, Z |
| 180° | accepted, 100.00%, Z | accepted, 100.00%, Z |

The accepted bundles passed the STL/3MF round-trip and independent
assembled-overlap audit (0 mm³); the solver logged 26 assembly poses
for each. Strict refusal produced no ZIP. This is one synthetic model
and six orientations, not six models, and no slicer or physical test.

The target is the maximum axis-aligned bounding-box extent. It changes
after rigid rotation: the as-is 15°, 30° and 45° runs apply scale
factors 0.940749, 0.949194 and 1.028519 before solving. The aligned
fixture restores the original extent. Future input alignment should
decide and test when to size the output, not silently change its scale.
This control shows a recoverable case of orientation sensitivity. It
does not add alignment to the product or address curved color seams,
multiple materials, or articulated assembly.

### Thin tab: clean slicer report can still lose a wall

One 48 mm original GLB contains a 16 × 16 mm two-color body and a
vertical tab on its lower half (9 mm reach, 24 mm height, variable
width). There are no overlaps or welded-together phantom parts in the
input. Exact beta.1 accepted all five widths at both nozzles, with
color scores 99.775–99.900%. The lower print STL retained the tab;
the independent probe verifies points just inside and outside its
nominal width, 2 mm in from the distal end, before reading toolpaths.

```sh
python benchmarks/thin_tab_control.py tab.glb --width 0.25
PYTHONPATH=/path/to/beta-checkout/src python -m colorsplit split tab.glb \
  --size 48 --nozzle 0.4 -o tab.zip
unzip -p tab.zip print/01-base.stl > tab.stl
# Slice only tab.stl using the official Orca 2.5.3 Linux CLI and the
# A1 / Generic PLA presets above, supports off and strict mode.
# Set wall_generator to classic or arachne; disable enable_arc_fitting
# in both runs. Leave detect_thin_wall at the preset's 0.
python benchmarks/audit_thin_tab.py "$out" tab.stl \
  --width 0.25 --nozzle 0.4 --generator arachne
```

The audit checks the loose/packed G-code and STL correspondence,
applies both packed 3MF transforms (including arranger rotation), and
counts inner/outer perimeter extrusion centerlines touching a 1 mm
radius around the tab probe between Z=2 and 20 mm. A second probe on
the main body's side wall must show extrusion. These are counts of
G-code moves, not independently printed layers or mm³ of material.

| Nominal tab | 0.2 classic | 0.2 Arachne | 0.4 classic | 0.4 Arachne |
| ---: | ---: | ---: | ---: | ---: |
| 0.15 mm | 0 | 181 | 0 | 0 |
| 0.25 mm | 362 | 181 | 0 | 91 |
| 0.35 mm | 362 | 362 | 0 | 91 |
| 0.45 mm | 362 | 362 | 182 | 91 |
| 0.80 mm | 724 | 724 | 182 | 182 |

All 20 plates sliced without warnings, with a single filament. Five
nevertheless showed **zero** measured wall paths in the distal tab.
Arachne preserved wall paths for the 0.25/0.35 mm tabs with the
0.4 mm nozzle that Classic omitted; it still omitted the 0.15 mm tab
with that nozzle. Do not treat successful slicing as proof that a
thin feature survives. Check the sliced preview at that feature,
try Arachne or a smaller nozzle when appropriate, and thicken an
omitted tab if it must remain. These figures are profile-specific;
a centerline is not proof of actual bead dimensions, strength or
successful printing. All hashes and estimates are in
`thin_tab_orca_results.csv`. No physical printing was performed.

#### Same STL bytes in Bambu Studio

Bambu Studio 02.09.02.65 Linux CLI was run on the **same ten base
STLs** as Orca, with A1 / Generic PLA, supports off, standard layer
height (0.10/0.20 mm), Classic/Arachne, and arc fitting and separate
thin-wall detection off. Within each profile the inputs were
arranged without auto-orienting. The two slicers' vendor presets are
not identical. The audit now also counts recognized model infill and
bridge moves, to distinguish a missing perimeter from a feature that
was filled with an alternate toolpath.

```sh
AppRun --datadir "$cache" --load-settings "machine.json;process.json" \
  --load-filaments filament.json --orient 0 --arrange 1 --slice 0 \
  --outputdir "$out" --export-3mf "A1.gcode.3mf" tab.stl
PYTHONPATH=src python benchmarks/audit_thin_tab.py "$out" tab.stl \
  --width 0.25 --nozzle 0.4 --generator arachne --slicer bambu
```

All 20 Bambu jobs were warning-free single-filament slices. Bambu
had no detected wall **or fill** paths in the distal probe in four
cases, versus five for Orca. Four failures were shared: 0.15 mm with
Classic at both nozzles, and 0.25/0.35 mm with Classic at 0.4 mm.
Both sliced the 0.25/0.35 mm tab in Arachne at 0.4 mm. The only
binary disagreement was **0.15 mm / 0.4 mm / Arachne**: Bambu
generated 91 wall moves in the measured region, Orca generated none
under its tested preset. On the 0.45 mm / 0.2 mm / Classic Bambu
control, gap fill added 181 moves beyond the 362 perimeter moves.
All paired STL hashes are identical; see
`thin_tab_cross_slicer_results.csv` for hashes and estimates for both
slicers. The comparison shows why there is no universal
nozzle-only cutoff. It does not imply a 0.15 mm printed wall is
dimensionally accurate or usable.

## Khronos materials holdout

Eight unmodified GLBs from [Khronos glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea)
were added to the 30 existing public inputs. The pinned sample contains
textured props, a skinned character, several forms of multi-shell
geometry, and assets that require non-identity UV transforms. None
were selected using their acceptance scores. Original asset credits,
licenses and SHA-256s are in `inputs.csv`; only metadata/results are
committed to ColorSplit. This is a material/rendering stress set,
not a representative collection of printable game figurines.

```sh
PYTHONPATH=/path/to/beta-checkout/src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 \
  python benchmarks/run.py --output /tmp/materials-holdout --download \
  --filter materials-holdout__ --jobs 2 --timeout 40
```

Exact beta.1 `7f5e0d3c3dcfc8162bcc8700baa0dea28499110f` and QA
`199fd35bac60ddbaedff0f3515200f8c663e1396`, 65 mm,
two colors and the default 0.4 mm nozzle, had identical outcomes
and reported scores on this set. With strict settings, six imported
but were refused and two failed import with an unsupported required
extension. Six separate repair/allow-loss runs did not export.
See `khronos_materials_holdout_results.csv` for hashes, times and memory.

| Input | Strict | Repair + allow loss |
| --- | --- | --- |
| Barramundi Fish | single-volume gate; three welded closed components | best color 39.925% |
| Boom Box | single-volume gate | best color 56.075% but no assemblable cut |
| Fox | no candidate met color gate; static mesh only | still refused; no candidate score |
| Glam Velvet Sofa | required `KHR_texture_transform` unsupported | not attempted |
| Lantern | single-volume gate | shape P95 1.7647 mm above 1.5 mm gate |
| Materials Variants Shoe | single-volume gate; alternative materials not evaluated | best color 31.175% |
| Sheen Chair | required `KHR_texture_transform` unsupported | not attempted |
| Water Bottle | single-volume gate | shape P95 1.6494 mm above 1.5 mm gate |

Sofa material metadata contains 5× UV tiling and rotations. Chair
contains offsets, scales and a UV-set override, not merely an
explicit identity transform. An importer should preserve those
coordinates rather than suppressing the error. That would only
clear the import gate, not prove color, geometry, slice, or assembly.
No slicer ran on these outputs because there were no bundles.

### UV import: independent source-texel audit

This read-only audit checks the PR #35 importer against the actual GLB
accessors and embedded images, not a second invocation of its sampler.
It reconstructs world-space triangle positions independently to register
each tested primitive with a single imported face range. The reference
rotates complex-valued UV coordinates in the original top-left
coordinate system. It checks each eligible face at its centroid and
at a fixed off-center barycentric location, with nearest repeat
sampling. It applies the glTF base-color factor in linear space.

```sh
PYTHONPATH=/path/to/pr35/src python benchmarks/check_uv_transform_reference.py SheenChair.glb
```

On the pinned Sheen Chair, three opaque base-color primitives contributed
**72,192 comparisons**. The report separates 229 near texel edges,
where the importer's float32 V conversion can change the texel decision.
For the remaining **71,963** comparisons, the reference using the exact
glTF factor agreed to within 3 RGB byte levels. It was exactly equal in
36,414 comparisons; 1,536 had an error of 3. Repeating the independent
calculation with the factor rounded to 8 bits, as the current
Trimesh material object stores it, gave **71,963/71,963 exact** interior
matches. The wood material accounts for all 3-level differences. The
result isolates premature factor quantization from UV mapping on
these tested faces; it is not an allowance for arbitrary loss of color.

Glam Velvet Sofa imported but had no transformed opaque **base-color**
textures to audit; the transforms are on its normal maps. Neither
asset is claimed to render exactly, export, slice, or print.
See `khronos_uv_reference_results.json` for hashes and per-primitive
breakdown. Only aggregated metrics are stored, not the model or textures.
