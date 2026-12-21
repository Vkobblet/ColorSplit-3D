# Next steps

- Inspect the four remaining five-edge deer rims anchored at 228, 334, 377 and 483 for complete matching coverage on other open components. The two 15-edge rims remained incompletely covered after directional sweeps and should stay refused. Start with the SHA-pinned deer from benchmarks/inputs.csv, load geometry only, normalize to 65 mm, and use the minimum welded face index of each connected component as its anchor.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
