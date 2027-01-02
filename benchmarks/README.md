# ColorSplit-3D benchmark

This is a fixed-SHA **software benchmark**, not a print or physical joint-fit test. It uses 30 legally accessible public meshes and three code-generated calibration controls. It does not contain Valve Deadlock or Funko-branded mesh files; the public models are unbranded analogs, not claims about those products.

| Partition | Count | Purpose |
| --- | ---: | --- |
| `known-night-trio` | 3 | Known regression inputs: Kenney cat, orc and female-A. Do not treat as new samples. |
| `prior-corpus` | 21 | Additional already selected public models; not a fresh holdout. |
| `fresh-public` | 6 | New Kenney cube pets selected before recording scores; different hashes, same asset family, not a population-wide holdout. |
| `synthetic-controls` | 3 | Known geometry: clean two-color seam, disconnected three-color boxes, 0.2 mm color band at output scale. |

Source attribution and SHA-256 commitments are in `inputs.csv`. The 30 sources include Kenney (CC0), Khronos ToyCar (CC0), CesiumMan (CC BY 4.0, logos excluded), RobotExpressive (CC0), and Seed-san (VRM Public License 1.0; VirtualCast, Inc., attribution required). The runner uses Seed-san’s byte-identical binary glTF container under a local `.glb` alias; it does not claim full VRM/MToon rendering support. The three original hand-built controls are reproducible through `controls.py`.

Install the project first, then from its root run `python -m benchmarks.run` or invoke the script directly:

```sh
python benchmarks/run.py --output /tmp/colorsplit-benchmark --download --jobs 2
```

With a cached corpus, use `--input-root /path/to/corpus` (repeatable); the public asset bytes are SHA-verified before each use. The tool will only download missing public inputs when `--download` is enabled. A moved or changed source is reported rather than silently substituted. Archive and process evidence go to the requested output directory, not this repository. Strict accepts at the CLI default threshold; rows refused in strict get a distinct optional repair/low-score pass with `--allow-loss --repair` (unless `--strict-only`). Those are separate configurations, not additional models or strict successes. Default target size is 65 mm and palette cap is 2. `--filter` intentionally creates an incomplete run.

Optional real Bambu Studio slicing:

```sh
python benchmarks/run.py --output /tmp/colorsplit-benchmark --download --jobs 2 \
  --bambu /path/to/BambuStudio/AppRun /path/to/a1-presets --bambu-limit 3
```

The supplied A1 preset directory must contain `machine.json`, `process.json`, and `filament.json` for a 0.4 mm nozzle. The runner slices each chosen STL or indexed 3MF under `print/` as its own job and enables support. An export counts only if the CLI exits successfully, the ZIP validates, and it contains exactly one report JSON and at least one print part. The runner records `part_file` for either format and keeps `stl` for STL jobs. Slice success requires a successful CLI exit, an explicit successful report with one plate and a nonempty G-code file. It records the G-code hash and keeps the slicer report and log. These checks measure digital output. Physical print quality and fit require separate tests.

`results.json` includes raw tool reports, aggregate counts per partition/configuration and a Bambu sample if requested. `results.csv` is the flattened view. The runner captures wall time, source triangle count when parsable, report color score, best candidate score where available, model output entries and best-effort peak memory (GNU time or polling Linux `VmHWM` so brief spikes may be missed). Color score is the engine’s stated digital metric; do not present it as human color judgment or shade fidelity. Blank values mean that metric was not computed, not zero. A refusal is a useful outcome on dirty geometry and is not counted as success.

