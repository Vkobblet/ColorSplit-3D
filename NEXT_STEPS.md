# Next steps

- Map the above-1.5 mm source witnesses at cat leg pockets 2 and 7 to the seated leg faces and pocket walls on the 0.100 mm trial. Test a less conservative sweep envelope with the same minimum clearance or reassign the affected stock. Preserve all seven verified moves and the independent bidirectional 1.5 mm source gate. Recheck the smallest passing candidate at both print footprints.
  ```bash
  probe=../colorsplit-verification/release-baseline
  PYTHONPATH=. .venv/bin/python "$probe/cat-staged-minimum-gap.py" \
    "$probe/strict-corpus/inputs/cube-pets__animal-cat.glb" .45 .7
  ```
- Cow group 1 has no single solid at 0.85 or 0.55 mm voxel pitch. At 1 mm the four-edge rims 20 and 22 have 0/36 samples inside the 396-face host, and their farthest sampled points are 7.465768 mm away. Rims 24 and 34 have 7/13 cap triangles certified at the same offset. Resume with separately verified support.
- Deer anchors 526 and 536 do not reach the 554-face host within the 1 mm sweep bound. Their exterior witnesses are 2.985337 mm from the host surface and enter at 3.587929 mm along the cap axis. Resume only with a separately validated supporting host or reconstruction.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
