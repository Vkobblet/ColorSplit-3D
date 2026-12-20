# Next steps

- Investigate the attachment rims of source faces 196 and 165 on the CC0 penguin at 65 mm. For each welded 38-face component, extract the eight oriented boundary edges and triangulate its planar loop using _planar_cap_triangles. Each rim vertex lies inside the coarse reconstructed volume. Compare the full caps and any overlap against a separately verified host before trying a local Boolean repair. Keep a partially exposed cap as a refusal control. Verify visible witnesses and the full 1.5 mm shape cutoff independently, and retain the original mipmap refusal.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
