# A small third accent can disappear from a high-scoring split

This control uses a closed 48 mm original 24-sided tapered trophy
with two main colors and a saturated green belt at Z=36 mm. Only the
belt width changes. This is a face-material 3MF, not a texture assay.
Exact release source tree `1229b7605653e2ba61ec97bb41d6e5993b22c08f`
was run at 48 mm, default 4,000 scoring samples, strict 0.95 threshold,
0.4 mm nozzle and 0.25 mm clearance. The input palette budget was set
to two or three; the release still emits at most two monochrome parts.

| Belt height | Belt fraction of original surface | Beta score (2 / 3 input palette) | Result | Green in saved assembly |
| --- | ---: | ---: | --- | --- |
| 0 mm | 0% | 100 / 100% | Accepted | No green in source |
| 0.40 mm | 0.715% | 99.575 / 99.575% | Accepted | None |
| 1.00 mm | 1.777% | 98.600 / 98.600% | Accepted | None |
| 2.00 mm | 3.519% | 96.850 / 96.850% | Accepted | None |
| 5.00 mm | 8.538% | 40.300 / 92.100% best raw | Refused by color threshold | No bundle |

All accepted cases split at Z=24 mm, away from the belt. Eight
resulting ZIPs were checked and their assembled 3MF files reimported
to verify the two actual palette entries. A separate exact
triangle-plane area calculation maps the two output RGBs back to
the original exterior; this is a planar color assignment check, not
a scan of the final surfaces or a measurement of joint shape. Within
RGB distance 24 the accepted area's deficit equals the entire
green belt. The difference between the sampled score and this
exact area is visible even on an analytically controlled model.

At palette budget 2, the blue palette entry also moved by up to
nine byte levels in one channel, so exact-byte matching is not a
perceptual metric. Raising the budget to 3 preserved both broad
RGBs exactly but did not recover any green. With 5 mm of green no
two exact input colors could cover 95% of the original area: the
two most frequent colors cover at most 91.462%. That is an area
bound for exact RGB (also for the two separated supplied colors
under the distance-24 criterion), not a claim about alternative
multi-part or material-changing methods. No slicing or print.

The useful distinction is between a global acceptance score and a
statement that **each** authored color is represented. Changing
the input palette budget does not change the two-part output limit.

See `tapered_accent_results.csv`. Regenerate the original fixtures
and rerun with
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_tapered_accent.py
--work <new directory>`.

## Authored four-part alternative

A diagnostic fixture shows that the two-piece limit, rather than
a lack of volume for all three colors, blocks the narrow belt
here. Two red areas separated by green need independently placed
pieces in this design: blue base, red carrier, green through-ring,
and red cap. The lower red carrier has a peg long enough to pass
through the green ring and enter the cap. The upper and lower peg
interfaces have nominal 0.25 mm radial and axial clearance in
the designed frame. This is programmed for these authored test
fixtures; it is not automatic decomposition for other models.

For 2 mm and 5 mm belts, four bed-oriented STL meshes reimported
as individually positive, closed solids and were registered to
their assembly poses. The installed parts did not overlap. The
reverse extraction order cap → ring → carrier passed three
continuous +Z clearance checks using conservative swept annular
envelopes. Since the skirt and its bore roof both move up, the
envelope is an outer cylinder minus the guaranteed lower bore,
truncated only beyond the height of every stationary part.
Assembly uses the reverse order starting with the blue base.

| Belt | Ring moved 0.2 mm with cap installed | Ring bore deliberately 0.10 mm too small |
| --- | ---: | ---: |
| 2 mm | 92.434 mm³ overlap | 2.882 mm³ overlap |
| 5 mm | 81.160 mm³ overlap | 7.205 mm³ overlap |

These are negative controls, not geometries for printing. The
verified reference 3MFs preserve all three original RGBs.
At 3,072 stratified original exterior probes per case, the matching
colored output surface lay within 0.000001 mm of each probe; this
is a sampled exterior check, not a full color or physical guarantee.
No added volume outside the original was measured. Zero
geometric overlap does not certify surface finish, strength,
toolpath behavior, printer tolerances, or physical fit.

See `tapered_carrier_results.csv`. The stage file records the rigid
bed-to-assembly transform and matching spool color of each STL.
Reproduce with
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_tapered_carrier.py
--work <new directory>`. The staging step itself does not slice or print.

## Standalone A1 slicing without supports

OrcaSlicer **2.5.3**, Bambu Lab A1 / Generic PLA, Arachne, arc
fitting and supports off, staged orientation retained, one STL
per plate. The 16 actual slices (2 belts × 4 parts × 2 nozzles)
ran in strict mode with no warnings and no filament changes.
Every external-wall layer was present in both green rings.
The 2 mm ring has 20 outer-wall layers with the 0.2 mm nozzle
and 10 with the 0.4 mm nozzle; the 5 mm ring has 50 and 25.
The cap and carrier G-code includes bridge and internal-bridge
features with both nozzles. Clean slices do not establish that
the bridges print to tolerance over the blind bores.

