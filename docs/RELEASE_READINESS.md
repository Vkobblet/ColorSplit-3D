# Release readiness

The 1.0 target is a locally run, open-source tool that produces separate single-color solids with a verified assembly path. The current supported export is a two-color axial split. The multicolor selection and pocket tools report experimental digital evidence. The latest published version is [v0.5.0-beta.1](https://github.com/Vkobblet/ColorSplit-3D/releases/tag/v0.5.0-beta.1).

## Repository audit

The review starts at `8cdf01740eec5a3a0ecf47ce4f243700cbc79194` ([PR #210](https://github.com/Vkobblet/ColorSplit-3D/pull/210), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52766773568)). That snapshot is 204 commits ahead of `origin/main` at `3aa9de8` and 178 commits ahead of the published beta. Review the existing PR stack and integration order before selecting a release source. Older PRs #2, #4, #6, #25, #40 and #41 target main and need reconciliation with the verified stack.

| Area | Evidence on the audited stack | Remaining work |
| --- | --- | --- |
| Import and color | `io.py`, `gltf_uv.py` and `texture_samples.py` load supported geometry and validate bounded texture cases with regression controls. | Expand licensed texture/alpha controls for issues #32, #34, #37 and #44; report per-region retention and refusals. |
| Geometry and assembly | `engine.py` verifies the axial split. `body_audit.py`, `clearance_pocket.py` and the inlay/assembly modules expose separate checks of component repair, clearance and extraction. | Qualify general multicolor export against the fixed holdout in #24 and cover oblique seams and thin features in #29 and #33. Digital checks need separate physical fit measurements. |
| Export | `export.py` reopens STL and indexed 3MF and checks assembled placement. The independent audit now checks assigned colors and geometry from the resulting files. | Confirm color mapping, orientation, support and layer results in each target slicer. Keep print files and the assembly reference distinct in #30. |
| Performance and desktop | CLI timing and peak-memory collection exist in the benchmark runner. The Qt desktop moves model operations to a worker and previews source and parts. | Profile slow and refused models, reproduce resource spikes, and add cancellation/progress at safe operation boundaries. Review viewport performance and complete English/Russian UI coverage. |
| Packaging | Hosted Windows runs exercise a portable executable and Qt offscreen. The development ZIP now requires a successful independent audit at both required design-nozzle settings, with a ZIP checksum and source revision. | Artifact dependencies are resolved from ranges. Pin a reviewed release environment, verify dependency notices and Qt redistribution requirements, and qualify an installer and portable ZIP on clean Windows 11 and Windows 10 systems. |

## Current texture blocker

All 18 pinned LINEAR_MIPMAP_LINEAR inputs with omitted magnification use one opaque base-color atlas, one material and no COLOR_0. In the coarsest 1x1 mip level the same material samples one color everywhere, so exact preservation of distinct fine-level colors across every level is impossible for these inputs. The strict default still requires a proof. A print-scale reference needs its own filter bounds and geometry controls before it can qualify additional inputs.

The first [print-scale diagnostic](../benchmarks/README.md#print-scale-atlas-bounds) measured 16 of the 18 inputs and left both skinned models outside its static reference. The first shield palette probe certifies 53.19% and excludes 45.95% at a candidate axial cut. The potion's first axial palette certifies 52.54% at both footprints, and its repaired island retains unresolved surface area. Palette feasibility and shape qualification still need independent evidence.

The native cat's tested four-color palette covers 99.4% at the 0.4 mm reference when swatches can vary within a source node. One swatch per node cannot exceed 70.20% with this palette. An exploratory seven-solid allocation meets sampled shape and has a continuously clear first step for group 4, using a +X pocket at 0.25 mm clearance. An isolated three-color rear-leg trial certifies 95.35% at both footprints and its 0.65 mm sole can be sliced digitally. The best tested body inset reaches 90.52% at 0.4 mm and remains below the 95% target. Assigning swatches per source face reaches 95.16% before solid repartition. The 0.25 mm eye clearance trial gives four closed solids after isolating detached fragments that are separated from the source surface. The isolated cat body has seven closed pieces and verified +Z sweeps for five inserts after the dark pockets are widened. Subdivided source attribution confirms 90.90% at 0.4 mm after cutting the isolated body in the five-level trial. A flat gap between the gray sections fails the shape criterion. The isolated internal key preserves the external seam and passes sampled shape. The full-cat integration trials have reverse shape errors concentrated around the leg cuts. The facial insert sweep leaves detached fragments. Fitting the four leg planes separately and cutting the gray sections by the resulting legs yields 13 closed solids with no measured seated overlap in one trial. Its body p95 is 1.4793/3.0187 mm and exceeds the 1.5 mm gate. The five small inserts have unobstructed 0.10 mm sweeps in that trial. Retaining the signs of coincident contact crossings resolves the earlier parity disagreement. Oriented winding places all 86 mixed and 94 baseline above-limit source-to-assembly samples inside the respective unions. Both body shape gates still apply. A 1.5 mm radius, 1.0 mm protrusion key retains 13 closed solids and clears two dense reverse samples, while its standard reverse p95 of 1.7131 mm still exceeds 1.5 mm. Four smaller pin variants pass dense reverse sampling and still fail the standard reverse check. At a 1.0 mm radius and protrusion, 95.0792% of reverse surface area is certified within 1.5 mm and 0.5436% remains unresolved after refining the largest remaining patches. On the same fixed reconstruction, the standard sampled reverse check still refuses at 1.6929 mm. The four leg interfaces account for 57 of 65 standard reverse outliers. Eleven local group-7 stock transfers preserved closure and the checked paths. None met the shape limit on both the leg and the body. The full extraction sequence, full-body color and sole mounting remain open. The CLI extraction audit supports up to six solids.

## Order of work

1. **Verify outputs.** Run the hash-pinned corpus and independent round-trip audit on the proposed integration revision. Keep import failures, timeouts and refusals in the denominator. Preserve the file-level findings for each mode.
2. **Qualify print preparation.** Use the same emitted files and versioned profiles for Bambu Studio, OrcaSlicer and PrusaSlicer, with separate 0.2 and 0.4 mm profiles. Record thin features, missing components and slicer warnings. Print the coupon and test the actual A1 assembly separately when a printer is available.
3. **Expand safe acceptance.** Improve one documented failure class at a time. Compare matched inputs, scale and settings for Meshcast, Audja and Meshy when authorized access exists, tracking unavailable trials explicitly. Reuse the four component studies in [Upstream experiments](UPSTREAM_COMPARISON.md) for the behaviors they measured.
4. **Reduce wait and failure recovery.** Use wall time and peak RAM on the same fixtures, then verify cancellation and progress with real desktop jobs. Finish bilingual user-facing strings and controls.
5. **Qualify distribution.** Review integration, freeze and inventory dependencies, verify release builds twice, and test fresh install, launch, import, export and uninstall on clean systems. Publish only after the stable criteria and maintainer authorization are recorded.

Previously recorded Bambu Studio and OrcaSlicer digital results used a matched BoxTextured bundle. They cover one positive control and do not qualify PrusaSlicer, physical printing, or general color mapping. See the [benchmark evidence](../benchmarks/README.md#digital-a1-check-19-december-2026).

## Development build notes

Download the workflow artifact, then verify the inner portable ZIP using the adjacent checksum. In PowerShell:

```powershell
$expected = (Get-Content .\ColorSplit-3D-win-x64.zip.sha256).Split(' ')[0]
$actual = (Get-FileHash .\ColorSplit-3D-win-x64.zip -Algorithm SHA256).Hash
if ($actual -ne $expected) { throw 'ZIP checksum mismatch' }
```

Check `SOURCE-COMMIT.txt` against the workflow run. Extract the entire ZIP into a folder, launch `ColorSplit-3D.exe`, open the source model, analyze it and save to a new ZIP path. Inspect the result's `report.json`. Use the separate files under `print/` for slicer jobs and the assembly 3MF as a reference. Use the coupon with the same profile and material before printing a model.

For a reproducible issue report, include the commit or artifact checksum, Windows edition or Linux distribution, input format, exact settings, refusal or error, and slicer version and profile if applicable. Attach a redistributable minimal example or a synthetic equivalent. [Report an issue](https://github.com/Vkobblet/ColorSplit-3D/issues/new).
