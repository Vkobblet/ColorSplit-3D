# How much one RGB sample per triangle can miss

Refs #32. This source-only diagnostic also works when the splitter cannot
export. It uses ColorSplit's experimental nearest base-color sampler. At
two independent seeded sets of 8,192 area-weighted source points, it compares:

1. Point UV color vs. the **same sampler at that face centroid**.
2. Point UV color vs. the actual imported face RGB.
3. The two centroid methods, to separate a sampler mismatch from
   within-face variation.

The denominator is sampled points in supported texture spans only. Exact RGB
differences and RGB Euclidean distances strictly above 24 are separate
counts. Supported source area is also reported; unqualified materials do
not enter the denominator as matches. Hidden and overlapping source faces
may be sampled; these are not visible-view, perceptual, renderer, or
print fidelity measurements.

## Held-out GLBs

Use importer revision `6a28e83ec89e6ca75f8acf18ddcd440736495757`. The
[corpus manifest](inputs.csv) pins hashes and credits for five object, seven
structure, and eight material holdouts. With just those 20 GLBs under
`inputs/`, for example:

```sh
PYTHONPATH=/path/to/importer-checkout/src python benchmarks/audit_source_uv_variation.py \
  --manifest benchmarks/inputs.csv /path/to/inputs/*.glb
```

[Measured counts](source_uv_variation_results.csv): 17/20 inputs had
supported UV samples; 16 of those 17 exceeded distance 24 on at least one
point in both seeds. No compared centroid pairs exceeded 24. This shows
that the variation counts cannot be explained by that magnitude of
centroid-to-centroid mismatch.

| Example | Supported source area | Points above 24 / supported points, seeds 2831 and 907 |
| --- | ---: | --- |
| Avocado | 100% | 1,865/8,192; 1,911/8,192 |
| BarramundiFish | 100% | 2,880/8,192; 2,871/8,192 |
| MosquitoInAmber | 97.31% | 3,034/7,952; 3,063/7,981 |
| SheenWoodLeatherSofa | 38.88% | 1,419/3,173; 1,347/3,182 |
| TextureSettingsTest | 3.91% | 168/315; 178/317 |
| IridescenceLamp | 100% | 0/8,192; 0/8,192 |

Do not extrapolate a large fraction from a small supported area to a whole
model. No solver changes, new splits, slicing, reports of actual color
retention, or physical prints were made. Source bytes are not redistributed.

## First-hit views, separate from area-weighted samples

Add `--view-pitch .4` to normalize the longest extent to 65 mm and
sample six axis-aligned orthographic grids. For each visible geometry hit,
the same sampler compares its barycentric UV against the hit triangle's
centroid UV. Only first hits with supported UV spans enter the RGB
denominator. Background is excluded; unsupported geometry can occlude
supported geometry but contributes no color match. Same-depth hits follow
the raster's deterministic face-order tie convention.

An original textured solid and an opaque gray outer shell test occlusion:
the inner stripe still contributes area-weighted RGB variation, but no
inner UV hit appears in any of the six views. No material transparency,
lighting or arbitrary camera angles are modeled.

[Six-view results for the same 20 pinned inputs](source_uv_first_hit_results.csv)
preserve every prior area-sampling count. The three models without supported
texture spans remain unmeasured. Examples, pooling pixels across the six
views rather than treating them as one estimate of surface area:

| Model | Supported UV first hits / all first hits | Distance >24 / supported UV first hits |
| --- | ---: | ---: |
| Avocado | 50,067/50,067 | 8,199/50,067 |
| MosquitoInAmber | 109,466/109,466 | 41,414/109,466 |
| SheenWoodLeatherSofa | 8,574/40,114 | 4,237/8,574 |
| TextureSettingsTest | 2,352/51,834 | 1,303/2,352 |
| Lantern | 13,288/13,288 | 6,164/13,288 |
| IridescenceLamp | 56,630/56,630 | 6/56,630 |

For Avocado the conditional fraction goes from about 23% on area samples
to 16% on first hits; for the Sofa it goes from 42–45% to 49%, while UV
coverage drops from 39% of surface area to 21% of first hits. Neither
estimator is a substitute for the other. The six IridescenceLamp hits
illustrate a sparse measurement, not a significance threshold or robust
finding across grid alignments.

### Sensitivity to raster pitch and grid origin

With `--view-phases`, report four separate offsets in pixel units:
(0,0), (0.5,0), (0,0.5), (0.5,0.5). Bounds are still registered to the
source on each camera plane. Geometry-edge hits can enter or leave
the grid. The canonical result is kept unchanged; the four measurements
are not pooled as independent samples. Repeating at another pitch tests
the measurement, not a printer resolution or nozzle profile.

[32 paired grid conditions](source_uv_grid_sensitivity.csv) use the same
four pinned GLBs and importer, at 0.4 and 0.2 mm. All canonical 0.4 mm
counts and all earlier area-sampling reports for these assets match.
The table reports the extrema of RGB-distance-above-24 fractions across
four phases at each pitch, conditional on supported first hits:

| Model | 0.4 mm | 0.2 mm |
| --- | ---: | ---: |
| Avocado | 16.15–16.38% | 16.25–16.30% |
| MosquitoInAmber | 37.67–37.84% | 37.77–37.96% |
| SheenWoodLeatherSofa | 49.42–51.45% | 50.52–51.69% |
| IridescenceLamp | 1–6 hits (~0.0018–0.0106%) | 6–11 hits (~0.0026–0.0049%) |

The Sofa's supported first-hit coverage stays near 21–22%, not whole-model
coverage. Large signals persisted on these assets, but the sparse Lamp
count and fraction varied with the grid. These are sensitivity ranges,
not statistical confidence intervals or recommended warning thresholds.

## Comparing the original and the exported assembly

The separate read-only bundle diagnostic uses source-normalized registration
and the stored aligned `assembly.3mf`, not the bed-oriented individual
print parts. Supply the actual source and export size. It does not infer a
transform or certify that the supplied source made the bundle. Six grids
are registered to the source; only depth-aligned hits with supported UV
are compared. Missing output and depth-disagreeing hits are counted
separately, never as color matches or color losses. Pixels outside the
source footprint are out of scope. First-hit tie handling, opaque rendering
and the RGB-distance threshold have the same limits as above.

```sh
python benchmarks/audit_uv_surface.py same.glb glb.zip \
  --size 48 --view-pitch .4 --surface-mm .05
```

[Five hashed original-control bundles](assembled_uv_first_hit_results.csv)
from exact beta `7f5e0d3c` all report 100% centroid agreement in their
built-in split score. The read-only audit compares 31,510 depth-aligned
hits per bundle; 31 source hits have no output and no supported hits
exceed the depth tolerance. The separate view diagnostic finds 31,480
centroid RGB matches in every case. But 0, 480, 1,187, 2,400 and 3,611
of those matches fail the UV comparison as the stripe grows from 0, 1,
2, 4 to 6 mm. Thus striping hidden from per-triangle color sampling can
create a visible mismatch without lowering the splitter's score.
This test is not a slicer check, printability claim, or physical print.

### Identical texture and shape, different source tessellation

[The 16 existing beta trials](assembled_uv_tessellation_results.csv)
cross stripe widths 0, 2, 4 and 6 mm with 48, 192, 768 and 3,072 triangles.
Reproduce the source and strict beta split as in the
[tessellation control](INLAY_COMPARISON.md), then run the six-view command
above for each accepted ZIP. The four color-threshold refusals have no
assembly to audit; for these rows `app_score` is the best rejected
candidate score, not a result on an exported assembly.

