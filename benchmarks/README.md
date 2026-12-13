# ColorSplit-3D benchmark

This is a fixed-SHA **software benchmark**, not a print or physical joint-fit test. It uses 50 legally accessible public meshes and three code-generated calibration controls. It does not contain Valve Deadlock or Funko-branded mesh files; the public models are unbranded analogs, not claims about those products.

| Partition | Count | Purpose |
| --- | ---: | --- |
| `known-night-trio` | 3 | Known regression inputs: Kenney cat, orc and female-A. Do not treat as new samples. |
| `prior-corpus` | 21 | Additional already selected public models; not a fresh holdout. |
| `fresh-public` | 6 | New Kenney cube pets selected before recording scores; different hashes, same asset family, not a population-wide holdout. |
| `materials-holdout` | 8 | Pinned Khronos assets chosen for skinning, varied textures, materials, and multi-shell topology. |
| `objects-holdout` | 5 | Textured and transmissive Khronos objects. |
| `structure-holdout` | 7 | Khronos animation, alpha and sampler validation assets. |
| `synthetic-controls` | 3 | Known geometry: clean two-color seam, disconnected three-color boxes, 0.2 mm color band at output scale. |

Source attribution and SHA-256 commitments are in `inputs.csv`. The original 30 sources include Kenney (CC0), Khronos ToyCar (CC0), CesiumMan (CC BY 4.0, logos excluded), RobotExpressive (CC0), and Seed-san (VRM Public License 1.0; VirtualCast, Inc., attribution required). The runner uses Seed-san’s byte-identical binary glTF container under a local `.glb` alias; it does not claim full VRM/MToon rendering support. The three original hand-built controls are reproducible through `controls.py`.
The eight additional Khronos inputs retain per-asset license and credit in the manifest. See the [materials holdout baseline](INLAY_COMPARISON.md#khronos-materials-holdout) for scoped results. See also the [object holdout](OBJECT_HOLDOUT.md) and [structure holdout](STRUCTURE_HOLDOUT.md).

Install the project first, then from its root:

```sh
python benchmarks/run.py --output /tmp/colorsplit-benchmark --download --jobs 2
```

With a cached corpus, use `--input-root /path/to/corpus` (repeatable); the public asset bytes are SHA-verified before each use. The tool will only download missing public inputs when `--download` is enabled. A moved or changed source is reported rather than silently substituted. Archive and process evidence go to the requested output directory, not this repository. Strict accepts at the CLI default threshold; rows refused in strict get a distinct optional repair/low-score pass with `--allow-loss --repair` (unless `--strict-only`). Those are separate configurations, not additional models or strict successes. Default target size is 65 mm and palette cap is 2. `--filter` intentionally creates an incomplete run.

Optional real Bambu Studio slicing:

```sh
python benchmarks/run.py --output /tmp/colorsplit-benchmark --download --jobs 2 \
  --bambu /path/to/BambuStudio/AppRun /path/to/a1-presets --bambu-limit 3
```

The supplied A1 preset directory must contain `machine.json`, `process.json`, and `filament.json` for a 0.4 mm nozzle. The runner sends each chosen exported STL as its own monochrome job and enables support in the process settings. It archives the CLI log and result JSON and records the generated G-code SHA, but does not publish G-code or transmit any job to a printer. An export counts only if the CLI exit is zero, the ZIP validates, it includes exactly one report JSON and exactly two verified print members (STL or individually indexed 3MF). The optional slice harness handles STL only. Slicing success additionally requires a successful CLI exit and real G-code; support warnings remain. Neither proves precision, adhesion, assembly or suitability for physical printing.

`results.json` includes raw tool reports, aggregate counts per partition/configuration and a Bambu sample if requested. `results.csv` is the flattened view. The runner captures wall time, source triangle count when parsable, report color score, best candidate score where available, model output entries and best-effort peak memory (GNU time or polling Linux `VmHWM` so brief spikes may be missed). Color score is the engine’s stated digital metric; do not present it as human color judgment or shade fidelity. Blank values mean that metric was not computed, not zero. A refusal is a useful outcome on dirty geometry and is not counted as success.

Optional post-export audit (loads output geometry again instead of trusting the engine's success report):

```sh
python benchmarks/verify_exports.py /tmp/colorsplit-benchmark
```

The audit checks watertightness, positive volume and one shell per STL (including fit coupons), the 3MF assembly palette and units, and recalculates overlap volume on the reimported 3MF objects. It compares assembly and individual STL volumes. Individual STL files are laid flat independently, so use the 3MF only to check assembled alignment. The result is `roundtrip-audit.json`. This is not a measurement of fit on a physical printer.

Optional PDF output needs ReportLab and DejaVu Sans TTFs at the conventional Linux path:

```sh
python benchmarks/make_report.py /tmp/colorsplit-benchmark/results.json /tmp/benchmark-ru.pdf
```
