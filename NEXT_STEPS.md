# Next steps

- Try a source-guided tapered group-7 allocation instead of enlarging the rectangular clip. Reproduce the x = 7.25 mm and 1.25 mm depth control, then identify source leg faces newly above 1.5 mm in the forward direction. Keep leg material below those faces while transferring the distal patches that moved the body reverse p95 toward its limit. Check both directed p95 values on both parts, closure, seated intersections, the five insert sweeps and the protected group-4 envelope. Keep rejected variants local.
  ```bash
  probe=../colorsplit-verification/release-baseline/cat-allocation-guard
  PYTHONPATH=. .venv/bin/python "$probe/colorsplit-cat-compact-key-leg-transfer-refine.py" \
    "$probe/../strict-corpus/inputs/cube-pets__animal-cat.glb" \
    "$probe/colorsplit-cat-body-face-smoothing.json"
  ```
- Qualify mounting for the cat's 0.65 mm sole. Reproduce the 95.35% isolated color and three-solid trial with `PYTHONPATH=. python ../colorsplit-verification/release-baseline/cat-allocation-guard/colorsplit-cat-sole-probe.py ../colorsplit-verification/release-baseline/strict-corpus/inputs/cube-pets__animal-cat.glb .65`. Preserve the printable sole when introducing a registration and clearance interface. Check its travel against the seated leg and the rest of the assembly.
- Reproduce the cleared group 4 path with `python ../colorsplit-verification/release-baseline/cat-allocation-guard/colorsplit-cat-group4-sequence.py ../colorsplit-verification/release-baseline/strict-corpus/inputs/cube-pets__animal-cat.glb 0.45 0.7`. For the four legs, −Z has no witnessed collision and an uncertified envelope contact with the host. Measure exact face-prism sweeps and a positive gap along −Z, then qualify group 5 and run a full sequence check.
- Cow group 1 has no single solid at 0.85 or 0.55 mm voxel pitch. At 1 mm the four-edge rims 20 and 22 have 0/36 samples inside the 396-face host, and their farthest sampled points are 7.465768 mm away. Rims 24 and 34 have 7/13 cap triangles certified at the same offset. Resume with separately verified support.
- Deer anchors 526 and 536 do not reach the 554-face host within the 1 mm sweep bound. Their exterior witnesses are 2.985337 mm from the host surface and enter at 3.587929 mm along the cap axis. Resume only with a separately validated supporting host or reconstruction.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
