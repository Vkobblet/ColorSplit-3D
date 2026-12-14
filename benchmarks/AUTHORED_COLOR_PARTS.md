# Already separated parts: same shapes, different import grouping

This audit builds five original 16 mm socket-and-insert cases and encodes
each assembly as both GLB (two colored scene nodes) and core 3MF (two
colored build objects). Every part is closed, independently positive,
and has one uniform color. Both formats retain two recoverable color
solids after import. A test-only recovery separates triangles by their
imported RGB, verifies whole solids, and compares bounds and volume to
the authored geometry. This is safe only for these controlled fixtures;
a material label in an arbitrary model need not identify a part.

Using exact beta.1 source tree `1229b7605653e2ba61ec97bb41d6e5993b22c08f`,
the normal split refused all ten inputs with `single_volume_required`.
The geometry inspector recovered both GLB nodes as candidates, but read
each 3MF as a single flattened group even though both RGB solids were
still present. Therefore a no-repair 3MF inspection can lack candidates
solely because it loses authored grouping.

For the original rectangular insert, an axis-aligned translation sweeps
an exact rectangular prism. Intersecting that prism with the untouched
host tests the whole straight trajectory for positive-volume
interference, not just some poses. All six directions were checked.

| Shape | Original overlap | Insert paths with no measured positive-volume interference | GLB assembly diagnostic |
| --- | ---: | --- | --- |
| Open socket, 0.25 or 0.10 mm per-side gap | 0 mm³ | +Z only | Certified relative axial order |
| Open socket, nominal tangent sides | 0 mm³ | +Z only | Sampled order only, no clearance |
| Open socket, 0.10 mm per-side interference | 6.24 mm³ | None | Sampled order only **after** trimming 6.24 mm³ |
| Vented enclosed socket, 0.25 mm per-side gap | 0 mm³ | None | No axial order |

The last case has a small vent that reaches the exterior but does not let
the insert out along any tested axis. Rotating or deforming pieces was
not tested. Zero overlap and a tangent sweep are not equivalent to a
physical fit. The trimmed diagnostic cannot be used to claim that the
original interfering geometry assembles. There was no print export,
slicing, or physical printer test.

The result suggests keeping an existing authored assembly separate
from the cutting workflow rather than repairing/unioning its parts by
default. See `authored_color_parts_results.csv` for raw values. Regenerate
the original fixtures locally with
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_authored_color_parts.py
--source-tree <beta checkout> --work <fixture directory> --output <csv>`.
No third-party assets are included.

## Separate slicing on an A1

In a follow-up, the two closed solids were recovered from the pinned GLB
fixtures, not exported by the beta splitter. QA staged five different
hosts and the identical insert once (verified byte-identical across the
five cases). OrcaSlicer 2.5.3 with standalone A1 / Generic PLA sliced all
six pieces with each of 0.2 and 0.4 mm nozzles, Arachne, supports off,
nominal layers 0.10 and 0.20 mm respectively. All 12 jobs had one color
and no slice warnings. This includes the interfering and trapped negative
controls, so a clean slice does **not** show that parts fit or assemble.

The G-code embedded in the sliced project was checked against its
sidecar. Verified plate transforms map deposition line segments back to
assembly coordinates. A slab intersection counts straight extrusion
centerlines entering the nominal insert's axis-aligned box or its entire
upward transit, each inset 0.02 mm on each face to reject tangencies.
It does not model bead width, deformation, friction, or physical fit.

| Host | Model segments in nominal insert, 0.2 / 0.4 mm | Model segments in upward transit, 0.2 / 0.4 mm |
| --- | ---: | ---: |
| 0.25 mm or 0.10 mm positive gap | 0 / 0 on both | 0 / 0 on both |
| Tangent | 0 / 0 | 0 / 0 |
| Interfering | 160 / 0 | 348 / 0 |
| Vented enclosed | 0 / 0 | 458 / 132 |

No support paths were present with these settings. The enclosed roof
intercepts the toolpath transit despite a clean static box. The known
interference is missed by the 0.4 mm centerline check; retain the
geometric overlap guard, and don't infer clearance from this check.
For example, the open 0.25 mm design's two separate jobs total about
43:06 / 1.82 g at 0.2 mm and 24:48 / 2.00 g at 0.4 mm (slicer estimates
including job overheads). Physical printing and assembly still need
verification.

See `authored_color_orca_results.csv` for hashes and counts.
After generating the authored fixtures above, run
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_authored_color_slices.py
--cases <fixture directory> --orca <Orca CLI> --presets <A1 presets>
--output <new directory>`. No printer was contacted.

