# Next steps

- Isolate the remaining CC0 crab failures. The SHA-pinned source (`python benchmarks/run.py --output /tmp/colorsplit-crab-strict --filter fresh__animal-crab --strict-only --download`) refuses a varying texture with minFilter 9987. Use the existing closed-shell `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'constant_texture_sampling or is_reported_at_export'` to bound a conservative mipmapped-color proof before enabling additional inputs. Separately, use the local diagnostic copy with min/mag set to 9728 to investigate `single_volume_required` without attributing its colors to the original.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
