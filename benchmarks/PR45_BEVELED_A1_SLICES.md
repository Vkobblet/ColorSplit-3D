# PR #45 QA: standalone A1 slicing of two beveled split models

This follow-up to [the exterior and texture checks](PR45_BEVELED_EXTERIOR_SEAM.md)
slices original straight and off-center sheared synthetic parts locally, one
STL per plate and one spool/color per job. It uses Bambu Studio and the
Bambu Lab A1 profiles for 0.2 and 0.4 mm nozzles, the Arachne wall generator,
and toggles ordinary automatic support. The exact exported STL bytes and the
ones from the marked source variant match. The marked texture still fails our
color check: successful slicing does not restore lost shades.

The baseline uses the exported bed orientation. For the upper socket part
we also flip only the part, with rigid registered STL round-trip checks,
to put the socket opening up. For both orientations the contained
placement in the sliced project is checked against the supplied STL. The
support audit transforms extrusion centerlines to assembly coordinates
and tests a slightly inset nominal peg solid; it verifies the probe is
inside the male part and away from the complementary solid. Arc moves
are approximated by short chords by the shared probe parser. Counts are
path segments/chords, not measurements of deposited plastic, access for
support removal, grip, strength, or fit. The 3MF assembly file is not sent
as a ready-to-print plate. No printer connection or physical print happened.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 PYTHONPATH=src \
  python benchmarks/audit_beveled_a1_slices.py \
    --bambu /path/to/BambuStudio/AppRun --presets /path/to/a1/presets \
    --fixtures /path/to/the/previous/beveled/run --work /new/output/directory
```

This changes neither the beta nor the product slicer profiles. Only code and
offline evidence are published; generated printer toolpaths remain local.

## Results

Bambu Studio 02.09.02.65 generated **24/24 clean single-color plates**
with zero material changes. Two runs agreed exactly on the input hashes
and warning states; time and mass estimates varied by at most 1.75 s and
0.000007 g. Both are slicer estimates. Four socket-down/support-on jobs
placed support centerlines inside the nominal peg core **without a warning**.
All four socket-up/support-on counterparts had zero support extrusion into
that core. The second run gave identical estimates with and without support for each
socket-up situation. Zero model extrusion centerlines
were found inside the peg core in any upper-part run.

| Upper part | Nozzle | Core hits, exported → socket-up (support on) | Time estimate, exported → socket-up | PLA estimate, exported → socket-up |
|---|---:|---:|---:|---:|
| Straight | 0.2 mm | 1,177 → 0 | 2:30:25 → 2:29:38 | 13.783 → 13.779 g |
| Straight | 0.4 mm | 534 → 0 | 0:37:31 → 0:37:10 | 14.306 → 14.307 g |
| Offset/sheared | 0.2 mm | 1,157 → 0 | 2:45:28 → 2:44:46 | 15.224 → 15.222 g |
| Offset/sheared | 0.4 mm | 527 → 0 | 0:40:52 → 0:40:30 | 15.984 → 15.989 g |

A count includes linear support segments and arc chords; it is not a
count of independent arches or contacts. The linear-only counts in the
four baseline cases were 38, 21, 35, and 22, so the positive result
does not depend on sampling arcs. Turning supports off also yields no
support material in the socket; that comparison does not prove that the
down-facing roof prints reliably. For these two controls, socket-up kept
support on without routing it into the mating region. A physical single-part
fit test would still be needed before making this a recommendation for
other peg/socket geometries.

Re-auditing the first run's saved 16 upper-part jobs reproduced all
positive/negative socket classifications. The straight positive counts
were unchanged; the offset counts varied by six segments, with no change
to the result. The repeat comparison and estimate deltas are in the
companion JSON.
