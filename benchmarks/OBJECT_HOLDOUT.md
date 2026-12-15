# Five additional textured models

Five extra Khronos objects with documented CC0 or CC BY terms are pinned
in `inputs.csv` (43 public inputs total). This partition expands material
coverage: hand-painted avocado, textured corset, transmissive iridescent
lamp, refractive amber with a scanned interior, and WebP/texture-transform
sofa. Sources and credits are recorded at Khronos revision
[`e124e8d`](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea)
and asset bytes are not vendored. Flight Helmet was excluded: no GLB at
the pinned binary path.

Run the existing entry point from either exact checkout:

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/run.py --filter objects-holdout__ \
  --input-root /path/to/holdout-inputs --output /tmp/objects --timeout 50 --jobs 2
```

At 65 mm, two output colors and default 0.4 mm nozzle, tested
`7f5e0d3c3dcfc8162bcc8700baa0dea28499110f` (beta.1 source) and
`1aabc53a0486ca05e4e681ba1f1e3044af462610` (draft importer). Neither
exported a holdout model. Combined: 17 attempts, 14 controlled refusals,
3 import errors. Repair/loss trials were only run after a strict refusal.

| Model | Strict beta.1 → draft | Main follow-up |
| --- | --- | --- |
| Avocado | Single-solid refusal → same | Repair shape P95 2.1369 mm |
| Corset | Single-solid refusal → same | Repair shape P95 2.9458 mm |
| IridescenceLamp | Single-solid refusal → same | Repair color candidate about 40.7% |
| MosquitoInAmber | Texture-size limit → same | Two embedded 4096² images exceed the current 16,000,000 pixel cap |
| SheenWoodLeatherSofa | Required texture-transform import error → single-solid refusal | Draft repair shape P95 5.6251 mm |

No transparency/iridescence appearance, competitive benchmark, slicing,
physical print, or fit is claimed. See the [per-attempt results](khronos_object_holdout_results.csv).

## Benchmark export bookkeeping

The benchmark now counts the two actual `print/` files verified by the
bundle report, including individually indexed 3MF fallbacks. It no longer
under-counts mixed bundles or treats two indexed parts as an export
failure. Unexpected, duplicate, or missing print members are rejected;
assembly references and coupons do not count as parts. The legacy
STL-only optional slicer harness explicitly records an indexed print
part as not checked rather than renaming it to STL. This is bookkeeping
only, not a change to the application's export format or validation.

Regression tests create real mixed and indexed-only bundle fixtures
through the exporter and test the benchmark's ZIP-reading path.
The same adjusted runner accepted the beta.1 stacked-two positive
control with two STLs, and refused the disconnected-three and thin-layer
negative controls. Those are synthetic controls, not additional
successful public models.
