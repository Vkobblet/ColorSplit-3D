# Next steps

- Refine print-scale color bounds on the pinned round shield, the strongest candidate in the 18-model group. Run `python -m benchmarks.mip_bounds ../colorsplit-verification/release-baseline/strict-corpus/inputs/mini-dungeon__shield-round.glb --size 65 --footprint 0.2 --footprint 0.4`. Use the shield as a color-only control: voxel repair exceeded the shape limit at both measured pitches. Subdivide its unresolved UV triangles and compare the bounds against a palette and cut. Keep the atlas-crossing negative control and require a separately shape-qualified model for the end-to-end exporter.
- Cow group 1 has no single solid at 0.85 or 0.55 mm voxel pitch. At 1 mm the four-edge rims 20 and 22 have 0/36 samples inside the 396-face host, and their farthest sampled points are 7.465768 mm away. Rims 24 and 34 have 7/13 cap triangles certified at the same offset. Resume with separately verified support.
- Deer anchors 526 and 536 do not reach the 554-face host within the 1 mm sweep bound. Their exterior witnesses are 2.985337 mm from the host surface and enter at 3.587929 mm along the cap axis. Resume only with a separately validated supporting host or reconstruction.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
