# Next steps

- Reproduce a varying CLAMP_TO_EDGE atlas whose whole primitive is outside one side of the outer-center interval. In the clamp control, put every U below the first center of the 8-wide image and use an unlike texel in the opposite column. Compare the authored sampler with collapsing that axis to the exact first texel center. Mirror the control at the last center. Include transformed UVs and a refusal case spanning the first center, where per-vertex clamping changes interpolation. Keep textures with a nonrepresentable canonical center separate.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
