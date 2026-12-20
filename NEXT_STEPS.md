# Next steps

- Diagnose the outer-surface error on the two 92-triangle closed flippers of the SHA-pinned CC0 penguin. Fetch fresh__animal-penguin.glb through the benchmark manifest if the pinned local file is absent. Normalize load_model(path).mesh to 65 mm, call _prepared with Config(repair=True) at 0.85 mm pitch and replay _sample(source, 2000, 289) with _closest. The current geometry-only reverse p95 is 4.4324 mm, with 369 samples beyond 1.5 mm; the flippers contribute 98. Use first-hit rays to distinguish visible flipper deviations from buried overlap, then isolate one reproducible geometry repair if a visible region is lost. Keep the original mipmapped texture refusal and the 1.5 mm shape limit.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
