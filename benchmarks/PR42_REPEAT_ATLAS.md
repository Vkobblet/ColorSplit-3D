# Independent replay of PR #42: small texels and texture cost

Compare exact draft source revisions `be3a8d3` (seven probes) and
`2fa71f4` (positive-area nearest/repeat footprints); read-only detached
worktrees, Linux Python 3.12. This is not a test of a Windows executable
or a public release. The newer draft passed its own Linux suite, 112
tests, and the reported GitHub workflow 49492156231 completed successfully.

The generated solid has 20 triangles, an atlas split into two solid
colors, UVs in both negative and positive repeat tiles, a reversed U
direction relative to face corner order, repeated V, and explicit nearest
filters. The generator selects a yellow texel inside the relevant UV
triangle but outside all seven old probe cells. Unmarked atlas images
have the exact same two colors and face geometry at every resolution.

Reproduce with clean checkouts and a fresh Linux work path:

```sh
python benchmarks/audit_pr42_repeat_atlas.py --old PATH_TO_BE3A8D3 \
  --new PATH_TO_2FA71F4 --work /tmp/pr42-fresh-replay
```

The same CLI uses defaults (65 mm, 0.4 nozzle, 0.25 mm gap and two
colors), fresh subprocesses and a 60-second per-process limit. ZIPs
are checked for integrity if exported. Physical fit, slicing and
Windows responsiveness are not assessed. The benchmark publishes
only code and numeric evidence, not generated GLBs or ZIPs.

[Run data](pr42_repeat_atlas_results.json): the two-color 32, 64 and
96 px controls export intact in both drafts. Predecessor times for
these source fixtures were 4.55, 3.92 and 2.15 s; the new draft took
8.61, 26.21 and 39.17 s. The unchanged 128 and 256 px twins still
export with the predecessor in 2.32 and 2.08 s. The new draft timed
out at 60 s without ZIP in both cases. These are single runs (some
overlapped the existing test suite); exact latency ratios are not
controlled. The 128 px source has only 203,840 candidate bounding
cells, below the 250,000-cell limit per pass, and the 256 px source
exceeds it. The timeout does not establish a product refusal reason.
Successful runs stayed around 90–92 MiB peak process RSS.

The marked 64 px twin reproduces the intended safety improvement.
The predecessor exported at score 1.0; the new draft identifies
texel (14,52), RGB [249,235,50], refuses, and leaves no ZIP despite
the same score. Repeated execution independently confirmed both
decisions and the same SHA-pinned input. The color check should be
kept; throughput can be tested by caching the nearest-repeat footprint
work or coalescing exactly equal texels while retaining the same witnesses
and area coverage. This report does not modify the product branch.
