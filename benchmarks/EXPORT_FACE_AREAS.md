# Independent export face-area check

Scope: beta.1 source tree (`7f5e0d3`) versus
[PR #36](https://github.com/Vkobblet/ColorSplit-3D/pull/36) as of
`2b35d039fb65ff94d6f0b164e97a4811c2757943`. Both ran on Linux with
Python 3.12.16; the exact candidate passed 101 tests with Qt offscreen.
This measures export geometry only, not slicer or physical acceptance.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/probe_export_face_areas.py
```

The generated tetrahedron retains its 10 mm³ volume and bounds after
one triangular face is divided into three. Two placements were tested:
at the origin and translated 4,096 mm on X and Y (a serialization
stress test, not normal printer placement). A collinear point yields a
zero-area face while the indexed mesh stays closed. Two very small but
nonzero heights test whether STL precision erases the face.

| Control | Beta.1 | PR #36 |
| --- | --- | --- |
| Exact zero, both placements | STL, zero-area face survived | Both refused |
| Min area 1.19209e-7 or 6.10352e-5 mm², origin | STL, both areas retained | Same |
| Same tiny areas, far from origin | STL, both areas became zero | Two indexed 3MF fallbacks, both source areas retained |
| Larger face (0.0078125 mm²), both placements | Valid STL | Identical behavior |

Reopened areas were calculated apart from the exporter. This does not
impose a minimum printable feature size, and positive area alone does
not prove an entire part is free of self-intersections.

## CLI and earlier artifacts

Both checkouts processed the same six generated inputs (source SHA-256 recorded)
(flat/wavy cylinder amplitudes 0, 1, 3 and 6 mm, plus 0.15 and 0.80 mm tabs),
at 48 mm, two colors and both 0.2/0.4 mm nozzle settings. The 12 paired
CLI results matched: 10 accepted pairs had byte-identical print STLs and
two refused the 6 mm wave on color. There is no new slicer run here.

For earlier exact beta regression archives, a separate raw binary STL
audit found no zero/nonfinite triangles in 26 bundles (52 print and
52 coupon members, 24 unique STL payload hashes). These are selected
synthetic fixtures; the count is not evidence that all old or new
exports are safe.