- All four unstriped controls have zero centroid matches contradicted by
  point-level UV. They still have 4–30 mismatches on depth-aligned hits,
  so zero false centroid matches is not a perfect color guarantee.
- All four 2 mm stripes export. At 3,072 faces the beta reports 97.10%
  instead of 100%, while 1,284 of 31,476 depth-aligned view hits still
  mismatch the source UV. The separate lower-panel oracle found 0/64
  stripe points preserved for each tessellation, so the decrease in
  false centroid matches (1,187 to 722) does not show stripe recovery.
- At 4 and 6 mm only the two coarser meshes export, with 2,400 and
  3,611–3,663 false centroid matches respectively. Finer tessellation
  exposes the loss enough for beta to refuse those cases; it neither
  fixes the output nor guarantees that thinner features will be refused.

The 0.4 mm raster is a diagnostic grid, not a nozzle or printer test.
Small differences in reported geometric hits across subdivisions are
reported separately; no color denominator includes missing output hits.

### Sensitivity of the bundle comparison

Add `--view-phases` to report the four half-pixel origin offsets for
both the source and assembly together. The original top-level result
stays canonical; phases are not pooled. Repeat with `--view-pitch .2`
for a finer raster, with the same 0.05 mm depth tolerance.

[96 separate grid conditions](assembled_uv_phase_results.csv) cover the
same 12 accepted beta ZIPs. All 12 canonical 0.4 mm reports match the
earlier results exactly. The extrema below include all accepted
tessellations and phases for each stripe width; the percentage is UV
mismatch conditional on depth-aligned hits, not whole-model color error.

| Stripe | 0.4 mm raster | 0.2 mm raster |
| --- | ---: | ---: |
| 0 mm | 0–0.095% | 0–0.048% |
| 2 mm | 3.740–4.079% | 3.769–3.932% |
| 4 mm | 7.584–7.712% | 7.595–7.665% |
| 6 mm | 11.384–11.663% | 11.411–11.518% |

For the 3,072-face 2 mm control alone (beta score 97.10%), UV mismatch is
3.852–4.079% at 0.4 mm and 3.836–3.932% at 0.2 mm. The observed loss on
this fixture persists under the tested grid changes; this does not prove
that a particular grid will detect every feature on arbitrary models.

### Locating a missed patch

Add `--view-patches` alongside `--view-pitch` (optionally with
`--view-phases`). Each comparable view reports two edge-connected
(4-neighbor) raster masks: all wrong UV colors and the subset that
nevertheless matches the source face centroid. Each summary has the
component count, largest patch in pixels and projected mm², and a
camera-plane bounding box. A view with no comparable hits reports null;
a comparable view with no errors reports zero. Missing or depth-shifted
surface cannot connect two patches and is not included in either mask.
Projected areas are not surface areas. Never add them across directions.

[The same 96 grid conditions](assembled_uv_patch_results.csv) preserve
all earlier totals. The largest single-view wrong-color patch ranges
were 0–0.16 mm² at 0.4 mm (0–0.04 mm² at 0.2 mm) without a stripe, versus
47.36–52.16 mm² (47.68–49.84 mm²) with the 2 mm stripe. For the 3,072-face
2 mm control, even the subset that passes centroid RGB comparison covers
25.92–31.36 mm² (25.56–26.16 mm²) in a single connected patch. Neither a
good global score nor a smaller count of false centroid matches shows
that the stripe was recovered. These fixtures illustrate an advisory
measurement; they do not establish an acceptance threshold or physical
printability.

## Does the beta's opt-in UV screen find a repair?

Run the released beta (`7f5e0d3c`), not this diagnostic branch:

```sh
python -m colorsplit color-patches same.glb --size 48 --grid .4 --colors 2 --nozzle .4
python -m colorsplit color-patches same.glb --size 48 --grid .4 --colors 2 --nozzle .4 --sample-uv
```

[32 paired screen runs](uv_screen_candidate_results.csv) use the same
16 sources. The UV screen sees non-dominant regions on all striped
sources, but yields **no eligible candidate** on any of the 16 inputs:
the bands touch the silhouette in these views. Centroid-only screening
returns three apparent candidates each on two striped meshes; the UV
screen removes both groups from consideration. The CSV's final column
is independent color loss on preexisting strict ZIPs, not an output of
this screen. The screen does not modify or export those ZIPs.

Positive control: generate an original flat solid with two interior
6 by 6 mm painted islands using `texture_island_control.py`. The two
islands avoid the face centroids and silhouette. The same beta screen
finds none with centroid sampling, but two on the top face using UV
(225 pixels each at 0.4 mm). With `--sample-uv --auto-inlays`, the beta
also completes an **in-memory** two-insert trial: both extraction orders
reported, zero intersection volumes, and 450 additional color matches
in 30,000 first-hit samples. Joint depth-and-color agreement is
29,872/30,000, not a perfect geometric match. This is the trial's own
coarse-label measurement, not an independent exported-part check.
There is no ZIP from the inlay trial. The same beta's ordinary strict
split refuses the two-island fixture as `monochrome_source`; the
3,072-face 2 mm band still exports via strict split but its UV inlay
trial returns `no_joint_candidate_passed`.

A UV-aware screen can find internal accents the centroid missed; it
does not route wraparound regions into printable parts. This experiment
changes no solver or acceptance gate and does not establish slicer or
physical fit.

### How small can the interior islands be?

Generate the same box using
`python benchmarks/texture_island_control.py islands.glb --width-texels 3`.
The texture maps one texel to 0.4 mm; six widths change the texture only.
The default 15-texel control is byte-identical to the earlier model.
[24 beta trials](uv_island_width_results.csv) use the diagnostic
`color-patches --sample-uv --auto-inlays --size 48 --colors 2`,
two `--grid` values and two `--nozzle` settings.

| Island width | Grid .4 / nozzle .4 | Grid .4 / nozzle .2 | Grid .25 / nozzle .4 | Grid .25 / nozzle .2 |
| --- | --- | --- | --- | --- |
| 0.4 mm | no pair | no pair | no pair | no pair |
| 0.8 mm | no pair | no pair | no pair | digital pair |
| 1.2 mm | digital pair | digital pair | no pair | digital pair |
| 2, 4, 6 mm (each) | digital pair | digital pair | digital pair | digital pair |

All 16 passing runs report both extraction orders, with no coarse-label
hits lost. The 1.2 mm reversal with nozzle .4 occurs **before** the
geometry trial: at grid .25 one island falls below the `(3 × nozzle)²`
screen, while grid .4 counts both as large enough. A finer grid is not
a guaranteed improvement near a binary area threshold. Grid .25 is a
sampling pitch, not a physical layer height or nozzle. All runs are
in-memory trials of the same flat fixture, not exports or slicer tests;
the apparent width limits are not printable-size recommendations.

### Independent check of the area threshold

`audit_uv_island_area.py` compares the original GLB's top-view opaque
hits to the known half-open texture rectangles. In 192 sampled grids
(six widths, two pitches, 16 subpixel offsets), all expected and
observed blue pixel masks agree exactly. If the sampled masks disagree
with this fixture description, the tool withholds the area verdict.

