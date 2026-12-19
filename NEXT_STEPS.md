# Next steps

- Test the nearest-only crab's 16-edge interface on a geometry-only control. Load `$(cat /tmp/colorsplit-crab-last-run)/crab-nearest-diagnostic.glb`, normalize to 65 mm and use the weld and split with `only_watertight=False, repair=False`. The 16-edge loop on the 14-face component has 32/32 perimeter samples inside the 92-face body after moving 1 mm along +Y. Verify containment of a complete candidate cap and the swept side faces before considering a local attachment. Include a partial-contact and a visible-recess control. Keep both directed shape measurements and the 1.5 mm limit.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
