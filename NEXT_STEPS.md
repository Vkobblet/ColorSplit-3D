# Next steps

- Test explicit linear magnification on fixed authored face UVs using the existing bilinear neighborhood proof at each point. Preserve refusal when a fixed point mixes unlike visible texels and when any corner moves. Start from the synthetic atlas in `test_mipmapped_glb_nearest_magnification_on_fixed_face_uv` and compare exact centers, uniform off-center neighborhoods and an off-center color boundary. Keep the pinned original crab as a refusal control.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