Optional post-export audit (loads output geometry again instead of trusting the engine's success report):

```sh
python benchmarks/verify_exports.py /tmp/colorsplit-benchmark
python -m benchmarks.verify_exports --bundle /tmp/colorsplit-print.zip
```

The audit reopens both STL and indexed 3MF print parts and matches each filename to its named assembly object. It checks watertightness, positive volume, positive face areas and one shell for parts and fit coupons. It also checks the material assigned to each assembly object, matches indexed print colors to their assembly objects, checks millimeter units, compares volumes, and recalculates assembled overlap. Indexed 3MF checks use the direct named meshes written by ColorSplit. The result is `roundtrip-audit.json`. Use the assembly reference to check alignment and a separate physical test to measure fit.

On the SHA-pinned 65 mm stacked control, PrusaSlicer 2.8.1 on Linux generated 405 and 276 layers for the two STLs at a 0.2 mm nozzle with 0.1 mm layer height, and 202 and 138 layers at a 0.4 mm nozzle with 0.2 mm layer height. It recognized both manifold objects in each assembly 3MF. The run used generic settings and provides digital compatibility evidence for this control.

### Conform a coplanar color overlay

Install Shapely 2.1 in the benchmark environment to triangulate color boundaries on a closed host.

```sh
python -m benchmarks.conforming_overlay overlay.npz conformed.npz
```

The input holds `host_vertices`, `host_faces`, `triangles` with three 3D corners per fragment, `parent` with one host face index per fragment, and integer `labels`. Use `-1` for unassigned fragments. The output holds `vertices`, `faces`, `labels`, and `uncolored_faces` listing any original faces left uncolored after the local retry. Uncovered surfaces and conflicting labels remain `-1`. The command checks closure, winding, face area, bounds and volume before writing the diagnostic mesh. It does not qualify a strict export.

Use `python -m benchmarks.planar_color_shell conformed.npz shell.npz --rank 4 --thickness 0.6` to close a single planar color patch. Patches are ranked by connected surface area. The shell extends inward by the requested millimeters and retains the patch's swatch index. The diagnostic verifies a closed solid and checks containment in the host. Pocket clearance, extraction and sliced toolpaths are measured separately.

The registration diagnostic fits rectangular keys to an axial panel.

```sh
python -m benchmarks.register_planar_panel conformed.npz shell.npz mounted.npz \
  --direction=-X --gap 0.10 --key -3 0 2.2 1.8 0.65 --key 3.5 0 1.6 1.8 0.65
```

Each key takes two signed offsets from the panel vertex mean in the extraction frame, then its width, length and inward depth in millimeters. The command checks attachment, host containment, closed solids, directed shape and clearance against the pocketed host. The NPZ retains the seated panel, pocketed host and continuous verification envelope for checks against neighboring parts.

Measure source surfaces that conflict with an already assigned solid in the same millimeter coordinate frame.

```sh
python -m benchmarks.ownership_bound source.stl seated-part.stl --limit 1.5 --gap 0.10
```

The reported interior conflict fraction is a lower bound on the area where a new part cannot meet both the shape limit and the requested clearance from the seated solid. Areas excluded from this bound can still fail shape or extraction checks. The diagnostic reports the area left unresolved by its subdivision budget.

Optional PDF output needs ReportLab and DejaVu Sans TTFs at the conventional Linux path:

```sh
python benchmarks/make_report.py /tmp/colorsplit-benchmark/results.json /tmp/benchmark-ru.pdf
```

### Repainted BoxTextured acceptance control

Source geometry is © 2017 Cesium under CC BY 4.0. Download [BoxTextured.glb at the pinned Khronos revision](https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/BoxTextured/glTF-Binary/BoxTextured.glb). See the [source and attribution](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/6927e3f720516e33929f0361d564a2c075f4b3d2/Models/BoxTextured) and [license](https://creativecommons.org/licenses/by/4.0/).

```sh
python benchmarks/boxtextured_control.py BoxTextured.glb /tmp/boxtextured-repainted.glb
python -m colorsplit split /tmp/boxtextured-repainted.glb -o /tmp/boxtextured-print.zip
```

The generator checks the source hash, divides the exterior triangles at a planar material seam, removes temporary cut caps and replaces the original texture with two single-texel swatches using explicit linear filters. Check the reopened assembly for red and blue and zero overlap. The native logo asset remains a separate refusal control. Keep both GLBs out of Git.

Add `--wrap clamp` or `--wrap mirror` when generating the repaint to test these modes with UV outside the unit tile. Use a fresh output path for each variant.

Add `--wide-uv` to span thousands of repeat tiles while keeping the two verified 1×1 textures. The expected result is one coverage record per textured face, both 3MF colors and zero measured assembled overlap.

Add `--uniform-atlas --wrap clamp --wide-uv` to check 4×4 single-frame swatches with identical RGBA in every texel. Both assembly colors and the coverage count should match the corresponding 1×1 control.

#### Digital A1 check, 19 December 2026

Tested the uniform-atlas variant at 65 mm with the defaults (0.4 mm design nozzle and 0.25 mm clearance). The reopened bundle contained two watertight single-volume print STLs and a millimeter 3MF assembly with both swatch colors (`#0000FF`, `#FF0000`). The measured assembly overlap was 0 mm³. The splitter reported 100% coverage for both source regions and zero overlap across 26 sampled insertion poses.

[Bambu Studio 02.09.02.65](https://github.com/bambulab/BambuStudio/releases/tag/v02.09.02.65) ran from its Ubuntu AppImage on Debian 13 with runtime libraries extracted locally. Use the bundled Bambu Lab A1 and Generic PLA presets for each nozzle, resolve their preset inheritance, and enable supports in the Standard process profile. Slice each `print/*.stl` separately using `--arrange 1 --slice 0`. The slicer reported one object and one filament per STL with no warnings.

| A1 nozzle | Layer height | Base layers | Upper layers | Support toolpaths on separate STLs |
| --- | --- | --- | --- | --- |
| 0.4 mm | 0.20 mm | 165 | 175 | None |
| 0.2 mm | 0.10 mm | 330 | 351 | None |

Bambu Studio also imported both objects from the reference `assembly.3mf`. Its Arrange operation placed them as separate objects with different print orientations from the STLs. That plate generated support at 0.2 mm. Use the separate print STLs for the intended print orientations. The 3MF colors were verified on independent re-import. Actual filament mapping in Bambu Studio and physical seating were untested.

#### OrcaSlicer comparison

[OrcaSlicer 2.5.4](https://github.com/OrcaSlicer/OrcaSlicer/releases/tag/v2.5.4) received byte-identical STLs and identical 3MF member content. Both slicers received the same flattened Bambu A1 and Generic PLA preset files, with supports enabled. OrcaSlicer ran with `--arrange 1 --strict --slice 0 --export-statistics`. All six runs returned success with empty report warnings. OrcaSlicer also logged a noncritical collision calculation error for the 0.2 mm arranged reference.

| A1 nozzle | Layers, base / upper / arranged 3MF | Support toolpaths, Bambu Studio | Support toolpaths, OrcaSlicer |
| --- | --- | --- | --- |
| 0.4 mm | 165 / 175 / 325 in both | None | Upper STL |
| 0.2 mm | 330 / 351 / 650 in both | Arranged 3MF | Upper STL and arranged 3MF |

Both slicers separated and laid out the two reference objects. OrcaSlicer recorded a 65 × 65 mm footprint per individual STL and narrowed each reference object along X after arranging it. Support detections come from the emitted feature labels. Socket clearance after slicing and physical fit remain unverified.

### Isolated attachment geometry diagnostic

Use the SHA-pinned `fresh__animal-penguin.glb` from the benchmark corpus. Face anchors identify complete connected components after vertex welding. Witness indices refer to sampled source surface points from seed 289.

```sh
python benchmarks/isolated_attachments.py /path/to/fresh__animal-penguin.glb \
  --face 196 --face 165 --witness 958 --witness 1800
```

The command compares the reconstructed whole model with a host repaired separately and then joined to the capped attachments. Each entire cap must pass the interior clearance check, and each attachment must overlap the host and contribute exterior volume. The report gives both sampled p95 directions and the fixed witness distances. It emits JSON and creates no print files. This comparison does not evaluate texture fidelity or assembly.

### Print-scale atlas bounds

```sh
python -m benchmarks.mip_bounds /path/to/fresh__animal-giraffe.glb --size 65 --footprint 0.2 --footprint 0.4
```

The reference requires a static GLB with one opaque, repeat-wrapped LINEAR_MIPMAP_LINEAR atlas and identity UV mapping. It maps a hypothetical isotropic footprint on each face to a texture LOD using the maximum local UV density. Mip levels use linear-light box averaging. The tool encloses bilinear contributors from each adjacent level within a wrapped UV bounding box and combines their RGB bounds using the LOD interpolation weight. Bounds are reported per scene node. The area statistic counts faces whose RGB box diagonal is at most 24 sRGB code values. It does not compare to a selected palette or certify an export, physical nozzle behavior, renderer LOD, or the colors of a physical print.

To evaluate a fixed palette and cut on the pinned round shield:

```sh
python -m benchmarks.mip_bounds /path/to/mini-dungeon__shield-round.glb --size 65 \
  --axis z --cut-mm -3.1906802379162174 --palette ca704e 7d8198 --depth 5
```

The cut uses glTF world axes, centered on the model bounding box and scaled to the requested size. Palette colors apply below and above the cut, respectively. Proven areas have every RGB value within distance 24 of the assigned color. Excluded areas cannot meet that limit under the diagnostic reference. Ambiguous pieces are subdivided to the chosen depth. Coplanar faces and remaining ambiguous pieces count as unresolved. The reference covers nearest and bilinear magnification when the GLB leaves the filter unspecified. These are area bounds for a specific candidate, independent of the strict export gates.

Add `--node leg-back-left --show-failures` to focus on one named scene node and list up to 20 source faces by definitely rejected area. This requires a palette. Face numbers are zero-based within the original node mesh. The face centers and cut retain the full-scene center, world axes and scale. Ranking uses only area proven outside tolerance.

Use `--inset XMIN YMIN ZMIN XMAX YMAX ZMAX RGB` with a selected `--node` and axial palette to test a local override. The box uses the same centered world coordinates in millimeters as the axial offset. The swatch applies to the surface inside the closed box. The remaining surface retains the axial palette. This measures color coverage separately from solid generation and fit.

Use `--face-labels labels.json` with `--node` and `--palette` to check a fixed surface assignment. Supply a JSON array in original mesh face order. Each entry is a zero-based palette index or null for unknown ownership. Unknown positive-area faces count as unresolved. Use the same assignment at both footprints when comparing candidates.

A face label can also be an array of four child labels, with up to five levels. For face vertices A, B, C and edge midpoints AB, BC, CA, the order is (A, AB, CA), (AB, B, BC), (CA, BC, C), (AB, BC, CA). Each child covers one quarter of its parent surface area and uses the original face texture density. The diagnostic measures the provided labels. Qualify the geometry that produced them separately.

### Full-surface deviation on sampled outlier islands

```sh
python -m colorsplit inspect /path/to/mini-dungeon__potion.glb --size 65 --repair-pitch 0.52 \
  --check-visible-deviation --check-deviation-surface
```

The optional surface check classifies area on up to five islands with above-limit samples per group. A ball around each triangle bounds its distance to the candidate boundary. It can certify complete interior coverage, proximity within the shape limit, or an exterior patch beyond the limit. Ambiguous patches are subdivided within the work budget, with remaining area reported as unresolved. Other islands still require separate qualification. This diagnostic does not change shape acceptance or export.

To separate palette limitations from the position of the cut, rerun the same reference with no cut:

```sh
python -m benchmarks.mip_bounds /path/to/mini-dungeon__potion.glb --size 65 --palette-only \
  --palette dd684f aab0d0 --footprint 0.2 --footprint 0.4 --depth 5
```

Palette-only mode accepts one to eight fixed sRGB colors. A patch is certified if its complete RGB box is within distance 24 of one swatch. It is outside tolerance if its box cannot reach any swatch within that distance. Other patches are subdivided within the same depth and work limits. Reports include the surface area of each node in mm² so results can be combined across nodes. This mode places no constraints on where colors touch, and gives no evidence of printable part count, geometry, or assembly.

### Staged axial clearance

Run `python -m benchmarks.staged_clearance plan.json` to verify an explicit removal order:

```json
{
  "parts": {"host": "host.stl", "insert": "insert.stl"},
  "steps": [["insert", "+Z", 0.1]]
}
```

The paths are relative to the plan. Supply one closed solid per mesh in seated
coordinates and millimeters. Each step specifies the moving part, an axial
direction, and clearance between 0.10 and 0.50 mm. The report checks all seated
pairs, then intersects a conservative continuous sweep envelope with the parts
still seated. It stops at the first failed step and lists the parts still in
place. Check shape against the source, color retention and physical fit separately.

Use `--gap-profile rounded` to verify against a tighter envelope. Its planes
along the coordinate axes, face diagonals and body diagonals enclose the full
Euclidean clearance ball. The default box profile also enforces that clearance
and is more conservative at corners.
