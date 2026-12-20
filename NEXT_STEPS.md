# Next steps

- Inspect filter-dependent color on the checksum-pinned CC0 penguin. Reproduce with `python benchmarks/run.py --output /tmp/colorsplit-penguin-strict --filter fresh__animal-penguin --strict-only --download`. Compare adjacent texels used by level-zero bilinear sampling against nearest on the same UVs. Use a two-color synthetic control before choosing any varying-texture support. Keep the original atlas and the nearest-only geometry diagnostic separate.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
