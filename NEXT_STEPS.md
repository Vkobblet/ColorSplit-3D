# Next steps

- Reproduce two exact T-junctions sharing a coarse triangle. Start from trimesh.creation.box([24,24,24]), pick face 0, and subdivide the two neighboring faces along the first and second sides of face 0 at their edge midpoints. The resulting six boundary edges meet at a degree-four vertex. Explore pairing only fully collinear opposite chains and retriangulating both sides of the same coarse triangle without moving vertices. Keep ambiguous branches, noncollinear openings and the incomplete CC0 penguin torso as refusals.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
