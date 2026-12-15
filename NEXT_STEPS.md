# Next steps

- Cover unreadable external base-color images with a separate decoder regression.
- Next regression: export a closed solid whose off-grid texture seam crosses face interiors, then verify coverage and insertion on the reopened assembly.
- Bound missed intra-triangle paint by clipping supported UV footprints to texels; benchmark against off-probe islands and mixed sampler modes.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Compare how Bambu Studio and OrcaSlicer place the same verified assembly. Record slicer placement and physical fit separately.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
