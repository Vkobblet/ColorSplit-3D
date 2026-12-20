# Next steps

- Reproduce the varying atlas refusal for MIRRORED_REPEAT (33648) by changing wrapS in the interior diagonal control. Start with one primitive wholly inside the interior texel-center interval of a single signed mirror tile. Compare repeat-equivalent addressing on even tiles and affine reflection on odd tiles, using an asymmetric atlas and a negative-tile twin. Keep tile-boundary crossings and areas where the addressed texels differ as refusal controls.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
