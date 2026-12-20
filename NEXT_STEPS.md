# Next steps

- Reproduce an otherwise supported varying atlas rejected by the wrap gate: in the diagonal GLB control, set wrapS to CLAMP_TO_EDGE (33071) and leave wrapT as REPEAT. The sampler then refuses despite every U coordinate lying between the first and last texel centers. Compare clamp against the repeat-equivalent interval using the actual transformed UVs and atlas width. Add a near-seam case where wrapping would read an unlike column. Keep genuinely different or unknown address behavior out of the nearest audit.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
