# Experimental flat-top polygon inlays

This opt-in path does not solve general 3D color separation. It converts an already colored flat top into separate constant-depth pockets and inserts. It retains the source XY footprint; it does not scale or repair the source automatically. Allow 1–12 flat color islands, each a simple polygon without holes, resting on one closed source solid. Colors confined to one flat top are required. The alpha default remains the two-color axial split.

```sh
python -m pip install '.[inlays]'
python benchmarks/run_polygon_inlays.py polygon-source.ply
python -m colorsplit split polygon-source.ply --allow-polygon --inlay-depth 2 --gap 0.25 --nozzle 0.4 -o polygon.zip
```

The optional Shapely dependency requires version 2.1 or later for constrained triangulation. Top face triangles must cover the color polygon without holes, overlaps or disconnected area. The experiment rejects corners/notches below 35° and uses erosion followed by restoration to reject a narrow tip, neck or branch. The conservative feature floor is max(4 × nozzle diameter, 1.5 mm). Offset footprints must remain simple and preserve the requested minimum side clearance.

An expanded envelope must be filled with the original solid both beside and immediately below the entire pocket. Different pockets require enough material between them. The finished part must be one closed base; each insert must independently be one closed volume. The continuous vertical insertion check verifies that a widened constant-section path has no base volume above the pocket floor (within numerical tolerance); also checks 21 sampled positions per insert. No interference at tested positions does not establish physical clearance, strength, retention, surface smoothness or adhesion.

The output includes one STL per part, an inspection-only assembled 3MF and a JSON report. Place each STL in a separate single-color job. Run a physical fit experiment on the same printer, material and slicer profile before relying on the result.

## Synthetic L and triangle control

The 40 × 24 × 5 mm control contains an L and a 45° triangular inset. Geometry produced three closed parts with 0.25 mm certified minimum side gap, 2 mm depth and one independent +Z placement path per insert. The default rectangular path correctly rejects the model. The same geometry tests also reject a patch touching the base edge, an unsupported shallow base, an acute triangle, a narrow branch and a donut-shaped color region.

The three STLs were separately sliced in Bambu Studio 02.09.02.65 CLI, Bambu Lab A1, Generic PLA, 0.4 mm nozzle and 0.20 mm standard process. Results: one filament and zero filament changes in each job, 25/10/10 layers by G-code, estimated 3.26/0.23/0.21 g (base/triangle/L). This was not a printer run, not an interactive GUI preview, and did not verify importing the assembled 3MF as a print job.