An axis-aligned square of side `w` on a grid of pitch `p` can count
between `floor(w/p)²` and `ceil(w/p)²` pixel centers as the origin moves.
The diagnostic area-only cutoff is
`max(4, ceil((3 × nozzle/p)²))` pixels. The
[24 exact bounds and sampled outcomes](uv_island_area_oracle.csv) isolate
this one gate from core width, silhouette, geometry and extraction.
For the 1.2 mm islands with a 0.4 mm nozzle setting, pitch 0.4 fixes the
count at 9 and the threshold at 9; pitch 0.25 permits 16–25 against a
threshold of 24. Both islands meet the area cutoff in 6 of the 16
sampled fine-grid offsets. This is not a probability estimate. The
0.8 mm case at pitch 0.4/nozzle 0.2 separately demonstrates why passing
the area test does not suffice: the legacy screen rejects its inset core.

```sh
python benchmarks/audit_uv_island_area.py islands.glb --width-texels 3 --grid .25
```

These exact bounds describe flat axis-aligned squares, not arbitrary
textured contours. No product threshold is relaxed.

### Independent slicing of staged inlay samples

The beta still does not export these trials as user bundles. The QA-only
`stage_uv_island_trial.py` observes the three meshes returned by the
unchanged beta diagnostic. It stages temporary binary STLs only after
reimport checks for a single positive solid, nondegenerate faces,
unchanged bounds and volume within tolerance, and no positive pairwise
overlap. For example, with the beta source on `PYTHONPATH`:

```sh
python benchmarks/stage_uv_island_trial.py islands.glb scratch/   --grid .25 --nozzle .2
```

[18 strict one-object OrcaSlicer 2.5.3 jobs](uv_island_slicer_results.csv)
use Bambu Lab A1, Generic PLA, Arachne, supports and arcs disabled. The
same nine staged STL hashes were sliced at 0.2 and 0.4 mm nozzle
settings. There were no slicer warnings or support paths, and every
layer contained outer-wall extrusion inside the generated object
section, separate from startup and purge code. The nominal 0.8 mm
islands produced inserts approximately 0.752 mm across and 0.70 mm
thick. Orca represented each as one outer wall on all seven layers
with the 0.2 mm nozzle profile or all three layers with the 0.4 mm
profile (0.10/0.20 mm nominal layer heights). The 0.8 mm diagnostic
geometry was generated with the 0.2 mm setting, then re-sliced
unchanged with the 0.4 mm profile; this does not mean the 0.4 mm
diagnostic gate accepted it.

The time and filament columns are slicer estimates per separate job
and include startup overhead. A wall surviving slicing is not proof
of dimensional accuracy, fit, strength, or assembly after printing.
No product export path, printer settings or release changed.

Pin the implementation for any repeat. The QA branch's inlay search
starts from a different base than the released beta. Against the QA
branch, the two smallest stage attempts (0.8 and 1.2 mm) instead report
`no_visible_gain_over_single` and stage nothing; the 6 mm case stages the
same three STL hashes. The 18 slicer jobs above use only the exact beta
meshes. This is a separate scoring result from the raster-area cutoff,
not a reason to bypass either screen.

### Do the host pockets stay open in the sliced files?

[12 pocket probes](uv_island_pocket_slicer_results.csv) re-audit the
six exact beta host plates above. The highest vertical center ray hit
on each reimported STL marks the cavity floor (7.035 mm in this
fixture); the entry plane is at 8.000 mm. Registration checks the
embedded slicer mesh against the supplied STL before locating the
probe in the arranged plate. The tested central radius is one quarter
of the insert's smaller XY extent. The sampled band starts one
nominal layer above the STL floor and ends at the opening. The first
layer above the floor is intentionally excluded from conclusions.

All 12 opening probes saw **zero** recognized model-extrusion
centerlines crossing the central band. All 12 below-floor controls
saw extrusion (6–45 hits per probe). A synthetic positive control
detects an added centerline but not travel. The audit does not measure
the pocket rim, deposited bead width, effective clearance, the
excluded layer, or physical fit.

```sh
python benchmarks/audit_uv_island_pockets.py sliced-host/ host.stl   insert-a.stl insert-b.stl --nozzle .4
```

### Curved holdout: relief can reject the same visible colors

Generate a fixed-tessellation holdout with
`python benchmarks/texture_island_control.py islands.glb --crown-mm 5.8`.
This optional variant keeps the two 6 × 6 mm projected color islands
and the 3,072-face topology fixed. Its top rises quadratically toward
both X ends; the floor stays flat. All six earlier flat-width fixtures
are unaffected by the new option. The weld-only preparation gives one
closed positive volume on every tested crown.

[16 exact beta trials](uv_curved_island_results.csv) use the diagnostic
`color-patches --sample-uv --auto-inlays --size 48 --colors 2 --nozzle .4`,
with grid .4 or .25. Both islands are visible in every +Z view
(450 blue samples on grid .4, 1,152 on grid .25). At crowns 0, 2 and
4 mm, both pitches pass both internal extraction orders. At 6.1 mm
and higher, both islands in both pitches fail the relief screen before
inserts are built. At the 5.8 mm transition, the measured
95th-to-5th-percentile depth spans are 1.559 mm at grid .4 and 1.458 mm
at grid .25, on opposite sides of the 1.5 mm cutoff. The fine grid
produces a valid in-memory pair; the coarse grid refuses. The 7
passing trials report no lost coarse-label hits.

The check cannot conclude that the fine-grid pair will print or fit.
The relief gate is nominally tied to sampled depth span, not radius
of curvature; no production settings, acceptance gates, exports or
slicer profiles changed.

### Round trips and slices for the curved holdout

Using the exact beta, the 4 mm crown at grid .4 and the 5.8 mm crown
at grid .25 each stage three validated STLs via the QA helper.
Stage attempts for the 5.8 mm crown at grid .4 and the 6.1 mm crown
at grid .25 create no directory or meshes. The six successful STL
round trips are positive connected solids with zero assembled volume
overlap. The separate `audit_uv_trial_extraction.py` checks both +Z
extraction orders on reimport (26 positions per motion, 208 sampled
positions across two fixtures); no positive intersection was found.
A blocked-path control confirms the probe is not limited to
static overlap. Sampling does not exclude intersample collisions.

[12 additional OrcaSlicer 2.5.3 jobs](uv_curved_island_slicer_results.csv)
use the same single-object A1 profiles as the flat test. The six
curved host/insert STLs slice without warnings or supports at both
0.2 and 0.4 mm, with each job using one filament. For the 5.8 mm
crown the inserts are about 2.34 mm high in assembled coordinates;
the slicer generates 23 or 11 layers, respectively. All figures
are digital results from diagnostic meshes staged in QA, not new
product exports, evidence of physical fit, or a recommendation
about print orientation.

### Bound the whole straight trajectory, not just its samples

The optional `audit_uv_trial_extraction.py --convex-sweep` mode forms
the convex hull of each moving part's vertices at both ends of a
straight +Z motion. Every intervening translation is contained in
that hull. If its computed intersection with each fixed part is
zero within 1e-5 mm³, the bound supports a collision-free result to
that volume tolerance, including between sampled positions. An
overlapping hull is **inconclusive**, not proof of a collision.
A ring passing around a plug demonstrates this false-positive case;
a thin barrier shows that two endpoint checks can miss an obstruction.

