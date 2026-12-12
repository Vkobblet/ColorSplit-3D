# Experimental planar color inlays

```bash
python -m pip install -e ".[inlays]"
python benchmarks/run_planar_inlay.py demo.ply --make-fixture --subdivisions 3 --output demo.zip
# Or analyze supported mm-scale source geometry, without making a fixture:
python benchmarks/run_planar_inlay.py source.3mf --output parts.zip --gap 0.25 --nozzle 0.4
```

This separate branch reads original per-triangle colors from the normal loader. It finds accents on one flat Z-up cap, accepts only rectangular regions made from 2–512 conforming triangles apiece, and requires the non-top faces to use the base color. It deliberately refuses narrow, edge-adjacent, nearly touching, or too-shallow features. Unknown feature shapes must never be silently painted over. It does not handle arbitrary curved faces or texture maps.

Each accepted region creates a same-size insert and a slightly larger open-top cavity. With aligned rectangular prisms and disjoint XY footprints, the insertion is straight down and either insert can go first. Geometry checks verify the solid envelope before subtraction, remaining continuous base, clear path envelope, and 21 sampled positions per insert. The test covers lateral gap settings of 0.10, 0.25 and 0.40 mm. Geometric clearance is not tested real-world fit or retention: gluing may be needed. Subtle visible seams are expected. Source has no automatic "fits without glue" claim.

Original demo: a 40 × 24 × 5 mm flat tile with two 2 mm deep rectangular inserts, 0.25 mm clearance per side. Export comprises three watertight STLs and a standard assembled 3MF for reference. Actual Bambu Studio 02.09.02.65 A1 CLI, Generic PLA digital test: all three STLs sliced separately on both nozzles, without reported warnings. 0.4 mm: ~30m29s / 3.77 g total, 0.2 mm: ~59m53s / 3.29 g. These are slicer estimates, not measured physical prints. No G-code sent to hardware.

The production CLI/GUI and earlier axial split are unchanged. Next: test arbitrary coplanar triangulations and tapered inlays, then independent patterns and a physical clearance coupon before turning this into a general workflow.

## Triangulation follow-up

For each connected color patch, first compute the union of projected triangles (Shapely, optional experiment dependency). A matching sum of triangle areas alone can hide a hole if another triangle is duplicated. Reject positive overlap independently of coverage, reject holes or disconnected unions, and verify that the union covers its full axis-aligned bounding rectangle. Production CLI/GUI and export guards remain unchanged.

On the same original 40 × 24 × 5 mm geometry, two subdivision passes gave 32 triangles in each accent and three gave 128. Both produced the same insert dimensions and nominal fits as the two-triangle input, with zero measured path overlap in 42 positions. An irregular fan covering a rectangle passes; overlapping triangles, holes and sheared patches fail. On the 128-triangle demo, all six digital A1 slices (3 parts, 2 nozzle sizes) succeeded without slicer warnings. It does not imply the inlays fit a physical print or work on curved surfaces.