## Bambu Studio counterpart

Bambu Studio 02.09.02.65 sliced the exact Orca STL bytes for the open
0.25 mm, interfering, and enclosed hosts plus the common insert.
Eight standalone A1 / Generic PLA jobs were clean at 0.2 and 0.4 mm
with Arachne and supports off. Every job had one filament and zero
filament changes. Mesh placement, nozzle, support settings, embedded
G-code digest, and the sidecar were verified. No model or support
extrusion arcs occurred in these cases. Profile algorithms and estimates
are slicer-specific even though these inputs and key toggles match.

| Host | Bambu static box hits, 0.2 / 0.4 mm | Bambu upward transit hits, 0.2 / 0.4 mm | Orca upward transit hits, 0.2 / 0.4 mm |
| --- | ---: | ---: | ---: |
| 0.25 mm positive gap | 0 / 0 | 0 / 0 | 0 / 0 |
| Interfering | 160 / 0 | 348 / 0 | 348 / 0 |
| Vented enclosed | 0 / 0 | 463 / 128 | 458 / 132 |

Both slicers miss the interference at 0.4 mm with the centerline
check; the source mesh still has 6.24 mm³ static overlap. Both catch
roof paths that obstruct installation on the enclosed model while
leaving the static box empty. The cross-check supports keeping the
solid sweep check independent of slicing, not treating matching
warnings or centerline results as proof of physical fit. Bambu's
estimated two-job total for the open 0.25 mm case is 42:13 / 1.82 g
at 0.2 mm and 24:20 / 1.98 g at 0.4 mm. No print or physical assembly
was performed.

See `authored_color_bambu_results.csv` for hashes and counts.
After reproducing the Orca staging above, run
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_authored_color_bambu.py
--cases <fixture directory> --staged <Orca output directory>
--bambu <Bambu Studio CLI> --presets <A1 presets> --output <new directory>`.

## Lateral margin is a separate check

A follow-up used the same five SHA-pinned GLBs and the exact beta.1
source tree. The test widens the nominal rectangular insert by the
selected margin **on each side in X and Y** (no Z change). The resulting
box covers all lateral displacements with independent X and Y errors
bounded by that margin. For straight vertical translation, its whole
sweep is again one box, from the assembled bottom past the host top.
An analytic volume oracle using the original fixture dimensions,
including the vent cut, matched all 40 mesh Boolean measurements to
within 0.0001 mm³.

| Host | Last tested margin with no positive-volume conflict | First tested margin with positive-volume conflict | Swept overlap there |
| --- | ---: | ---: | ---: |
| 0.25 mm open gap | 0.25 mm (contact boundary) | 0.30 mm | 7.872 mm³ |
| 0.10 mm open gap | 0.10 mm (contact boundary) | 0.15 mm | 7.353 mm³ |
| Tangent | 0 mm (contact boundary) | 0.01 mm | 1.387 mm³ |
| Interfering | None | 0 mm | 13.494 mm³ |
| Vented enclosed | None | 0 mm | 48.000 mm³ |

A zero-volume intersection at the nominal gap does not exclude
surface contact. With a hypothetical 0.20 mm lateral error budget,
the 0.25 mm opening keeps 0.05 mm nominal reserve; the 0.10 mm opening
fails that budget despite its clean slice. These are digital fixture
results, not tolerance recommendations for PLA, estimates of nozzle
accuracy, or certificates for rotated or nonrectangular insertions.
Surface roughness, axial error, friction and deformation were not modeled.
No model was printed.

See `authored_color_clearance_results.csv`. After generating the
fixtures, run
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_authored_clearance.py
--cases <fixture directory> --output <new CSV>`.

