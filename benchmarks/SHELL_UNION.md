# Closed-shell Boolean union preflight

Use the eight SHA-pinned Khronos material holdout files with the importer at
`1aabc53a0486ca05e4e681ba1f1e3044af462610`:

```sh
PYTHONPATH=/path/to/importer-checkout/src python benchmarks/audit_solid_union.py \
  --trial-split /path/to/inputs/materials-holdout__*.glb
```

At 65 mm, the existing solver's strict single-volume gate refused seven of
eight; Fox passed that gate but failed the color threshold. Of the seven,
only BarramundiFish had exclusively positive closed shells. Union of its
three shells produced one positive closed solid. In 4,000 deterministic
surface samples each way, P95 displacement was below 0.000001 mm in both
directions. 21 raw-source samples were more than 0.25 mm from the union
(maximum 0.552 mm); the raw surface includes buried geometry and this is not
a visible-only metric. The in-memory trial kept the existing shape, color,
and assembly gates; the fish reached and still failed the color threshold.
The other six contained open shells; two also exceeded the union trial's
24-shell cap. No open or inward shell was dropped or filled.

The three regression tests cover overlapping positive shells, disjoint
solids, edge-only contact, open shells and an inward cavity boundary.
This is evidence to keep union an experiment, not to enable it by default or
relax the color gate. No production source, originals, splits, slicer jobs
or physically printed parts are included. See
`benchmarks/khronos_shell_union_results.json` for hashes and counts.
