# PR #42: compact completed-scan summaries

[Raw replay](PR42_SCAN_REUSE.md) skipped one scan on a small fixture but
exhausted its 8 MiB buffer on a clean 64 px texture. This independent QA
experiment instead reduces the **unchanged** footprint stream to exact
`(source face, post-factor RGB)` groups. It records the coordinate minima
and maxima on all three axes and one original entering texel at each extreme.
The production split and its boundary search still use the original clipping.

For a noncoplanar face, any footprint of that RGB occupies the low side
precisely when its collective minimum is below `cut - 1e-10`; the high side
is analogous with the maximum. For an exactly coplanar source triangle,
the original normal-sign rule applies. A reported witness is an original
texel of that RGB and reaches the tested side. It may not be the first texel
in the original scan, and the diagnostic footprint count denotes the
completed stream rather than early-exit order when using the summary.

The summary is usable only after the boundary iterator has finished, on
the same objects in the same split. An early separator exit, original work
cap, or 4,096-group summary cap cannot seed reuse. The unchanged native
audit is the fallback. The count cap is not a process memory limit.

## Validation

- 3,888 Python comparisons against the original audit, plus 12 targeted
  `±1e-10` and RGB-distance-24 boundary checks. No binary decision mismatch.
  In 539 comparisons the grouped diagnostic picked a different witness;
  every reported witness was an original footprint on the mismatched side.
- The CLI controls compare status, reason, score, and the exact ZIP payloads
  where exported (four print/fit STLs, 3MF contents, SVG and instructions;
  report metadata excluded). Refusal witnesses match exactly on the marked
  fixtures. On the wrong-side 64 px control, a texel from the **existing red
  palette** lies in the blue region. Boundary discovery scans all 21,840
  footprints, and the compact audit independently finds the red texel
  (14,52) at face 10. The CLI refuses even though its aggregate score is
  100%. The separate third-color yellow fixture aborts discovery early,
  exercises native fallback, and remains refused.
- Both the forced four-group override and a high-entropy 64 px texture
  reaching the normal 4,096-group cap fall back to an unchanged scan. The
  high-entropy atlas uses reproducible small RGB offsets confined to each
  nominal color. Fault-injecting the native texel-budget error after 40
  footprints also preserved both refusals and produced no ZIP. None of these
  partial scans was reused. The evidence is synthetic and does not establish
  support for arbitrary textured models.

## Observed paired CLI runs

| Control | Original wall | QA wall | Outcome |
|---|---:|---:|---|
| extrema-32-accept | 5.529 s | 5.469 s | accepted; 20 groups; exact payloads |
| extrema-64-wrong_side | 14.410 s | 8.803 s | same red witness; 30 groups |
| extrema-64-third | 10.590 s | 10.335 s | same yellow witness; original fallback |
| extrema-32-overflow | 5.926 s | 4.547 s | four-group cap fallback; exact payloads |
| extrema-64-accept | 12.497 s | 9.617 s | accepted; 20 groups; exact payloads |
| extrema-128-accept | 48.659 s | 28.011 s | accepted; 20 groups; exact payloads |
| injected-native-cap | 1.955 s | 2.011 s | injected native budget; refused unchanged |
| extrema-64-entropy | 19.652 s | 13.651 s | 4,096-group cap fallback; exact payloads |

At 128 px, the audit reused 20 groups instead of clipping the 82,560
footprints again. Maximum RSS in that paired run was 92.1 → 92.5 MiB.
The first pass did more work collecting extrema, so small and early-exit
inputs need not gain time. No production recommendation follows without
a repeat matrix on a representative set of supported textured solids.

## Reproduction

Use an unmodified PR #42 checkout at
`2fa71f405bcfc213de0d4e01d859d5eb378e8852` and the same installed Python
dependencies as the matched runs:

```sh
PYTHONPATH=/path/to/pr42/src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 \
  python benchmarks/audit_pr42_extrema.py --new /path/to/pr42 \
  --work /tmp/pr42-extrema-NEW --wide
```

The work directory must not exist. Source GLBs are generated locally.
Results include the full status/checksum comparisons and timing per phase
in [the JSON data](pr42_extrema_results.json). The variants run in fresh
processes; these are single timings on shared compute, not a performance
guarantee. No release, Windows UI, slicing, printing, or fit test is involved.
