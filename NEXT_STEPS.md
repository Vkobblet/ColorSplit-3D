# Next steps

- Reproduce a MIRRORED_REPEAT primitive with disjoint UV islands in different signed tiles. Use one triangle at U=(0.19, 0.29, 0.19) and another at U=(1.81, 1.71, 1.81), with the same V coordinates and separate vertex indices. Both triangles pass independently; the current primitive-wide test refuses them together. Compare per-island affine mapping against the two independent proofs. Keep triangles crossing a tile boundary and incompatible shared UV vertices as refusal controls.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
