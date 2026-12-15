# PR #42: can the two texture scans share work?

This QA experiment profiles the pinned PR #42 iterator without changing how it
clips footprints, assigns RGB, searches cut planes, or checks an export. The
subprocess runs the existing CLI. The replay variant saves only a fully
exhausted boundary-search stream for the same in-process model and source
objects, and yields its unmodified records in the original order to the final
audit. A partial scan, native budget refusal, or replay-buffer overflow cannot
seed reuse. In those cases the final audit uses the original iterator. The
replay cap is 8 MiB of estimated retained object bytes, not a process memory
limit; a 32 KiB cap deliberately exercises fallback.

## What was measured

Both modes are instrumented. Each invocation is a fresh Linux Python process
with two BLAS/OpenMP threads. On the repeated cases, order alternates by
replicate. Wall p50 and observed worst aren't production latency guarantees:
this is a small QA matrix on a shared compute environment. Every accepted
pair must yield identical print and fitting STL payloads, embedded 3MF
contents, assembly SVG and instructions, excluding ZIP metadata and
diagnostic report. Every pair must match status, reason, score, and the
original texture report, including the witness and count when present.

- Clean 32 px explicit-nearest/repeat synthetic: both original stages
  exhaust all 6,080 footprints. The second stage can replay.
- Marked 64 px synthetic: both original stages exit early at footprint
  11,366 after finding the yellow texel (14,52). No replay and no ZIP.
- Raw [Kenney cat](https://kenney.nl/assets/cube-pets) (CC0): fails the
  single-volume gate before either texture scan. Attribution and exact
  checksum are in [the manifest](inputs.csv).
- [Khronos BoxTextured](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/BoxTextured/README.md)
  (Cesium, CC BY 4.0; logo separately marked): welds as a single solid but
  exits texture-plane discovery after one footprint and fails the global
  color threshold before final texture auditing. Its sampler uses linear
  magnification (9729) and mipmapping (9986), so it is **not** a validated
  nearest/repeat input. No GLB, texture, or logo is redistributed.

## Results

| Input | Baseline wall p50 / worst | Replay mode p50 / worst | Replay result |
|---|---:|---:|---|
| Clean 32 px (3 each) | 5.359 / 7.948 s | 3.595 / 3.967 s | Three hits; same 9 payloads |
| Marked 64 px (3 each) | 7.340 / 7.560 s | 6.775 / 7.955 s | No hits; identical refusal and witness |
| Clean 64 px (1 each) | 12.417 / 12.417 s | 14.422 / 14.422 s | 8 MiB overflow; both rerun 21,840 footprints; same 9 payloads |
| Clean 32 px, 32 KiB cap (1 each) | 5.833 / 5.833 s | 7.059 / 7.059 s | Forced overflow; same 9 payloads |

The 32 px hit saved 1.76 s in end-to-end p50 and increased maximum RSS from
92.1 to 95.3 MiB. The saved stream was estimated at 3.50 MiB. For the marked
64 px input, maximum RSS increased from 91.1 to 95.5 MiB even without a hit:
collecting an ultimately incomplete buffer costs memory. The small wall-time
differences in no-hit rows are not general speedup estimates. The larger clean
control demonstrates a real cap miss under the normal configuration, not just
under the deliberate 32 KiB cap. Real-model rows provided no cacheable scan.

## Reproduction

Use an unmodified PR #42 checkout at
`2fa71f405bcfc213de0d4e01d859d5eb378e8852` and the same installed Python
dependencies across processes:

```sh
PYTHONPATH=/path/to/pr42/src OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 \
  python benchmarks/audit_pr42_scan_reuse.py --new /path/to/pr42 \
  --work /tmp/pr42-scan-reuse-NEW --wide --cat /path/to/cube-pets__animal-cat.glb \
  --filter-scope /path/to/structure-holdout__BoxTextured.glb
```

The work directory must not exist. See [the JSON data](pr42_scan_reuse_results.json)
for source fingerprints, stage times, counts and RSS. This is separate from the
released beta. No Windows UI, slicing, printing or fit test was run.

**Recommendation:** don't integrate raw retention as the default. Consider
bounded per-face/color extrema only after checking that they reduce memory and
preserve the geometric cut-side predicate, budget fallbacks, and valid evidence.
Do not make an early refusal more expensive merely to gather a reusable scan.
