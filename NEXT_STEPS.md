# Next steps

- Diagnose the two remaining 15-edge open crab components independently. Use `$(cat /tmp/colorsplit-crab-last-run)/crab-nearest-diagnostic.glb` at 65 mm, weld and split with `repair=False`. Inspect first-hit distances from all rim vertices and edge midpoints toward the neighboring 60-face body, then test both supporting-plane separation and full cap containment within the existing 1 mm bound. If contact remains partial, record that result before moving to the next held-out asset. Keep the visible-recess and partial-contact controls.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