| Green belt | Nozzle | Sum of four separate jobs | Filament estimate |
| --- | ---: | ---: | ---: |
| 2 mm | 0.2 mm | 173 min | 11.59 g |
| 2 mm | 0.4 mm | 73 min | 12.36 g |
| 5 mm | 0.2 mm | 177 min | 11.62 g |
| 5 mm | 0.4 mm | 74 min | 12.38 g |

These estimates exclude human handling and are not measurements
of physical printing or fit. The four separate jobs use three
spool colors; two red jobs may use the same spool. No claim is
made for multi-object packing or automated color assignment.

`tapered_carrier_a1_orca_results.csv` records each input and
G-code digest. The audit verifies the sliced archive against the
loose G-code and statistics and checks the input digest against
the staged manifest on either side of slicing. Both identical
blue bases were sliced. A second 16-job run matched all metrics
and all G-code bytes except the generator timestamp line. Follow
the A1 preset setup in
[INLAY_COMPARISON.md](INLAY_COMPARISON.md) (A1 / Generic PLA
0.10 mm and 0.20 mm layer presets), then run:

```sh
python benchmarks/audit_tapered_carrier_slices.py \
  --orca <Orca CLI> --presets <A1 presets> --staged <staging output> \
  --output <new directory>
```

## Blind bores: clean slicing did not imply a clear socket

Reused the 8 supports-off slices for the red cap and carrier.
Sliced both parts again at both belt widths and nozzles, with A1
supports on in two modes: the default `bridge_no_support=0` and
the bridge exclusion `bridge_no_support=1`. All 24 jobs (including
8 reused baseline jobs) were clean, single-spool slices.

The archived, arranged mesh was matched to the input STL before
mapping extrusion centerlines back to the assembly. Two circular
probes lie inside the respective 48-sided peg and socket
sections, with a 0.05 mm inset in XY and from each end in Z.
Counts are centerline witnesses, not extrusion volume.

| Mode | Jobs with support in the intended peg core | Lines per affected job |
| --- | ---: | ---: |
| Supports off | 0 / 8 | 0 |
| Supports on, default | 8 / 8 | 521–1,117 |
| Supports on, exclude bridges | 0 / 8 | 0 |

No model extrusion centerline entered either inset core. With
bridge exclusion there was no support material at all on these
parts, and the print-layer G-code body matched supports off
byte for byte in all eight comparisons. This is not a general
recommendation to disable bridge support: bridge sag, removal
of any supports, and physical fit were not measured. Slicer
warnings alone miss the support intrusion shown here. Apply
these results only to the same part orientation and profiles.

See `tapered_carrier_bore_results.csv`. Use the stage and the
supports-off output paths from above:

```sh
python benchmarks/audit_tapered_carrier_bores.py \
  --orca <Orca CLI> --presets <A1 presets> --staged <staging output> \
  --baseline <supports-off slicing output> --output <new directory>
```

## Bambu Studio cross-check on the same STLs

Bambu Studio **02.09.02.65** sliced 24 single-filament A1 jobs
without warnings, using the same red-part STL hashes and
bed orientation, 0.2/0.4 mm nozzles, Generic PLA and Arachne.
The support-on runs used normal automatic support at a 30°
threshold. Embedded project settings verified the requested
`bridge_no_support` value for all jobs. The support algorithms
and other vendor profile defaults are not assumed identical.

| Mode | Bambu jobs with support in peg core | Orca jobs with support in peg core |
| --- | ---: | ---: |
| Supports off | 0 / 8 | 0 / 8 |
| Supports on, bridges included | 8 / 8 | 8 / 8 |
| Supports on, bridges excluded | 0 / 8 | 0 / 8 |

Each Bambu positive has 27–54 crossing **linear** support
centerlines in the peg core. A further 35–66 curved support
moves per positive may cross it, based on reconstructed chords
and a 0.007 mm conservative probe expansion. The two slicers
segment toolpaths differently, so counts do not compare support
amount. No model extrusion was detected inside the inset peg
or socket probes. With bridges excluded, Bambu had no support,
but unlike Orca, Bambu's layer-body bytes differed from supports
off in all eight jobs. The maximum differences between those
two Bambu modes were 1.38 s and 0.0011 g in slicer estimates.

See `tapered_carrier_bambu_results.csv`. The two slicers agree
on these fixtures, not on all sockets or support settings.
Bridge sag, removal and fit still require a physical print.

```sh
python benchmarks/audit_tapered_carrier_bambu.py \
  --bambu <Bambu Studio CLI> --presets <Bambu A1 presets> \
  --staged <staging output> --output <new directory>
```

## Small fit coupons: flat versus conical socket roof

The generator below makes an original 12 mm square coupon with
the carrier's 48-sided, 4.70 mm diameter, 3.10 mm engagement pin.
A single pin tests 10 blind sockets (five radial gaps, 0.10 to
0.40 mm, and two roof shapes). The bore cylinder ends 0.25 mm
above the seated pin even when the cone continues higher. The
cone leaves 2.05 mm of stock above its apex at 0.25 mm radial
gap, versus 4.65 mm above the flat roof; it is not a drop-in
replacement where less stock is available.