[20 motions](uv_island_convex_sweep_results.csv) across the three flat
and two curved reimported beta fixtures have zero computed overlap
even with the outer bound. The checked direction and order are the
same as in the sampled audit. The bound is not a minimum-gap, surface
contact, numerical exactness, or physical-fit certificate. No
production gate or solver has changed.

### Sensitivity to lateral positioning

`--convex-sweep --xy-margin .26` expands the swept hull by shifts
of ±0.26 mm in each horizontal axis. The square expansion includes
the whole corresponding radial disc and allows diagonal offsets
larger than the stated per-axis margin. It includes no rotation,
vertical error, bead-width model, or shrinkage.

[40 tested fixture/margin combinations](uv_island_lateral_margin_results.csv)
cover five staged assemblies, eight lateral margins and four motions
per condition. Every computed bound up to and including ±0.26 mm per
axis had zero intersection to the tested tolerance. At ±0.30 and
±0.40 mm every envelope overlaps the fixed geometry and is inconclusive,
even though the centerline motions still pass. This brackets the
**outer-bound test** for those fixtures, not the exact usable margin
or the physical clearance of a printed part. Zero-margin reports
remain unchanged. A one-sided 0.25 mm box clearance is an analytic
control: the 0.24 mm bound clears and the 0.26 mm bound overlaps.

## Real-model holdout: screening is not a geometry result

[24 diagnostic runs](uv_screen_real_holdout_results.csv) use the
five SHA-pinned [object holdouts](OBJECT_HOLDOUT.md) and Khronos Fox
from the same manifest, once each in centroid and UV textures modes
on exact beta `7f5e0d3c` and draft importer `6a28e83e`. They use
65 mm, five color bins, diagnostic pitch 0.4 mm, nozzle setting 0.4 mm,
and automatic inlay trials **without** voxel repair. No model bytes
are copied into the repository.

```sh
python benchmarks/audit_uv_screen_holdout.py --source-tree /path/to/checkout \
  --input-root /path/to/objects --input-root /path/to/materials \
  --output /tmp/uv-screen
```

| Source | Beta centroid → UV candidates | Draft centroid → UV candidates | Draft geometry outcome |
| --- | ---: | ---: | --- |
| Fox | 0 → 0 | 0 → 0 | Positive solid, no eligible patches |
| Avocado | 6 → 6 | 6 → 6 | Refused by single-solid preparation |
| Corset | 26 → 12 | 26 → 12 | Refused by single-solid preparation |
| IridescenceLamp | 66 → 11 | 66 → 11 | Refused by single-solid preparation |
| MosquitoInAmber | Not imported | 217 → 95 | Refused by single-solid preparation |
| SheenWoodLeatherSofa | Not imported | 64 → 24 | Refused by single-solid preparation |

Candidate totals count projection patches, not unique physical areas.
UV-aware filtering can fragment a coarse patch into small ones; the
higher count of small-area rejections does not establish that the
regions could have been printed. The draft gets past the beta's
texture-size and required-transform errors on two more subjects,
but no run reaches a two-insert trial. No repair, print-file export,
slicing, or physical fit was attempted; this holdout does not
validate transmission, iridescence, or other rendering effects.

### What bounded host repair changes

[Six opt-in repair trials](uv_screen_repair_pilot_results.csv) use the
same SHA-pinned Avocado, Corset, and SheenWoodLeatherSofa at exact draft
`6a28e83e`. Only the diagnostic host repair is enabled
(`--body-pitch 0.6` or `0.85`); the strict production split is not run
or changed.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/audit_uv_repair_pilot.py \
  --source-tree /path/to/checkout --input-root /path/to/objects --output /tmp/repair
```

All six return a two-insert in-memory pair and report both extraction
orders; without host repair all three had stopped at the single-solid
requirement. That is not equivalent to a faithful result. The separate
shape probe compares the repaired **host before inserting** to the raw
source at the same 65 mm normalization. It uses 2,000 surface points in
each direction and registered opaque first-hit grids at 0.4 mm pitch.
Missing source hits count against the depth match.

| Model | Host depth within 0.5 mm (0.60 / 0.85 mm voxels) | Raw-to-host P95 (mm) |
| --- | ---: | ---: |
| Avocado | 44.6% / 25.7% | 1.43 / 1.78 |
| Corset | 53.7% / 34.7% | 2.82 / 2.95 |
| SheenWoodLeatherSofa | 66.2% / 27.5% | 5.45 / 5.62 |

Finer repair improved these depth counts, but even its best result
has about a third of source hits outside tolerance. Silhouette IoU
of 93.4–97.2% alone would hide much of that difference. The inlay
diagnostic's own net coarse-label gains are only 92–319 of
40,114–51,524 source view hits; those are not measured texture
fidelity or all-model color retention. No print files were staged,
sliced, or physically tested here.

### Check the actual assembled diagnostic meshes

[Independent assembly geometry results](uv_repair_assembly_shape_results.csv)
observe the three meshes returned by the unchanged inlay diagnostic on the
same six trials. The observer verifies single positive volumes, recomputes
static intersections, and measures their Boolean union. Contacting faces
cancel in the union, but the boundary can still include clearance walls.
The first-hit depth metric excludes hidden boundary faces. An original
48 mm two-island control on the same draft reached 99.57% of source hits
within 0.5 mm after assembly; an intentionally overlapping analytic
control is rejected before shape measurement.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/audit_uv_trial_shape.py \
  --source-tree /path/to/checkout --input-root /path/to/objects --output /tmp/assembly-shape
```

All six show zero static intersection and report both diagnostic
extraction orders. Their actual assembled surface still deviates
substantially: only 25.6–65.5% of source hits are within 0.5 mm, versus
25.7–66.2% before the inserts. Sampled raw-to-assembly P95 ranges from
1.43 to 5.58 mm. The largest connected patches with depth closer to the
viewer span 659–1,663 mm² on a single projected view per trial. These
are projected patch areas, not surface area or a direct volume estimate.
That is an independent measurement, not a replay of the production
shape gate (which samples the repaired host with different seeds).
Two collision-free insertion orders did not repair the global shape.
No print meshes were staged or sliced for these three inputs, and
nothing here shows physical assembly or changes the application.

### Where the outward depth error first appears

The [repair-stage audit](voxel_depth_stage_results.csv) observes the
voxel, morphological closing and hole-fill masks passed through the
unchanged repair path. It extracts diagnostic marching-cubes surfaces
at the same voxel origin before comparing them to the surface accepted
by the repair backend. It does not treat the shell stages as usable
volumes. The six projection grids stay anchored to the source at 0.4 mm
pitch. An interior pixel is more than 2 mm from the nearest off-source
pixel center in that view (including the outer raster border). Missing,
matched, advanced and retreated source rays are counted separately.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/audit_voxel_depth_stages.py \
  --source-tree /path/to/checkout --input-root /path/to/objects --output /tmp/voxel-depth
