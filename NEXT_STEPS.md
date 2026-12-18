# Next steps

- Verify image buffer views backed by external glTF buffers with valid and corrupt base-color fixtures.
- Test independently transformed color primitives on one shell with an off-grid seam and verify reopened assembly placement.
- Bound missed intra-triangle paint by clipping supported UV footprints to texels; benchmark against off-probe islands and mixed sampler modes.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Compare how Bambu Studio and OrcaSlicer place the same verified assembly. Record slicer placement and physical fit separately.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
