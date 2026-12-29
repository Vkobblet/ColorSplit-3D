# Next steps

- Measure the pinned Kenney CC0 deer group 4 +Y at a 0.40 mm gap using eight bands. Run `python -m colorsplit inspect ../colorsplit-verification/mipmap-linear-face-uv/strict-deer/inputs/fresh__animal-deer.glb --size 65 --repair-pitch 0.85 --joint 1 4 --joint-gap 0.40 --joint-bands 8 --joint-direction=+Y`. Compare removed volume, travel and swept and seated intersection with the 0.15 mm and 0.25 mm results, or record the refusal. Restore a missing fixture with `python -m benchmarks.run --filter animal-deer --strict-only --size 65 --timeout 80 --output ../colorsplit-verification/mipmap-linear-face-uv/strict-deer --download`.
- Cow group 1 has no single solid at 0.85 or 0.55 mm voxel pitch. At 1 mm the four-edge rims 20 and 22 have 0/36 samples inside the 396-face host, and their farthest sampled points are 7.465768 mm away. Rims 24 and 34 have 7/13 cap triangles certified at the same offset. Resume with separately verified support.
- Deer anchors 526 and 536 do not reach the 554-face host within the 1 mm sweep bound. Their exterior witnesses are 2.985337 mm from the host surface and enter at 3.587929 mm along the cap axis. Resume only with a separately validated supporting host or reconstruction.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