```

As a phase control, two generated nested box shells are shifted together
relative to the voxel grid; the viewing raster follows the source.
At 0.85 mm voxels, the unshifted shell and final body both have 0% of
source rays within 0.5 mm and P95 depth error of about 0.675 mm.
With a 0.25 mm translation on each axis, both reach 100% within the
depth cutoff and final P95 falls to 0.425 mm; silhouette IoU is still
only 90.7%. This diagnostic bypasses normal size and placement
normalization to isolate sensitivity to grid origin. It is not a
claim that production results change when moving a model in the UI.

Across the six real trials (three pinned GLBs at 0.60 and 0.85 mm),
30.2–71.3% of interior first hits were already closer to the viewer by
more than 0.5 mm on the initial voxel-shell reconstruction. The final
validated hosts were at 31.7–72.2%; closing, filling and validation together
added at most 1.45 percentage points in these tests. The final registered
counts match the preceding host audit exactly. The displacement is not
confined to the silhouette and cannot be explained mainly by the fill
step in these six trials; prioritize the initial voxel sampling and
surface reconstruction. No repair default, acceptance threshold, or
print export changed.

### Shift the repair grid and re-register the output

The [voxel-origin trials](voxel_origin_phase_results.csv) call the same
repair on each source after a rigid translation of 0, 0.25, 0.50 or 0.75
voxel pitches along **all three axes together**. The output is moved
back before projection onto the same source-anchored 0.4 mm raster.
This changes the voxel-sampling origin relative to geometry, not the
view grid. Four diagonal phases do not cover all possible origins.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/audit_voxel_origin_phase.py \
  --source-tree /path/to/checkout --input-root /path/to/objects --output /tmp/voxel-origin
```

On three generated ribs, an invisible nested shell forces the voxel
path without changing opaque views. The 0.6 mm rib widened to 1.20 mm
at 0.60 mm voxels in all four phases and to 0.85–1.70 mm at 0.85
mm voxels. The 1.2 and 1.8 mm ribs measured 1.70–2.55 and 2.55–3.40
mm respectively at the coarser pitch. These are spans at one fixed
distal section, not uniform wall thickness or a slicer result.

For the two 65 mm public objects, the ranges below count only first
hits that match the original depth to within 0.5 mm. The median,
a broader search and alternative metrics are not used to select a
“best” phase for production.

| Source | Voxel pitch | Zero-phase match | Four-phase range |
| --- | ---: | ---: | ---: |
| Avocado | 0.60 mm | 44.6% | 30.1–46.0% |
| Avocado | 0.85 mm | 25.7% | 9.8–28.4% |
| Corset | 0.60 mm | 53.7% | 53.1–54.2% |
| Corset | 0.85 mm | 34.7% | 17.3–35.6% |

All four zero-phase depth results match the previous repaired-host
references. Choosing the most favorable of the four sampled phases
improves depth by at most 2.7 percentage points over zero on these
models, while an unfavorable phase can lose more than 17 points.
At Avocado’s 0.60 mm pitch, the phase with the best 0.5 mm match
also increased the common-hit depth P95 from 1.53 to 1.58 mm.
This is evidence of sensitivity, not a practical correction. The
validated bodies were not split, exported or sliced; repair,
production placement and acceptance rules are unchanged.

### Pull the repaired surface inward, but only where supported

A [geometry-only pilot](voxel_inward_fit_results.csv) casts no vote to
export. It moves a vertex inward on its existing normal only when the
closest source surface is within 1.5 voxel pitches and the inward
component is at least 70% of the full offset. The compared move caps
are 0.25 and 0.50 voxel pitches. Pre-existing degenerate triangles
block fitting. Other guards reject new near-zero faces, nearly
perpendicular or flipped faces, non-single solids and a volume changed
by the Boolean backend. These checks do **not** exhaustively detect
self-intersections. The baseline is measured as-is for comparison.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/audit_voxel_inward_fit.py \
  --source-tree /path/to/checkout --input-root /path/to/objects --output /tmp/voxel-fit
```

This tests the same unshifted public inputs and rib controls. It does
not change the production voxel repair, shape thresholds, or splitter.
No meshes were exported, sliced or printed.

Only 7 of 20 fitted candidates passed the pilot’s local and backend
guards: nine distorted faces and four had a degenerate baseline.
At the 0.25-voxel cap, Avocado at 0.85 mm improved from 25.7% to
50.8% of projected source hits within 0.5 mm (common-hit depth P95
2.13 → 1.50 mm), and Corset at 0.60 mm from 53.7% to 77.9%
(P95 1.90 → 1.33 mm). Other fitted real-object trials were refused.
These P95 values are for view depths, not the production gate’s
bidirectional surface-distance metric.

At 0.85 mm voxels, the nominal 0.60 mm test rib went from
0.850 mm repaired to 0.637 mm after fitting, with no new missing
projected hits. Some other ribs gained global depth agreement while
losing projected source hits. For example, the nominal 1.20 mm rib
at the 0.50-voxel cap gained about 40 percentage points of depth
agreement but lost 54 source hits. A better aggregate score cannot
justify automatically adopting the fitted shape.

### Backtrack rather than accepting a new silhouette defect

The [backtracking pilot](voxel_inward_backtrack_results.csv) tests
caps of 0.50, 0.25, 0.125 and 0.0625 voxel pitches with the same
geometry guards. It compares all three silhouettes (source, prior
repair, and fitted repair) on one grid per view. A newly lost ray
must have hit both source and prior repair but miss the candidate.
Recovered rays are reported separately and do not offset a newly
lost patch. An analytic control trades one missing strip for a
different strip of equal size; the local check still rejects it.

Both 0.4 mm raster phases must gain at least two percentage points
of source depth match without worsening common-hit depth P95. The
largest newly lost four-connected patch must be at most 0.64 mm² in
each phase. The first passing cap is recorded, not exported. These
are screening thresholds for this pilot, not production gates, an
exhaustive silhouette check, or a feature-thickness guarantee.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/audit_inward_backtrack.py \
  --source-tree /path/to/checkout --input-root /path/to/objects --output /tmp/fit-backtrack
```

Five of seven host cases had a passing cap, out of 25 examined caps.
For the added sofa input at 0.85 mm voxels, both larger caps distorted
faces; the 0.125 backstep improved the two projected depth matches from
27.5–27.7% to 45.1–45.8% with no new missing rays on these grids.
Projected P95 still exceeded 2.2 mm. At 0.60 mm voxels that sofa was
refused before fitting due to a degenerate baseline face.

The coarser 1.20 mm rib’s 0.50 cap improved depth agreement by over
40 points in both phases but erased a connected patch of up to
7.84 mm². The selected 0.125 cap instead gained 10.4–13.6 points,
with at most 0.16 mm² new connected loss. Its measured distal span
was still 2.38 mm versus 1.20 mm in the input. This is diagnostic
evidence for conservative backtracking, not print or assembly approval.

### Recheck the selected caps on a finer grid

The [finer verification](voxel_inward_fine_check_results.csv) reconstructs
only the five earlier selected caps, without picking new ones. It repeats
the same depth/local-loss screen at 0.2 mm raster pitch across four
offsets. This is diagnostic sampling resolution, not nozzle width.
A generated 0.15 mm strip loss is absent on the coarse canonical grid
but detectable at 0.2 mm.

For the generated ribs only, measure lateral spans in five fixed
distal sections spaced 0.5 mm apart. A span over 0.12 mm from the
original fails this separate screening check. The span is not uniform
wall thickness, and passing either check alone is not print readiness.

```sh
PYTHONPATH=/path/to/checkout/src python benchmarks/audit_inward_fine_check.py \
  --source-tree /path/to/checkout --input-root /path/to/objects --output /tmp/fit-fine
```

