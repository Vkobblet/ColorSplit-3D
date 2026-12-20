# Next steps

- Reproduce one CLAMP_TO_EDGE primitive with disjoint UV islands in an exterior edge plateau and in the interior. Use U corners (-0.04, 0.02, -0.04) on one triangle and (0.19, 0.29, 0.19) on another with an 8-wide varying atlas. Each passes individually and the primitive-wide proof refuses the pair. Check the affine or constant map per triangle, including a shared vertex exactly at the first texel center. Keep a single triangle crossing the clamped center as a refusal control.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
