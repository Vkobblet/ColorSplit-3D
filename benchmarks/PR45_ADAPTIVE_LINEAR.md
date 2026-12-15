# PR #45 QA: adaptive bilinear bounds on a clipped texture cell

Follow-up to [the whole-fixture linear audit](PR45_LINEAR_CELLS.md) and
[issue #44](https://github.com/Vkobblet/ColorSplit-3D/issues/44). A coarse
rectangle can overstate color error because its worst per-channel extrema
may not occur at the same point. Instead of equating an over-bound with
a mismatch, refine only those convex patches whose upper bound exceeds 24.

The helper operates on **one already-clipped patch**, not a whole GLB or
3MF. It splits the widest UV dimension of that patch in two. Clip positions,
intersection weights and area checks are rational; child area must equal
parent area before traversal continues. The upper bound covers all leaves;
a witness comes from inside a patch. An unresolved depth limit or an
incomplete node budget returns unverified. Default experiment limits:
depth 8 and 1,023 visits **per patch** (not a proposed aggregate model
budget). The existing PR #45 guard and beta are unchanged.

| Generated control | Coarse bound | Adaptive decision |
|---|---:|---|
| Opposing channels, rank-one UV | 31.11 | Bounded at 22.80, 7 nodes |
| Opposing channels, rank-two UV | 31.37 | Bounded at 23.15, 11 nodes |
| Narrow interior mismatch | 48.00, no witness | Red byte 126 vs 100 at UV (0.58333, 0.58333), lower bound 26, 2 nodes |
| Clean uniform patch | 0.00 | No subdivision |
| Rank-two with budgets 0 / 1 / 10 / 11 | n/a | Unverified / unverified / unverified / bounded |
| Rank-two with depth 1 | n/a | Unverified, best remaining upper bound 25.38 |

On 64 deterministic varying rank-two patches, coarse bounds left all 64
unverified; refinement bounded all 64. Visits rose from 64 to 352.
Median times (3 repeats per mode, two complete runs) went from 0.028–0.035 s
to 0.128–0.213 s. This cost test is only per-cell synthetic work, not an
estimate for a real model. The fixed-seed, 32-patch rank-two holdout
yielded 28 bounded and four witnessed failures. Separate vectorized dense
checks (33,153 points per triangle) found exactly four above-threshold
triangles and independently reproduced all four witness RGBs. Dense scans
are comparison evidence, not the proof. Two runs had identical decisions
and visit counts, excluding stopwatch fields.

Run with the repo benchmark dependencies:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python benchmarks/audit_adaptive_linear.py \
  --out /new/path/result.json
```

Next test: join the helper with clipped face-region enumeration behind a
single model-wide budget. Use genuinely near-threshold controls on a
closed GLB and keep robust loss, uncertainty at a printed seam, and
unsupported filter states separate. Do not infer slicing, physical
results, or a release feature from this QA harness.
