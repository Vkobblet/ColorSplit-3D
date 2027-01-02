# ColorSplit 3D

**0.1.0-alpha · local preflight for printing colored models without an AMS**

[По-русски](README.ru.md) · [Roadmap](ROADMAP.md) · [Algorithm](docs/ALGORITHM.md) · [Known issues](docs/KNOWN_ISSUES.md)

ColorSplit 3D makes separate printable solids **when a model’s color regions fit a conservative two-part planar cut**. It is not a slicer, an AI painter, or a general solver for decals, eyes and arbitrary islands of color. It does not send models to a server.

Indexed 3MF preserves double-precision coordinates when STL cannot retain the part topology. Check printer-scale feature sizes in the slicer.

With `--auto-inlays --inlay-selection coverage`, the diagnostic compares safe pairs with the best screened single insert on the same registered reference pixels. Its report includes the source pixel count and the gain over that single insert for a selected pair.

When a color boundary follows mesh edges in one axial plane, the split search can place the cut at that boundary. The reported score still uses sampled colors and all geometry checks remain required.

## Quick start

Python 3.11 or 3.12 is the CI target. From a checked-out source tree:

```sh
python -m pip install .
python -m colorsplit --help
python -m colorsplit split ./model.glb --output ./bundle.zip --colors 2 --size 65
```

For the optional desktop window:

```sh
python -m pip install ".[gui]"
python -m colorsplit gui
```

The `split` command works without the GUI extra. `--size` sets the model’s longest extent in millimeters, and `--colors` sets the input palette limit, not the number of parts. Optionally select `--repair` to request bounded voxel repair and inspect the resulting warnings. `--allow-loss` lowers the default sampled color score from 0.95 to 0.55; it does not bypass geometry checks. These are sample-based scores, not pixel-exact measurements. Read the report before slicing.

The CLI returns `0` for an accepted model, `2` for a refused model, and `1` for runtime or input-file errors. A refusal prints the reason but does not write a bundle.

To diagnose a model without exporting anything: `python -m colorsplit inspect model.glb --size 65`. The report groups GLB/glTF geometry by scene-mesh instance (not by material), counts open edges and shells, and checks candidate overlap at rest. Add `--repair-pitch 0.45` to trial voxel closure and measure shape error in both directions. For each candidate, `source_deviation` counts source samples above the default 1.5 mm shape reference and lists up to five connected source islands ranked by that count. Each island is identified by its lowest zero-based cleanup face index and includes its sample count and maximum sampled distance. Samples can fall on internal surfaces. This is geometry-only: it does not check colors, insertion trajectories, or whether the parts are printable. Other formats currently use a single group.

The `candidate_deviation` entry in each reconstructed group counts candidate-to-source samples above the shape limit and reports up to eight of the farthest. Each entry records the point in normalized millimeters and its face index on the reconstructed candidate.

Add `--check-deviation-surface` to bound buried, within-limit, outside-limit and unresolved surface-area fractions on the listed source islands. The check uses oriented solid-angle sums on closed candidates, so opposite-facing contact surfaces cancel. Ambiguous winding leaves the area unresolved.

The same flag reports candidate-to-source area fractions under `candidate_deviation.surface_area_fractions`. It bounds distance over triangle patches and leaves area unresolved when the work budget runs out. The report does not replace the sampled shape check used by export.

Add `--check-visible-deviation` to count above-reference samples that are first hits from any of 26 axial or diagonal directions. Source rays test the cleaned source group, and candidate rays test the reconstructed group. Each sample counts once. The report includes a source count for each listed island and a `first_hit` flag for each listed candidate witness. Each direction of the shape comparison has its own ray work budget. Zero first hits only describes these directions and samples. The check leaves the geometry acceptance threshold in effect.

