# Next steps

- Inspect the coincident portions of the 20- and 52-face open torso boundaries on the pinned CC0 penguin at 65 mm. Project each boundary vertex onto the opposite boundary segments after the existing weld. At 0.01 mm, 14/18 and 12/14 vertices match; three 20-face rim vertices hit the interior of an opposite edge. The unmatched vertices are 4.0464 mm and 3.4388 mm away, respectively. Construct a synthetic one-to-many seam with opposite winding and complete collinear coverage, then verify a bounded conforming split and weld. Keep partial coverage and unmatched gaps as refusals. Do not close the real torso boundary solely from the coincident subset.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
