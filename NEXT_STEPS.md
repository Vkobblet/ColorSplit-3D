# Next steps

- Reproduce a zero-weight bilinear contact before refining borderline support. In the diagonal GLB test use an 8×8 red atlas with blue at (5, 5), and UV corners (0.25, 0.25), (0.875, 0.25), (0.25, 0.875). The triangle touches the closed blue support only at (0.5625, 0.5625), where its weight is zero. Increase both 0.875 endpoints by 2⁻¹² for a positive-weight refusal control. Compare exact clipping in barycentric space, including collapsed point and line UV cases, and bound the cost before accepting contact.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