Add `--check-assembly` to experiment on two to six solid candidates with at most 160,000 faces in total. The diagnostic tries up to eight priority orders for overlap removal, then six straight extraction directions. Overlap allocation validates each input solid and verifies the result of every subtraction. Allocation and extraction checks require finite overlap measurements. Before any extraction test, allocation also compares each final part to its source in both directions using 1,200 surface samples per direction. It retries other priority orders if either p95 exceeds 1.5 mm or a distance measurement is unavailable. The trial reports the sampled distances and rejected orders. Reported post-trim intersections come from the trim validation and use source group IDs. The `assembly_checked` flag indicates that direction testing ran. See the trial results for certification. If a solid is unavailable, the assembly or joint diagnostic names the source group and its volume method. A direction builds its swept envelope only when a blocker passes bounds and sample collision checks and needs continuous certification. Sweep comparisons reuse the converted stationary blocker within the same audit. Directions share one seated collision check per ordered pair. Within each direction, blockers share each translated sample mesh, which is created only when bounds require a collision check. A positive collision-free result requires a continuous swept bound; a path that only passes discrete samples is marked unverified. A zero-overlap trim does not prove a printable clearance or physical fit.

To trial a joint for two source groups, use `python -m colorsplit inspect model.glb --joint 1 2 --joint-gap 0.25` (add `--repair-pitch` only if you want voxel candidates). The first group is carved and the second remains unchanged. The six directions share one validation of the starting pair. Joint checks reuse a successful positional overlap measured in host–insert order. A passing direction verifies continuous pair clearance and compares both parts to their original normalized source surfaces. Both directed p95 measurements must be finite and at most 1.5 mm, with 1,200 samples per direction. A failed shape check retains the pair-clearance evidence and reports the affected distances. The diagnostic covers the selected pair. It leaves neighboring groups, color, wall strength and physical fit unverified. Generate the original calibration STLs with `python tools/make_pocket_coupon.py coupon`.

Add `--joint-direction=-Z` to test only that signed axis. Joint axis, gap and band count are checked before loading the model. The two source-group IDs are checked before reconstruction. Add `--joint-bands 6` to try a height-aware pocket. The thinner axial sections avoid cutting for wide geometry that is already above a given layer. Travel and band construction share one insert projection. The cut and clearance checks share the same projected outline for each band. The continuous gap check requires finite overlap measurements. Each joint direction reports its allowed removal fraction as `host_removal_budget_fraction` (0.08 in the CLI). If a convex hull fails, the report marks that direction `pocket_hull_failed` and continues with the remaining requested axes. Other geometry backend failures, including rejected volumes, report `pocket_geometry_backend_failed` for the affected axis. If the initial overlap measurement also fails on retry, every requested axis reports `original_overlap_unavailable`. The directed shape measurements describe sampled surface deviation.

The read-only `python -m colorsplit color-patches model.glb --grid 0.4 --colors 5 --nozzle 0.4` reports color patches from the first surface in six orthographic directions. It flags patches that are tiny, narrow, on the silhouette, or have too much depth variation for the current design. The views can see the same surface twice and each triangle samples one source color. A candidate is not an insert or a printable part.

To trial two ranked patches together, add `--inlay=+Z:1 --inlay=+Z:2` to `color-patches`. Voxel host repair is opt-in with `--body-pitch 0.45`. This trial checks continuous straight extraction, paired overlap and an 0.8 mm floor under the eroded patch center. It does not certify all wall thicknesses, color fidelity or physical fit, and does not export.

A passing two-inlay diagnostic reports `projected_color_fidelity`: color matches on the same six orthographic grids against the original. A missing part of the silhouette counts as a mismatch, and added pixels are reported separately. This compares quantized source labels, not exact texture pixels or printed filament.

Experimental `python -m colorsplit view-repair model.glb --pitch 0.45 --margin 0.65` compares a repaired solid with a trial constrained by the first-hit depths and silhouettes of six source views. It refuses excess removal or a disconnected result. Registered views can expose changes in silhouette or depth but do not certify hidden geometry, paint or printing; nothing is exported.