All five previously selected caps still pass the projected check on
all four finer grids. That does not resolve dimensional accuracy:
the nominal 0.60 mm rib measures 0.637 mm at all five sections, but
the nominal 1.20 mm rib measures 2.371–2.384 mm and fails the span
check. Neither new thresholds nor fitted geometry were added to the
application or sent to a slicer.

### Rigid tilt of a flat, textured island pair

The [rigid-tilt control](tilted_texture_island_results.csv) rotates the
same flat 48 × 36 × 8 mm solid about model X while preserving its two
6 mm square UV islands, triangulation, and size. At exact beta
`7f5e0d3c`, every orientation still welds to a positive single solid
of 13,824 mm³ within 0.002 mm³. No voxel repair is involved.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_tilted_texture_islands.py \
  --source-tree /path/to/beta --output /tmp/tilted-islands
```

The diagnostic reports both extraction orders at 0°, 5°, 10° and
90° on both grids, and at 15° only on the 0.25 mm grid. At 25°,
45° and 70° it reports no eligible pair on either grid. At those
angles the apparent relief rejection can be triggered by an oblique
view of a perfectly flat surface: the underlying source is unchanged.
The 90° control succeeds using a different axis-aligned view. This
suggests testing locally aligned projection frames before changing
any depth limit. These were in-memory trials, not production
splits, exports, slices, or physical assemblies.

### Reorient a known planar fixture before screening

The [alignment pilot](aligned_texture_island_results.csv) takes the
largest upward triangle normal in this specific panel fixture and
rotates it to +Z without using the generator’s tilt angle. It does
not change the depth threshold or score, and the same UVs remain
attached to the original triangles. After the diagnostic, all parts
are returned to the original model frame and checked directly there.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_aligned_texture_islands.py \
  --source-tree /path/to/beta --output /tmp/aligned-islands
```

All ten runs on the exact beta engine report a pair after alignment,
versus three beforehand. For the returned parts, both extraction
orders along the panel normal had zero measured overlap at 26 poses
per motion and zero overlap with the convex sweep envelopes (40
motions). The largest Boolean difference outside the original
panel was 0.00131 mm³. That is numerical agreement on these inputs,
not exact containment or proof of tolerance on a physical printer.

The largest-upward-face heuristic is deliberately fixture-specific:
it is not a robust way to select an insertion direction on a real
model with paint spread over multiple faces. No product behavior,
release, slicing, or physical validation changed.

### Separate extraction axes for adjacent faces

The [two-face control](multiface_texture_island_results.csv) moves one
6 mm island from the top to a perpendicular side of a 48 × 36 × 8 mm
box. The top and side each carry a separate UV island; the size,
geometry, and paint stay fixed across five rigid tilts. On exact
beta `7f5e0d3c`, probing two grid pitches yields three pairs out of
ten without alignment and ten out of ten with planar alignment.

The aligned trials select one insert from +Y and one from +Z. Treating
both inserts as if they left along the top normal causes a measured
collision on every aligned trial (about 3.92–4.13 mm³ maximum overlap
per trial). With each insert's own axis transformed back to model
coordinates, both orders have zero measured overlap at 26 sampled
poses per motion and zero overlap with their convex sweep bounds
(40 aligned motions). The tolerance and directions here are nominal.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_multiface_texture_islands.py \
  --source-tree /path/to/beta --output /tmp/multiface-islands
```

This checks an orthogonal fixture aligned by a single rigid transform,
not arbitrary angled or curved surfaces. No product code, export,
slicer result, or physical fit was changed or tested.

### Orthogonal views miss valid patches on skewed faces

The [skew control](skew_texture_island_results.csv) shears the same
two-face box in Y as a function of Z, retaining the UVs and a
13,824 mm³ solid host without repair. The two painted face normals
are separated by 90° plus the shear parameter; the side island
stretches along the slope. The test compares the native orientation
with two rigid rotations, one aligning each known face normal to +Z.
These are fixture normals used as an oracle, not inferred directions.

On exact beta `7f5e0d3c`, six shears (0°, 5°, 15°, 25°, 35°, 45°),
two X tilts (0°, 30°) and two grid pitches (0.25/0.4 mm) give 72
diagnostic runs. The native, top-aligned and side-aligned frames
find 5, 10 and 12 pairs out of 24 trials each, respectively.
At 25–45° shear, none of the 36 runs finds a pair. Yet each painted
patch becomes eligible in its own aligned view in all 24 corresponding
top/side runs. Aligning one plane does not make the other plane
axis-aligned. This isolates a screening limitation, not failure of
a joint assembled geometry. The audit did not combine candidates
from different frames, test unlisted orientations, or export parts.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_skew_texture_islands.py \
  --source-tree /path/to/beta --output /tmp/skew-islands
```

### Combine separately aligned cuts on the skewed control

The [local-frame pair audit](local_frame_inlay_pair_results.csv) takes
the cases above with 25–45° shear. It constructs one actual pocket
and insert per known face normal using beta `7f5e0d3c`'s existing
single-inlay carver (0.7 mm cut, nominal 0.25 mm fitting gap).
After mapping both results back to model coordinates, it intersects
the two cut bodies to obtain a host with both pockets. The audit
checks that the host and inserts are positive connected solids,
that the two pocket floors are retained, and that both insertion
orders are clear along the nominal face normals.

All 12 pairs pass the digital check: zero measured static overlap,
zero measured overlap in 26 poses per motion and in all 48 convex
sweep bounds, with less than 0.00001 mm³ measured floor difference.
Duplicating the exact same insert instead of building the second
one rejects all 12 negative controls, with about 25.22 mm³ of overlap.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_local_frame_inlay_pair.py \
  --source-tree /path/to/beta --output /tmp/local-frame-pairs
```

This shows the fixed-frame screening failure need not imply impossible
assembly on this fixture. Candidate normals come from the generator,
the patches are separated, and the sweep is evaluated without lateral
position error. No product behavior, exported parts, slicer results or
physical fit were tested.

### Infer proposal directions from painted first-hit pixels

The [normal-discovery pilot](painted_normal_discovery_results.csv)
uses six opaque axis-aligned views of the original mesh to suggest
local projection frames without receiving fixture normals. It
clusters the first-hit colors into two bins, counts minority
pixels by the hit triangle, excludes grazing/back-facing samples,
and groups directions within 5° of a seed normal. Support is the
maximum projected area in any one view, not a sum over views; groups
under 4 mm² are omitted. These are normal proposals, not patch
identification or fit validation.

On exact beta `7f5e0d3c`, 18 GLBs cover three shears, three rigid
tilt/spin combinations, with and without side paint. At two pitches
(0.25/0.4 mm), per-hit UV sampling finds all 54 expected directions
in 36 runs (0 extra; worst angular error under 0.00001°).
The same geometry using only centroid colors finds none of the
54 directions. A separate coplanar two-island test returns one
direction, not two. Known fixture normals are used only for scoring.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_painted_normal_discovery.py \
  --source-tree /path/to/beta --output /tmp/painted-normal-discovery
```

This is bounded QA on planar, brightly painted fixtures. Visibility
behind other surfaces, curved or rough patches, gradients and multiple
minority colors may behave differently. Proposed axes were not used
to cut or export parts in this experiment.

### Proposed directions do not guarantee a safe corner fit

