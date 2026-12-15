# PR #45 QA: eight-facet and sheared exterior color seams

The [orthogonal control](PR45_EXPORTED_LINEAR_SEAM.md) measured the seam
on four planar walls. This independent holdout builds 44-triangle, single
closed octagonal prisms without duplicate interfacial triangles. It checks
eight exterior facets per model using explicit projected panels, including
bevel surfaces, and retains the actual 3MF colors and coordinates. There
are straight and longitudinally sheared variants; the third control
moves the source color seam off center before exporting.

The source is 65 mm at the longest dimension after normalization. For
each facet, a local (Y, tangent) projection preserves the seam coordinate,
while a facet Jacobian converts projected areas back to mm² (including
the normal component of shear). Along each facet the polygon intersects
three strips of 1e-6, 0.001 and 0.5 mm half-width. A triangle must be
coplanar to within 1e-5 mm normal distance. Internal contacts and end caps
are outside this experiment. Names, build poses and material assignments
are read directly from the assembly ZIP. Independent positive-area
intersection and non-overlap checks happen in rational panel coordinates.

For each model four original GLBs vary the texture only (one changed texel
vs a clean texture) and explicitly select nearest or linear. Exact pinned
PR #42 CLI returned 1.0 and emitted matching print geometry and colors
within each set of four. The shadow texture audit bounded the clean case
and located the altered texel's shade change separately. The exterior
geometry audit cannot substitute for that color audit when the output
geometry and palette are identical.

In-memory negative controls move only the seam vertices along each slanted
panel: both edges by +0.001 mm, or each edge by 0.001 mm in opposite
directions. The independent panel measurements must detect the correct
wrong-label area (0.1% of the ±0.5 mm strip), gap area (0.2%), or positive
overlap area (0.2%) without introducing a full-model compatibility claim.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python benchmarks/audit_beveled_exterior_seam.py \
  --source-tree /path/to/clean-pr42-head --work /new/output/directory
```

This does not change the beta, PR #45 or the underlying split. No print,
slicer behavior, curved-surface coverage or fitting validation is claimed.

| Fixture | Source seam (mm) | Exported seam offset on eight facets | Largest wrong-label area per facet (±0.5 mm strip) |
|---|---:|---:|---:|
| Straight beveled | 0 | 0 | 0 mm² |
| Sheared beveled | 0 | 0 | 0 mm² |
| Sheared with offset paint seam | -4.239130463391289 | -3.359e-8 mm | 9.036e-7 mm² |

No facet has a positive-area overlap in the original exports.
All 24 facets detect the 0.001 mm mislabel, the 0.002 mm opening, and
the 0.002 mm overlap in their respective controls. The clean texture
case bounds 748 patches per fixture with upper RGB distance 22.80;
the marked version retains the same independent witness, RGB
`133,96,202` vs `62,102,220`, 16.25–18.37 mm from the cut.
The checked-in JSON is a min/max summary; the full generated JSON
has SHA-256 `bbc9cd9a475f32fdee13d5717b68fe720c4f9e4d048651cf33d0ccc4a71ab6eb`.