For glTF scenes with multiple source groups, an opt-in `--piecewise-body` can refine the experimental two-inlay host. It reconstructs in the original shared coordinates, and only fills tiny enclosed cavities after numerical bounds and geometric containment checks. Any nontrivial detached positive part or invalid outer solid refuses the trial.

The experimental color projection supports `--sample-uv` for opaque repeat-wrapped glTF base textures on TEXCOORD_0 without UV transforms. It resolves nearest texels per visible hit instead of painting a whole triangle with its centroid color. See [upstream comparisons](docs/UPSTREAM_COMPARISON.md) for what was actually tested.

Add `--nonconvex-inlays` to try an expanded sweep built from face prisms instead of convex bands. This can preserve stock inside a concave footprint. The diagnostic budgets the number of triangles and rejects failed booleans; it never silently falls back or exports.

Add up to three `--inlay-depth` values (e.g. `.50`, `.70`, `.90`) to rank depth combinations by host removal. Each passing result must keep 0.45 mm of insert stock under the eroded core as well as the existing 0.8 mm host-floor and clearance checks. These are local digital checks, not a physical strength requirement or guarantee.

The experimental `--auto-inlays` option visits a bounded set of visible regions and tries a two-inlay layout without manually selecting ranks. It screens each region before paired assembly, prefers distinct color labels, and does not export. The search can refuse a model without proving that every possible layout is impossible.

### Input and output

- Import targets: GLB/glTF, OBJ with its MTL/textures, PLY, STL and basic 3MF. What can be preserved depends on the mesh and how the source stores colors. STL has no standard surface paint; do not assume that a normal STL can be split by color automatically. Vendor-specific painted projects and unusual material extensions are not guaranteed.
- The alpha searches for a straight, axis-aligned seam between two main color regions. It uses Manifold mesh booleans for both the solid cut and joining geometry. Cases that do not meet the supported topology or color conditions can be refused, which is an intended result.
- Successful bundles include separate print STLs, a standard assembled 3MF, a fit coupon, a JSON report, and SVG assembly instructions. STL files have no filament color metadata; use the assembly/report to map each part to its spool.

Each part is re-imported before its ZIP is written. If STL loses topology but indexed 3MF preserves it, the print folder uses a single-part 3MF instead and records why in `report.json`. If neither serialization preserves the solid, bounds and volume, the entire export is refused.

## Check the result before printing

1. Compare the assembled 3MF and SVG with the source. Identify the seam and any lost color regions in the JSON report.
2. In your slicer (for example, Bambu Studio with the A1 profile), open the print STLs and put one filament color on each plate. Check orientation, supports, small features and the sliced preview. The assembled 3MF is for inspection and material mapping, not a single-filament print job.
3. Print the supplied coupon in the actual material/profile and dry-fit before printing the model. A nominal clearance is not a guarantee of fit. Then print the parts and check the physical assembly before applying glue.

No physical print, printer compatibility or installation success is implied by a passed geometry check or by the presence of a CI workflow. See [known issues](docs/KNOWN_ISSUES.md) for what the alpha does not cover.

For an existing Bambu Studio CLI result folder, run `python -m colorsplit a1-evidence ./job --nozzle 0.4`. It validates the embedded A1 profile, layer count, one-filament status, package digest, and standalone versus packed toolpath if both exist. A slicer warning is a separate non-passing status. It never runs the toolpath or infers physical fit.

## Develop and package

```sh
python -m pip install -e ".[test]"
python -m pytest -q
```

The [CI workflow](.github/workflows/ci.yml) is configured to run tests on Linux and Windows. A manual run can optionally run the Qt test offscreen, build a portable Windows development artifact, and check that the packaged executable can export a synthetic control. This does not create an installer, tag or GitHub Release. The hosted Windows runner verifies the portable executable offscreen and checks exported control bundles. Clean-machine Windows installation and interactive acceptance are pending. See the [release readiness and verification guide](docs/RELEASE_READINESS.md).

Repository development notes: [AGENTS.md](AGENTS.md) · [Changelog](CHANGELOG.md).