The [edge-pair audit](blind_edge_inlay_pair_results.csv) feeds the
blind UV proposals into the independent local-frame carver. Wide
controls keep the islands well separated; four edge controls align
their X ranges on the adjacent faces and shift both toward the
shared edge. Setbacks 0, 1, 2 and 4 are texture texels (0.4 mm
each on the top; the side distance stretches with the shear).

With two shears, two rigid poses and two raster pitches, all 40 trials
propose both directions on exact beta `7f5e0d3c`. Six of eight
wide controls and one of 32 edge-near trials pass nominal assembly.
Of the other edge-near trials, 25 fail the single-cut check,
two cut both inserts but overlap at rest (0.064 and 0.170 mm³),
and four do not overlap at rest but lose part of a pocket floor
(0.157–3.078 mm³). Both wide failures occur
in the tilted/spun 45° shear case, before joint fitting. The audit
does not isolate whether in-plane raster orientation or another
part of the carver caused that difference.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_blind_edge_inlay_pair.py \
  --source-tree /path/to/beta --output /tmp/blind-edge-pairs
```

This in-memory QA preserves the construction guards and runs a separate
joint check; it does not change the app or verify any exported parts
or physical prints.

### Rotate the local raster without changing the extraction axis

The [raster-twist audit](inlay_raster_twist_results.csv) repeats local
pocket construction after rotating the local XY raster 0–75° in
15° steps. The input, discovered normal, nozzle parameter, cut depth,
and physical sampling pitch are unchanged. The target normalization
size compensates for the changed bounding-box extent, so the mesh
does not shrink or grow with the rotation. Saved parts are mapped
back into their original frame before joint evaluation. A transform
test checks unchanged scale and axis and recovers the original
vertex positions.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_inlay_raster_twist.py \
  --source-tree /path/to/beta --output /tmp/inlay-raster-twist
```

Across five layouts and both 0.25/0.4 mm pitches on beta `7f5e0d3c`,
13 of 60 trials pass nominal assembly. The wide positive passes all
12 tests, the spun wide negative fails pocket-floor continuity in
all 12, and the edge-touching negative never produces a forward
cut. At two texels from the shared edge, all 12 trials overlap
(0.064–0.325 mm³). At four texels, only the previously passing
0°/0.4 mm case passes; the other 11 lose pocket floor
(0.0065–0.1567 mm³). None of the tested rotations recovers a
previously refused case. This rules out a simple twist-only retry
for these fixtures without loosening guards, not every possible
orientation or shape. No product, slice, or physical change.

### Distinguish missing stock from material lost after cutting

The [floor-attribution audit](pocket_floor_attribution_results.csv)
records the actual floor volume requested by beta's single-inlay
carver, and measures its intersection with the intact and cut hosts.
For pairs where both single cuts pass, it also compares each floor
with its own cut body and with the body after both cuts.
A separate analytic test attributes an exact 4 mm³ deficit to the
source and another 4 mm³ to a later cut.

On exact beta `7f5e0d3c`, five layouts × two raster pitches ×
two twists give 40 individual carves. The eight floor refusals
already lacked 0.00017–0.10428 mm³ of requested floor in the intact
host; the single cut removed at most 0.00000014 mm³ more.
This includes the spun wide fixture and the additional 35° shear,
three-texel near-edge holdout. In 12 of the 24 floor measurements
after joining otherwise valid single cuts, the opposite cut removed
0.00066–3.19764 mm³ that had still been present after the first cut.
These are different failure modes; volume rounding near zero is
reported, not treated as physical accuracy. Single measurements
use that carver's normalized coordinates; joint measurements use
the original model coordinates.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_pocket_floor_attribution.py \
  --source-tree /path/to/beta --output /tmp/pocket-floor-attribution
```

This is diagnosis on synthetic fixtures, not a change to acceptance
guards or a print, fit, or strength test.

### Test a shallower cut without changing core or gap requirements

The [cut-depth audit](shallow_inlay_pair_results.csv) compares
all four combinations of the existing 0.7 and 0.5 mm cut depths along
the two proposed axes. The 0.45 mm insert core, 0.25 mm nominal
gap, and 0.8 mm floor check remain in place. The pair still has to
pass the independent static and swept-volume checks. The recorded
first and second depths follow proposal order, not an asserted
universal preference for either face.

For nominally clear pairs, a 0.2 mm registered first-hit raster from
each proposed axis counts expected blue pixels facing that axis,
blue pixels recovered close to the source depth (≤0.08 mm), and
extra blue pixels on the originally red face. This is a geometric
paint witness for these fixtures, not a global color score or a
check of how the parts will look after printing.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/audit_shallow_inlay_pairs.py \
  --source-tree /path/to/beta --output /tmp/shallow-inlay-pairs
```

Across five layouts and two raster pitches on exact beta
`7f5e0d3c`, fixed 0.7/0.7 mm cuts pass on three of ten conditions.
Trying all four combinations recovers one additional condition:
the existing four-texel control on a 0.25 mm carving raster.
Both passing depth combinations recover 1,890/1,890 blue witness
pixels with 30 extra blue pixels. The two-texel controls stop
overlapping at 0.5/0.5 mm but still lose 0.80–1.82 mm³ of pocket
floor. The new 32° shear/19° tilt/24° spin four-texel holdout
never passes (minimum floor loss 0.25/0.76 mm³ at the two pitches).
This is a narrow alternative for QA, not an automatic fallback,
a production behavior change, a print or physical fit check.

### Slice the recovered shallow pair as separate A1 jobs

The [shallow-pair slicing audit](shallow_inlay_slicer_results.csv)
stages the exact beta `7f5e0d3c` geometry of the previously refused
four-texel/0.25 mm fixture at 0.5/0.5 and 0.7/0.5 mm depths. Only
the QA files are bed-oriented and written. All six STLs reimport
as positive connected solids. Transformed back into assembly
coordinates, both builds still have zero measured static overlap
and zero sampled or convex sweep overlap. Each retains 1,890/1,890
blue witness pixels, with 30 extra blue pixels.

All 16 standalone A1 jobs complete in strict OrcaSlicer 2.5.3 with
Generic PLA, Arachne and no filament changes. Inserts are sliced
without supports; the 0.50 mm inserts retain outer-wall extrusion
on **five layers at the 0.2 mm nozzle** (0.10 mm nominal layers)
and **two layers at the 0.4 mm nozzle** (0.20 mm nominal layers).
The 0.70 mm insert retains walls on seven and three layers,
respectively. Both host models also slice without warnings with
supports on and off; supports add about 0.054–0.074 g per host
job. That does not establish whether supports stay clear of both
pockets. No print, strength, bead width or physical fit was tested.

```sh
PYTHONPATH=/path/to/beta/src python benchmarks/stage_shallow_inlay_slicer.py \
  --source-tree /path/to/beta --output /tmp/staged-shallow
python benchmarks/audit_shallow_inlay_slices.py --orca /path/to/AppRun \
  --presets /path/to/A1-Generic-PLA-presets --staged /tmp/staged-shallow \
  --output /tmp/shallow-slices
```

These files do not use or modify the product's print-bundle export.

### Supports inside shallow, slanted pockets

