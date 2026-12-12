# Independent benchmark and acceptance

The [runner and manifest](benchmarks/README.md) pin model hashes, partitions and licenses. No proprietary geometry or derivatives belong in this repository.

| Evidence | Status and scope |
| --- | --- |
| Historical baseline | 33 inputs, 65 attempted runs: 0/30 public models exported and 1/3 synthetic controls exported. See [historical checkpoint](DEVELOPMENT_STATE.md). |
| Export round-trip | [PR #22](https://github.com/Vkobblet/ColorSplit-3D/pull/22) checks each exported part; this stack is not main. |
| Physical printing / fitting | No verified result. An accepted slice or collision check is not a physical print. |

For [#24](https://github.com/Vkobblet/ColorSplit-3D/issues/24), compare exact before/after SHAs and the same model hashes, units, palette, insert budget, clearance, sample seed/views and thresholds. Report visible agreement as matched comparable samples / comparable source samples; report missing geometry and excluded samples separately. Include per-color counts and palette changes to avoid hiding small regions. The >99% target concerns supported inputs and is not a measured pass rate. Report all attempts and count refusals in end-to-end pass rates.

Log paired volume and sweep/extraction outcomes, wall clock and peak RAM on the same host, and platform/version/profile for each available slicer. Label unavailable or untested cases explicitly.
