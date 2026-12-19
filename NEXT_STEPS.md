# Next steps

- Run the same uniform-atlas BoxTextured control in OrcaSlicer if available. Follow the [repaint and Bambu A1 baseline](benchmarks/README.md#digital-a1-check-19-december-2026). Start with `python benchmarks/boxtextured_control.py BoxTextured.glb /tmp/boxtextured-orca.glb --uniform-atlas --wrap clamp --wide-uv` and `python -m colorsplit split /tmp/boxtextured-orca.glb -o /tmp/boxtextured-orca.zip`. Compare per-STL layer counts and support, then compare import and placement for the assembly 3MF. Record any slicer access blocker and continue with the held-out corpus if needed.

- Start from the latest verified Bro branch or stacked PR. See DEVELOPMENT_STATE.json for the 3MF precision result and DEVELOPMENT_STATE.md for the alpha benchmark history.
- Use the existing SHA-pinned benchmark manifest and any authorized local character models to expand the held-out cases. Report geometry, color sampling, slicer results and physical assembly separately.
- Reuse the four experiments in docs/UPSTREAM_COMPARISON.md when evaluating new color or geometry approaches.

- Issue #24: compare the measured two-inlay selector against the former area-ranked selector on identical licensed fixtures. Keep refusals in the denominator of model-level results.