## Convex keyed inserts: when a bounding box is too conservative

A second fixture set used original diamond and octagon inserts in
matching 16 mm hosts. For a convex solid translating in a straight
line without turning, the hull of its two endpoint poses is its exact
swept solid. The 25 tests used five fixture poses and lateral margins
0, 0.05, 0.10, 0.20 and 0.30 mm, implemented as a convex expansion
in X/Y. An independent planar polygon clipping and area calculation
matched all swept overlaps within 0.0001 mm³.

| Fixture at nominal pose | Convex swept overlap | Bounding-box swept overlap |
| --- | ---: | ---: |
| Open diamond | 0 mm³ | 52.981 mm³ |
| Open octagon | 0 mm³ | 31.341 mm³ |
| Octagon pre-rotated 22.5° | 0.598 mm³ | 15.552 mm³ |
| Octagon offset 0.20 mm | 2.490 mm³ | 32.803 mm³ |
| Roof over the octagon | 33.941 mm³ | 60.908 mm³ |

The box rejected all 25 tests and falsely rejected five clear paths.
The exact sweep correctly preserved both clear nominal paths without
missing the rotated, offset or trapped controls. On exact beta.1
source tree `1229b7605653e2ba61ec97bb41d6e5993b22c08f`, the existing
banded inlay check agreed on 25/25 using the internal helper directly.
The separate face sweep agreed on the 15/15 tested margins it supports
(0.10, 0.20, 0.30 mm). The production envelopes also pad Z, unlike this
lateral-only oracle; these fixtures have 0.35 mm floor clearance, so
that distinction did not affect the results. This checks an internal
sweep, not a feature that imports and exports these parts automatically.

The radius differences between matching polygons are not per-side
XY translation budgets. For example, the nominal 0.10 mm radius
difference octagon passed a 0.05 mm XY margin but failed 0.10 mm in
the square error envelope. The misindexed insert was held at its
rotated pose for the vertical sweep; no rotating trajectory or
nonconvex exact sweep was tested. No physical print or fit test.

See `convex_socket_sweep_results.csv`. Reproduce with
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_convex_socket_sweep.py
--output <new CSV>`.

## Concave keyed inserts: when a convex hull closes the notch

Original L and U prisms provided a held-open concave notch.
Their exact straight vertical sweeps are unions of two or three
swept rectangular prisms, including the selected X/Y error margin.
A separate coordinate-cell area calculation predicted the overlap
volumes within 0.0001 mm³ across four poses and four margins.

| Pose | Exact swept overlap at margin zero | Convex hull overlap at margin zero |
| --- | ---: | ---: |
| Open L | 0 mm³ | 21.516 mm³ |
| Open U | 0 mm³ | 21.250 mm³ |
| U offset 0.375 mm | 6.906 mm³ | 25.500 mm³ |
| Roof over the L | 25.313 mm³ | 50.578 mm³ |

The global hull and beta's banded envelope blocked all 16 cases,
including six clear paths. They cannot distinguish material in the
unoccupied notch from actual motion interference here. The optional
face envelope matched 12/12 cases at 0.125, 0.25 and 0.375 mm:
four cases without positive-volume conflict and eight blocked.
At 0.25 mm the open fixtures are at the contact boundary, not a
guaranteed fit. At 0.375 mm they are blocked even with the exact sweep.
The optional face envelope was not called at zero margin (unsupported).

The beta comparison uses `1229b7605653e2ba61ec97bb41d6e5993b22c08f`.
The internal face sweep applies Z padding as well; the fixture's
0.50 mm base clearance avoided a change in outcome. The finding is
limited to extruded rectilinear controls and does not justify relaxing
shape, collision, runtimes or export gates. No physical fit, rotating
path, print or production change.

See `concave_socket_sweep_results.csv`. Reproduce with
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_concave_socket_sweep.py
--output <new CSV>`.

