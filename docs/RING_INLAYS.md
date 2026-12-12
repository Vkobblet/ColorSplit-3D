# Experimental flat inlays with one opening

```bash
python -m pip install -e ".[inlays]"
python benchmarks/run_polygon_inlays.py ring.ply --ring
python -m colorsplit split ring.ply --allow-hole-inlays -o ring.zip
```

This opt-in extends the flat polygon mode. It permits one fully enclosed hole per color island, for symbols like O or a rectangular frame. Colors on other faces, open meshes, branching/thin strokes, and acute corners still fail. The earlier `--allow-polygon` does not implicitly accept a hole.

The source triangle union preserves the ring. Constrained triangulation/extrusion preserves the opening in the insert and the matching post in the base. Offsets must preserve exactly one hole where applicable: if the gap would erase the post or leave no minimum-width core, the tool refuses. Manifold checks verify the remaining post is full-height and connected via the backing material. The independent enlarged path envelope and 21 sampled positions are checked for each separate insert. No claims about real-world fit or mechanical strength.

The 40 × 24 × 5 mm synthetic source yields a triangle, a rectangular ring and a shared base. The ring preserves its 4 × 8 mm opening. With 0.25 mm side clearance, the central post measures 3.5 × 7.5 mm in plan. Two mm insert depth; approximately 73.5 mm³ of post+attachment envelope was present after cutting. Zero measured intersection in the path checks. A thin-post control is rejected. Actual Bambu Studio 02.09.02.65 A1 CLI sliced all three STLs at 0.2 and 0.4 mm, Generic PLA; no slicer warnings. No printer was used. The production/default path and main are unchanged.
