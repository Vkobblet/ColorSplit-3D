# Next steps

- Inspect the three open welded components of the nearest-only crab before attempting a new repair. Load the copy at `$(cat /tmp/colorsplit-crab-last-run)/crab-nearest-diagnostic.glb`, normalize to 65 mm and use the weld and face-cleanup steps at the start of `_prepared`. Split with `only_watertight=False` and count boundary edges and loops for each open component. Test any proposed closure on both a known repairable gap and a visible recess. Keep the 1.5 mm shape limit and verify the visible source samples as well as both directional metrics.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