## Slicer-native saves can change the assembly pose

The open and enclosed 0.25 mm originals were loaded and saved as
projects by Bambu Studio 02.09.02.65 and OrcaSlicer 2.5.3 CLI with
A1 profiles, with arrangement off and on. These were **eight actual
project saves**, not generated lookalikes or slices. An independent
test-only reader followed the two native cross-file mesh references
and both placement transforms. All eight retained two closed original
part shapes (centered vertex sets within 0.00002 mm, unchanged triangle
counts, volume difference at most 0.001 mm³).

| Save setting | Original assembly overlap | Saved project overlap | What moved |
| --- | ---: | ---: | --- |
| Arrange off, both slicers | 0 mm³ | 48 mm³ | Insert lowered by 3.35 mm relative to host |
| Arrange on, Bambu Studio | 0 mm³ | 0 mm³ | Insert lowered by 3.35 mm and separated by about 12 mm in Y |
| Arrange on, OrcaSlicer | 0 mm³ | 0 mm³ | Insert lowered by 3.35 mm and separated by 22 mm in Y |

A clean plate pose is not the authored assembly pose. Even with
arrangement disabled, the CLI dropped each part independently to the
bed. Do not treat these build transforms as assembly transforms;
recovering intent from arbitrary vendor metadata is unverified.
The exact beta.1 source rejects all eight native projects with
`Cross-file 3MF components are unsupported`. It reads the original
core 3MFs as one flattened group each. Neither slicer save retained
the two source RGBs in the assigned slots; Orca assigned 1/1 and
Bambu saved 1/2, but the Bambu palette only specified one slot here.
Slot IDs are not proof of correct color. No native parser, print or
corrected export was shipped in this check.

See `native_socket_project_results.csv`. After generating the
fixtures, run
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_native_socket_projects.py
--cases <fixture directory> --bambu <CLI> --bambu-presets <A1 presets>
--orca <CLI> --orca-presets <A1 presets> --output <new directory>`.
Native archive hashes identify measured runs; slicer-generated
metadata can change the bytes without changing the geometry.

## Grouped save control: preserving pose does not preserve color

The same original 3MF meshes and materials were left untouched, but
their two build items were replaced by one parent with two core
components. Bambu Studio and OrcaSlicer then saved both models with
and without arranging (eight real project saves). This time both
slicers retained one build item with two cross-file mesh references.
Composing the parent build placement with each component placement
showed no change in relative position to within 0.00002 mm. Both
parts retained their centered shape and zero static overlap.

After subtracting only the common bed translation for stable mesh
Booleans, the upward sweep still had zero overlap on the open case
and 48 mm³ on the blocked case. Thus the grouping preserved exactly
the placement distinction that the separate build item saves lost.
It did **not** solve color: both parts were assigned slot 1 in every
grouped save and neither received its original RGB. Nor does an
arbitrary multipart print object establish intended assembly;
these fixtures did so by construction. The native `assemble`
metadata was empty in the measured saves.

The beta.1 reader still refuses all eight native projects with
`Cross-file 3MF components are unsupported`. It accepts the grouped
core input for inspection as one flattened group; the split refuses
`single_volume_required`. This is a save and inspection comparison,
not actual slicing, physical validation, or a new import feature.

See `grouped_socket_project_results.csv`. Reproduce with
`PYTHONPATH=<beta checkout>/src python benchmarks/audit_grouped_socket_projects.py
--cases <fixture directory> --bambu <CLI> --bambu-presets <A1 presets>
--orca <CLI> --orca-presets <A1 presets> --output <new directory>`.
