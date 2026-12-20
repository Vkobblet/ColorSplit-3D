# Next steps

- Trace the remaining two first-hit deviations on the SHA-pinned CC0 penguin after voxel fill at 65 mm and 0.85 mm pitch. Replay _sample(source, 2000, 289) and _closest; the original 18 visible witnesses use the 26 axis/diagonal directions and both face normals. The remaining witnesses are source faces 196 and 165 in two 38-face components, at approximately (-3.154,-8.606,44.286) and (-3.345,-9.078,44.399) mm. Their deviations are 2.0534 and 1.7920 mm and both fall inside the repaired volume. Isolate the attachment boundary and compare a bounded local repair to the 0.55 mm diagnostic. The finer diagnostic fits these fixed witnesses but still yields 3.7801 mm global reverse p95. Keep the original mipmapped texture refusal and the 1.5 mm limit.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
