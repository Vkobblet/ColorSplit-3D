# Next steps

- Compare the nearest-only crab's 16-edge loop with the nearest closed 92-face component. Load `$(cat /tmp/colorsplit-crab-last-run)/crab-nearest-diagnostic.glb`, normalize to 65 mm, weld and split with `only_watertight=False, repair=False`. Reuse `_closest` on the loop vertices and edge midpoints, then compare the nearest face normals and classify points on both sides of the loop plane. Only prototype an attachment if the evidence supports one adjoining surface. The two 15-edge loops have larger separations and stay outside that experiment. Keep both directed shape measurements and the visible-recess control.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
