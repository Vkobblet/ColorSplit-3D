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