All 11 bed-oriented STL files reimported as single closed,
positive solids. All sockets cleared the nominal straight
insertion sweep. An intentional 0.20 mm lateral offset
intersected both 0.10 mm sockets by 1.02046 mm³; a 0.20 mm
nominal clearance is at contact in the offset direction, not
a tolerance guarantee. A bore 0.10 mm smaller than the pin and
a flat roof 0.10 mm shorter than the pin were rejected by
overlap checks (4.46713 and 1.72999 mm³); neither negative
control was written to STL.

Ten actual OrcaSlicer 2.5.3 A1 jobs (common pin at both nozzles,
two 0.25 mm sockets at both nozzles with supports off/on) sliced
clean with one spool each. With ordinary supports on, support
centerlines entered the peg core under the flat roof (1,117 at
0.2 mm, 521 at 0.4 mm) and none entered under the cone.
The cone emitted no support at either nozzle but still emitted
a bridge on one layer. Bridge-tagged extrusion moves decreased
from 93 to 26 (0.2 mm) and from 38 to 20 (0.4 mm); move counts
do not measure bridge length, sag or seating quality.

With 0.4 mm nozzle and supports off, the pin plus one socket are
estimated at 23.4 min and 1.39 g (flat) or 1.41 g (cone) as two
separate jobs. These are slicer estimates. The remaining gaps
were geometry-checked only. No physical coupon has been printed.

Generate the original STLs (do not use intermediate G-code as a
universal printer profile) and reproduce the slice results:

```sh
PYTHONPATH=src python benchmarks/audit_tapered_fit_coupons.py --output /tmp/fit-coupons
PYTHONPATH=src python benchmarks/audit_tapered_coupon_slices.py \
  --orca <Orca CLI> --presets <A1 presets> --staged /tmp/fit-coupons \
  --output /tmp/fit-coupon-slices
```

See `tapered_fit_coupon_geometry_results.csv` and
`tapered_fit_coupon_slice_results.csv`.

### Matched coupon check in Bambu Studio

Bambu Studio 02.09.02.65 processed the same 10 SHA-matched A1
jobs, all single-spool and clean. It agreed that the flat roof
with normal automatic supports (30°) adds material in the peg
core while the cone does not add supports. Registration used
the actual arranged STL copy in each 3MF.

| Socket, supports on | Nozzle | Support lines in peg core | Possible support arcs in core |
| --- | ---: | ---: | ---: |
| Flat | 0.2 mm | 49 | 68 |
| Flat | 0.4 mm | 28 | 35 |
| Cone | 0.2 mm | 0 | 0 |
| Cone | 0.4 mm | 0 | 0 |

All sockets with supports off had zero observed support paths.
No model centerline was detected inside either inset core;
the arc probe used the same conservative expansion as above.
The cone reduced Bambu's bridge-tagged linear moves from 185
to 141 (0.2 mm) and 109 to 78 (0.4 mm). Both sockets still had
two Bambu bridge-tagged layers; the common pin alone had one.
These role counts are whole-plate counts, not a local roof
span or direct comparison of the two slicers' role semantics.

At 0.4 mm and supports off, Bambu estimated about 22.8 minutes
and 1.39 g or 1.41 g for pin plus flat or conical socket,
respectively, summed from separate jobs. This makes the
0.25 mm coupon a small candidate for a real fit test; it does
not validate the physical clearance or other gap settings.

See `tapered_fit_coupon_bambu_results.csv`. Reproduce the
cross-check after generating the same STL stage:

```sh
PYTHONPATH=src python benchmarks/audit_tapered_coupon_bambu.py \
  --bambu <Bambu Studio CLI> --presets <Bambu A1 presets> \
  --staged /tmp/fit-coupons --output /tmp/fit-coupon-bambu
```

### Reproducible physical-trial handoff (unprinted)

Package only the three nominal 0.25 mm artifacts, not the
unverified gap variants. The packer compares source SHA-256
against the full Bambu and Orca result matrices before writing.
The ZIP contains both quick starts, a blank measurement sheet,
the exact evidence CSVs and per-member hashes. It contains no
slicer presets, executable toolpaths, or physical-fit claims.
Use one STL per plate as tested; a combined plate is not part
of this evidence.

```sh
python benchmarks/package_tapered_fit_trial.py \
  --staged /tmp/fit-coupons --output /tmp/ColorSplit-3D-A1-Fit-Trial.zip
```

Use the already verified STL bytes for the handoff. A fresh
generation on another platform can produce different STL bytes
even when the nominal geometry checks pass. Windows CI found
a different cone hash. The packer deliberately refuses that
unverified hash instead of substituting it. The ZIP contract
test uses deterministic test data; the geometry test separately
verifies the regenerated solid.
