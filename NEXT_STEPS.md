# Next steps

- Reproduce the remaining wrap refusal on a single-texel axis of a varying 1×8 atlas. Use wrapS=CLAMP_TO_EDGE and then MIRRORED_REPEAT, and move the U corners from below zero to above one while keeping V inside one uniform color band. Compare against U=1/2: every tap maps to the single column regardless of U, while the other axis remains subject to the full audit. Add a paired triangle that reaches an unlike row, and keep multi-column center crossings as refusal controls.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
