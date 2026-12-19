# Geometry and evidence

## Main branch, v0.1.0-alpha

1. **Import.** Convert local input meshes into millimeters. The loader extracts per-face RGB where present and preserves instance transforms. Textures are sampled once per triangle, so an image edge within a large triangle can be missed. Never fabricate a palette for absent or incomplete source colors.
2. **Prepare.** Normalize to the target maximum dimension, weld without touching the original face-to-color association, and require a positive connected Manifold volume. If repair was requested, voxelize at bounded pitch, close/fill, rebuild a closed surface, and again require one positive volume. Reject outputs beyond the bidirectional sampled distance threshold. Internal or redundant source surfaces can inflate the reverse sample; this is conservative and not a Hausdorff guarantee.
3. **Choose color bands.** Sample source RGB nearest to the prepared exterior, quantize using deterministic weighted palette estimation, and score planar cuts at regular intervals on all three axes. For each half choose its dominant color. Use the smaller of dominant-cluster agreement and area fraction within RGB distance 24. This score measures sampled RGB agreement. For small single-frame glTF textures, the nearest audit can also accept other valid filters if alpha is constant and each RGB channel is constant or multiplied by an authored exact zero. The user can set a minimum threshold; losing color is never an implicit fallback.
4. **Make parts.** Use Manifold booleans to intersect the single prepared volume with two halfspaces. Reject disconnected pieces, tiny volumes and thin nominal joint envelopes. Attach a straight peg to one half; subtract a matching socket from the other. The polygonal cylinders are coaxial and the nominal gap is radial per side plus axial. As long as the original cut plane separates the two bodies, only the peg can enter the upper half during straight installation. Check the socket envelope in the final insertion range and sample the actual assembly at 26 poses. Check positive volumes and total volume change, not just assembled overlap.
5. **Export.** A passing result yields aligned 3MF, independent printable mesh STLs brought to the bed plane, a SVG assembly diagram, JSON measurements and a joint coupon. A refused result yields structured diagnostics and no print ZIP. No printer transport. A print support flag and global self-intersection proof are deliberately not inferred from watertightness.

An authored glTF texture transform with both UV scale components zero fixes the sample point across a primitive. The audit accepts a valid minification filter in this case when the magnification filter explicitly selects nearest and the sampler otherwise passes validation.

Reports include `shape_directions` with the sample count, p95, maximum and count above `shape_limit_mm` for each direction. When source-to-prepared distances dominate, some original surface samples are far from the resulting boundary. Those samples still need a visibility check to distinguish exterior features from internal surfaces.

With repair enabled, the solver can unite two closed positive shells directly if their interiors overlap and each contributes positive volume outside the other. It also welds complete numerical seams between open components. Boundary vertices must have unique partners within 0.01 mm, and each boundary edge must match an oppositely directed edge on another component. The weld moves each paired vertex to its midpoint and creates no new triangles.

The solver can also cap convex three- or four-edge boundary loops. Each loop must fit within twice the repair pitch in diameter. Adjacent faces must lie on the same plane and outside the loop. A cap must still produce one positive watertight Manifold solid and pass the existing shape and color checks.

For small groups of components, repair can also join an open attachment to closed bodies. It closes triangular or quadrilateral loops and checks every new triangle against one existing convex body's supporting planes. Every vertex must lie strictly within that same body. The solver then unions the complete components and applies the normal shape, color and assembly checks before export.

## Experimental branch `experiment/adaptive-color-seams`

Proposes additional cut planes from near-axis shared edges between differently colored faces, prioritized by edge length. Keeps the same guarded booleans and no-loss behavior. A specific test uses a coarse 3 mm candidate grid and verifies recovery of the true 32.5 mm seam at a 99.9% threshold. Useful for broad planar seams; not arbitrary local patches or curves. This branch is separate until the fixed public corpus is rerun. Does not change the main benchmark.

## Why the first prototype is deliberately narrow

The earlier lab closed 31 color groups by label transfer into a shared volumetric grid but got 140 shells and multiple blocked trajectories. v0.1 refuses rather than exporting those shells as a print design. A next hybrid can preserve a single base shell, insert eligible shallow local patches with a clear exterior motion, then rank fewer broad seams; use named experiments and an untouched control set for comparisons. Position-check overlap, source/repair color, local feature width, and actual slice remain independent measurements.
