# Next steps

- On the SHA-pinned CC0 deer, run the isolated geometry audit at 65 mm with the known eight-component group and anchors 526 and 536. Record which existing closed components could support the two rims before attempting another bounded repair. Keep the 1 mm sweep limit. Run python -m benchmarks.isolated_attachments <deer.glb> --face 0 --face 50 --face 228 --face 241 --face 334 --face 390 --face 483 --face 526 --face 536.
- Deer anchors 526 and 536 do not reach the 554-face host within the 1 mm sweep bound. Their exterior witnesses are 2.985337 mm from the host surface and enter at 3.587929 mm along the cap axis. Resume only with a separately validated supporting host or reconstruction.
- The CC0 penguin torso has an open two-face patch and genuine uncovered rim segments. Keep it as an exact seam refusal. Resume this geometry only with a validated covered interface or a separate bounded surface reconstruction.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
