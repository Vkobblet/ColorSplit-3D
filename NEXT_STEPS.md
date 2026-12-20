# Next steps

- Use a closed two-color atlas to test which UV neighborhoods can be verified for explicitly non-mipmapped linear filters. Start with `python -m pytest -q tests/test_gltf_base_color_filter.py -k min_filter_on_constant`, then add controls with nonzero UV derivatives and a visible boundary across unlike texels. Keep the original CC0 penguin's mipmapped sampler and the nearest-only geometry diagnostic separate.
- Keep genuinely varying mipmapped UVs opaque to the nearest audit until a filter-aware proof covers them. The SHA-pinned original crab can be reproduced with `python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