Toolpath audit on the two staged hosts above, using the same OrcaSlicer 2.5.3
standalone A1 profiles. Eight original jobs were re-read; four more were
sliced with supports enabled and only `bridge_no_support=1` changed. Each
exported project mesh was matched to its input STL and its embedded G-code to
the sidecar. The model and support extrusion centerlines were transformed into
each insert's own assembly frame before clipping against a radius-1.5 mm
cylinder. Its axial span starts 0.06 mm above the nominal floor and ends
0.04 mm short of the opening. The negative-height companion cylinder
(-0.46 to -0.06 mm) is a below-floor control.

* Original supports enabled: the slanted pocket contained **19 support
  moves at 0.2 mm and 9 at 0.4 mm**, for both pocket-depth layouts.
  No model moves entered either core. The top pockets had no support core
  hits. Below-floor model paths were present on all eight top-pocket
  observations and all four 0.2 mm side observations; the 0.4 mm side
  control did not intersect a model path in this narrow band.
* With bridge exclusion, only **one of four** side-pocket readings cleared:
  the all-shallow host at 0.2 mm. That job generated no supports anywhere.
  The mixed host at 0.2 mm retained all 19 intrusions and each 0.4 mm job
  retained all nine. All four reslices had no slicer warning. The recorded
  model extrusion centerlines were identical between all three support
  variants for each layout/nozzle pair.
* Disabling all supports cleared the probe in these four baselines. This
  says nothing about droop or whether those bridges print acceptably. Neither
  bridge exclusion nor no-support is a general recommendation. The probe
  covers only the central cylinder and ignores bead width, wall deformation,
  removal access and tolerances. It does not confirm fit or printability.

With the preceding staged models and original slices kept locally, reproduce
the table with `python benchmarks/audit_shallow_pocket_paths.py --staged
STAGED --sliced ORIGINAL_SLICES --bridge-excluded-dir NEW_SLICES --orca
APP_RUN --presets PRESETS --output shallow_pocket_path_results.csv`.

### Reorienting the host instead of excluding bridge supports

Same two hosts and standalone A1 OrcaSlicer 2.5.3 presets: point the
originally slanted pocket straight up, or point the bisector of the two pocket
normals straight up. Verify that STL vertices return to the original assembly
frame within 0.00001 mm, retain positive closed volume, and re-register the
sliced mesh and both pockets. For each pose and host, slice at 0.2/0.4 mm
with supports on/off (16 new strict jobs).

* **Side-up: 8/8 clean**, with no model or support centerlines in either
  measured core. With supports enabled, 0.2 mm generated exterior supports
  (0.1473–0.1480 g); 0.4 mm generated none. The geometric planar bed-contact
  face area was about 424 mm² and host height rose from 8 to 32.6 mm.
  Relative to the matching supports-on original orientation, time increased
  by about 29 min at 0.2 mm and 14 min at 0.4 mm; estimated material increased
  by 0.93 g and 0.21–0.22 g respectively.
* **Bisector-up: 4/4 refused without supports**, citing an empty first
  layer. This orientation had no planar face on the bed and a height of
  37.8 mm. With supports enabled all four sliced without warnings, with
  zero core hits and 0.2548–0.5313 g support. It is slower and uses more
  material than side-up for these hosts.
* A missing `FEATURE` marker on the first extrusion of a new Orca layer
  is not a new role: the previous marker can remain in effect. The parser
  now retains that state. All 16 pocket readings on the original eight
  jobs were unchanged after the correction.
* Zero central-cylinder hits does not exclude nearby bead contact, nor
  establish first-layer adhesion, overhang quality, surface finish or fit.
  This is a candidate orientation for these fixtures, not a print default.

Reproduce with `python benchmarks/audit_shallow_pocket_orientation.py
--staged STAGED --orca APP_RUN --presets PRESETS --output NEW_DIRECTORY`.
The CSV includes refusals rather than treating them as zero-intrusion slices.

### Bambu Studio cross-check of the side-up result

Eight supported-profile A1 jobs in **Bambu Studio 02.09.02.65**:
two unchanged hosts, two orientations and 0.2/0.4 mm nozzles. Explicit
Arachne, normal auto supports, 30° threshold and extrusion arc fitting off
were read back from every saved 3MF. The two slicer profiles are not
identical. The probe registered the embedded host mesh and verified the packed
G-code hash. All eight jobs were monochrome and warning-free.

* The original orientation reproduced Orca's **19/9 linear support hits**
  in the central side-pocket cylinder at 0.2/0.4 mm, on both hosts. Side-up
  cleared **both** pocket cores in all four cases. At 0.2 mm, side-up still
  generated exterior supports; the 0.4 mm jobs generated none despite the
  setting being on. No model extrusion entered either core.
* Bambu emitted travel arcs and eight support/interface/transition arcs
  across the eight jobs even with arc fitting off. Non-extruding travel
  arcs update the endpoint only; supported extrusion arcs are audited
  independently. For relative-center G17 arcs the chord sagitta is bounded
  by 0.002 mm and accepted endpoint rounding by 0.005 mm. Radial and axial
  probe limits are padded by 0.007 mm for these arcs; none could enter either
  core under that bound. The CSV counts possible arc contacts separately
  from exact linear centerline contacts. Unsupported extrusion arcs fail.
* Side-up increased estimated time by about 27–28 min at 0.2 mm and 13 min
  at 0.4 mm. Estimated filament rose by approximately 0.94 g and 0.23–0.24 g,
  respectively. Those are slicer predictions for these two hosts. No print,
  removal, overhang finish or fit was verified.

Reproduce from the previously staged baseline and side-up STL directories with
`python benchmarks/audit_shallow_pocket_bambu.py --staged STAGED --side-up
ORIENTATION_STAGED --bambu APP_RUN --presets BAMBU_PRESETS --output
NEW_DIRECTORY`.

### Held-out curved pocket volumes, not a center-cylinder proxy

The two previously staged crowned blocks (4 mm at grid 0.4 mm, 5.8 mm
at grid 0.25 mm) have curved inserts in a common STL assembly frame.
On the unchanged, reoriented host meshes, 16 new strict OrcaSlicer 2.5.3
A1 jobs cover pockets up or down, 0.2 or 0.4 mm nozzle, and supports off/on.
The recorded print transforms are inverted before probing. The check clips
each potentially relevant linear extrusion at intersections with the
nominal insert surface, then tests interval midpoints. A positive segment
has an inside midpoint more than 0.02 mm from the insert boundary. This
observes the insert body rather than a small center cylinder; zero positives
does not rule out very shallow contact, bead overlap or registration error.

* **Pockets up:** all eight jobs sliced cleanly, and none generated
  supports even when enabled. No positive model or support centerlines in
  either insert. The 1,728 mm² original planar base remained on the bed.
* **Pockets down, supports off:** all four jobs refused, with floating
  regions and no flat face on the bed. These are refusals, not zero hits.
* **Pockets down, supports on:** all four jobs sliced without warnings, but
  supports entered **both** insert volumes every time. For each pocket
  the probe found 245–356 positive linear support segments at 0.2 mm and
  107–134 at 0.4 mm. A segment count is not a volume, nor an estimate of
  how many supports must be removed. No model extrusion showed a positive.
  The inverted jobs added about 4–15 minutes and 0.946–2.433 g of support
  to the corresponding upright job. There was no physical print.

Reproduce with `python benchmarks/audit_curved_pocket_orientation.py --cases
STAGING_PARENT --orca APP_RUN --presets PRESETS --output NEW_DIRECTORY`.
The staging parent contains both original crown directories and their
adjacent JSON manifests from `stage_uv_island_trial.py`.
