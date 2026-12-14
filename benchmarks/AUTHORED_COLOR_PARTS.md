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
