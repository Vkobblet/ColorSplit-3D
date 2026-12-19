# Next steps

- Extend the independent `benchmarks/verify_exports.py` audit to reopen indexed `print/*.3mf` parts. Use `test_microscopic_channel_goes_to_indexed_3mf_after_stl_creates_overbooked_edges` in `tests/test_export_roundtrip.py` to build a mixed-format bundle, then call `audit(bundle)` to reproduce its two-STL-only error. Keep the geometry, volume and overlap checks and add a negative control with invalid indexed geometry.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
