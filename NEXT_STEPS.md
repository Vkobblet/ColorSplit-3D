# Next steps

- Diagnose the CC0 crab's repair error using the local nearest-only copy. Reproduce with `python -m colorsplit split "$(cat /tmp/colorsplit-crab-last-run)/crab-nearest-diagnostic.glb" --repair -o /tmp/colorsplit-crab-repair-probe.zip`. Use the existing `_prepared`, `_sample` and `_closest` helpers to split the sampled error into its two directions and locate the largest deviations. Keep the shape threshold and identify whether the error comes from visible shape loss, internal faces or new exterior surface before changing repair.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
