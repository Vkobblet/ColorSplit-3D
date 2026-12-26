# Next steps

- Replay the two-material BoxTextured repaint with one explicit NEAREST/LINEAR sampler and one CLAMP_TO_EDGE sampler with NEAREST minification and omitted magnification. Check whether the global mandatory bilinear proof can also certify the latter material after bounded wrap mapping. Keep an absent-minification material and failed wrap proof as controls. Run python -m pytest -q tests/test_gltf_base_color_filter.py -k "linear_clamp or same_image_other_sampler".
- Deer anchors 526 and 536 do not reach the 554-face host within the 1 mm sweep bound. Their exterior witnesses are 2.985337 mm from the host surface and enter at 3.587929 mm along the cap axis. Resume only with a separately validated supporting host or reconstruction.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
