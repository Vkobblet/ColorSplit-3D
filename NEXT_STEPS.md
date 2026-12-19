# Next steps

- Compare the three larger planar loops of the nearest-only crab against faces of other open components. Load `$(cat /tmp/colorsplit-crab-last-run)/crab-nearest-diagnostic.glb`, normalize to 65 mm, weld and split with `only_watertight=False, repair=False`. After the two 32-face pieces, inspect the loops with 15, 15 and 16 edges. None of their vertices lie inside a closed component, so test for matching edges and opposite normals before proposing any closure. Keep the open-recess, exposed-cap and 1.5 mm shape controls.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
