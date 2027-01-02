# Changelog

- Add a tighter continuous sweep envelope that preserves the full Euclidean clearance in staged assembly checks.

- Verify explicit axial removal sequences with continuous clearance in the benchmark.

- Bound source area that conflicts with seated part ownership in the benchmark.

- Verify rectangular registration keys and continuous clearance on a planar color panel in the benchmark.

- Close a selected coplanar color patch inside its host in the planar shell benchmark.

- Conform coplanar source color boundaries on a closed mesh in the optional overlay benchmark.

- Check all part pairs when verifying a reopened 3MF assembly.

- Track source faces in double-precision Boolean diagnostics and verify isolated three-color bunny leg splits.

- Record independent bunny extraction trials and measured color transfer with source-shell ownership.

- Record new bunny body reconstruction, strict corpus and PrusaSlicer control results.

- Report bounded candidate-to-source surface deviation area in the optional body diagnostic.

- Use oriented winding for buried and exposed area in the optional body diagnostic.

- Measure which above-limit candidate samples are visible in the body diagnostic.

- Report the worst candidate-to-source shape samples in the body diagnostic.

- Measure print-scale color for subdivided source face palette assignments.

- Check explicit source face palette assignments in the print-scale benchmark.

- Reject invalid coordinate frames and nonfinite end planes for continuous clearance sweeps.

- Measure a localized print-scale color override inside a specified box.

- Diagnose print-scale color loss on one scene node and list the faces with the most rejected area.

- Refuse diagnostic pockets that clear the paired part but exceed either directed source shape limit.

- Check shape deviation in both directions before an overlap allocation can proceed to extraction testing.

- Measure print-scale palette coverage without requiring an axial cut.

- Optionally bound surface deviation area on islands with above-limit samples in inspect.

- Refine print-scale mip color bounds against a proposed cut and palette.

- Measure conservative atlas color bounds at an explicit surface footprint in the benchmark tools.

- Accept mipmapped faces when fixed material and vertex factors mask all varying texture channels.

- Verify assigned assembly and indexed print colors in the independent bundle audit.
- Gate Windows development ZIPs on independent export checks for 0.2 and 0.4 mm design nozzles, and include a ZIP checksum and source commit.

- Report malformed glTF mesh and primitive arrays as model-load errors.

- Report invalid GLB and glTF asset metadata as a model-load error.

- Report a model-load error when compressed 3MF data cannot be decoded.

- Warn about an existing desktop export ZIP before starting the export.

- Remove the output ZIP after a destination flush or close error so export can be retried.

- Require finite surface distances before certifying a concave buried cap.

- Report an unavailable host surface measurement when an inlay proximity query raises a geometry error.

- Keep the closed-fill voxel candidate when any sampled comparison distance is nonfinite.

- Retain the closed-fill voxel candidate when optional surface comparison raises a geometry error.

- Return a shape-measurement refusal if nearest-surface queries fail during split.

- Keep body diagnostics available when a nearest-surface measurement raises a geometry error.

- Report unavailable directed surface distances as null in body diagnostics.

- Refuse unavailable source-shape measurements before using nearest faces to sample color.

- Reject unavailable source-region color measurements when verifying assembly 3MF export.

- Reuse pocket host components for the single-solid check and refusal diagnostics.

- Report the smallest measurable host component when a pocket cut fails the single-solid check.

- Report component count and watertightness when a pocket cut fails the single-solid check.

- Block an inlay path when its sweep envelope cannot be constructed.

- Block an inlay extraction path when its sweep intersection cannot be measured.

- Require one closed solid for face-prism inlay sweep envelopes before measuring intersections.

- Require a single closed solid for banded inlay sweep envelopes before checking overlap.

- Retry banded pocket unions in double precision when the standard backend raises a geometry error.

- Retry an invalid banded pocket envelope union in double precision before applying the solid and clearance checks.

- Keep assembly extraction results when a geometry backend error leaves an individual blocker path unmeasured.

- Reuse the assembly allocation’s verified seated overlaps when testing extraction directions.

- Preserve unavailable positional overlap in pocket trials and skip cutting when the initial measurement fails.

- Reuse the positional overlap measurement when the joint host ID is above the insert ID.

- Reject unmeasured host removal in individual depth trials and continue ranking the remaining trials.

- Record geometry runtime errors per inlay depth trial and continue the bounded search.

- Report the host-removal budget in each pocket direction record.

- Report unavailable pocket-removal measurements as null in JSON.

- Refuse inlays with unavailable host-surface distances.

- Refuse individual inlays when retained insert core or floor stock cannot be measured.

- Require finite intersection measurements to clear a two-inlay extraction sweep.

- Refuse two-inlay assemblies when final stock loss cannot be measured.

- Refuse a two-inlay assembly if any final pair overlap measurement is nonfinite.

- Reuse axial edge ranges and crossing endpoints when building pocket profiles.

- Skip redundant edge clipping at the two outer pocket band planes.

- Read the host extent directly along the requested axis for clearance travel.

- Preserve the rest of a joint report when the geometry backend rejects a volume in one direction.

- Preserve joint reports when the initial overlap measurement fails.

- Keep joint reports when a geometry runtime error affects one direction.

- Report joint hull failures per direction and continue checking other axes.

- Refuse digital assembly checks with nonfinite overlap measurements.

- Refuse clearance certification if a required overlap measurement is nonfinite.

- Reuse projected insert vertices when computing clearance travel and sweep profiles.

- Reuse stationary blocker conversions during continuous assembly sweep checks.

- Run the geometry-only assembly diagnostic on up to six solid candidates.

- Validate unchanged assembly solids once during overlap allocation.

- Build an assembly sweep envelope only when a blocker needs continuous certification.

- Reuse translated assembly samples across blockers in the same extraction direction.

- Skip mesh copies for assembly samples with separated translated bounds.

- Reuse the seated collision check for each ordered pair across assembly directions.

- Reuse a measured positional overlap for the same ordered pair in joint diagnostics.

- Skip assembly sweep envelopes when swept bounds already separate every group.

- Retry one finer voxel grid when the initial reconstruction fails single-solid validation.

- Try a distinct enclosed direct fill when close-and-fill solid validation fails.

- Identify unreconstructed source groups and their volume methods in assembly and joint diagnostics.

- Reject duplicate or out-of-range joint group IDs before reconstructing meshes.

- Reuse verified pair intersections in the assembly report.

- Set the assembly diagnostic status when direction testing runs.

- Reject invalid joint options before loading the input mesh.

- Add `inspect --joint-direction` for single-axis joint diagnostics.

- Reuse each convex projected band outline across the cut and verification envelopes in joint diagnostics.

- Reuse input checks and the original overlap across all six directions of a joint inspection.

- Extend straight extraction diagnostics to assemblies of up to five solid candidates.

- Add optional first-hit visibility counts for source deviations in geometry inspection.

- Localize high source-to-candidate distances by connected source island in geometry inspection.

- Verify omitted GLB magnification with mipmapped minification when every triangle has fixed UVs and nearest and linear sampling agree.

- Conform a numerical seam with subdivisions on several sides of the same triangle.

- Extend both open rims of a bridge when both satisfy the existing sweep and cap checks.

- Permit a bounded extension on one bridge rim when every other rim is fully buried.

- Keep validated intermediate solids for a pending bridge in the single local repair retry.

- Retry a pending attachment cap against the exact union of overlapping closed supports.

- Repair up to four closed shells with a connected graph of positive volume overlaps.

- Join three closed shells connected by volume overlaps when all contribute exterior volume.

- Keep straight edge subdivisions when capping small convex coplanar gaps.

- Close bounded convex coplanar gaps with more than four edges.

- Accept the bounded finer voxel candidate when both shape errors meet the configured limit.

- Preserve coincident seam repair when shorter segments differ by less than the tolerance from the longer supporting line.

- Check the sweep midpoint for a fully supported cap in a thin concave host.

- Apply bounded rim extension on the retry against a validated joined host.

- Restore `python -m benchmarks.run` alongside the existing benchmark script command.

- Verify bounded planar rim extension into concave hosts with complete cap clearance.

- Verify wrapped NEAREST materials in GLB scenes where other samplers already require the bilinear proof.

- Verify repeat-equivalent clamp and mirror wrapping for GLB scenes with both filters declared NEAREST.

- Run bounded UV wrapping before the mandatory bilinear proof on GLB scenes with mixed material samplers.

- Verify explicit mixed NEAREST and LINEAR GLB filters in either order through the base-level bilinear proof.

- Require both UV mapping and bilinear equivalence for clamp and mirror textures with NEAREST minification and omitted magnification.

- Verify repeat-equivalent clamp and mirror wrapping with GLB LINEAR minification and omitted magnification.

- Verify uniform bilinear contributors for declared glTF LINEAR minification with omitted magnification.

- Certify omitted glTF magnification through uniform bilinear contributors when minification is declared nearest.

- Audit vertex RGB masking at verified GLB texel-center magnification coordinates.

- Audit vertex RGB masking under proven nearest magnification on GLB textures.

- Audit vertex RGB masking on GLB textures with proven uniform linear neighborhoods.

- Prove that covered texels mask varying vertex RGB under declared nearest filtering.

- Audit vertex RGB variation when every texel in the affected texture channel is exactly black.

- Audit textured glTF faces when an exact zero base-color factor masks the only varying vertex RGB channels. Preserve small nonzero material factors.

- Audit textured glTF faces with exactly constant RGB at each triangle’s corners, even when multipliers differ between faces.

- Audit textured GLB colors when all vertices in a texture span share the same RGB multiplier.

- Normalize unsigned glTF vertex RGB multipliers by their component width when sampling textures.

- Decode normalized 8- and 16-bit unsigned glTF UVs before texture transforms and sampling.

- Fix OBJ texture sampling when a tiny negative UV rounds to the upper repeat boundary.

- Add one bounded containment subdivision for small unresolved patches of a buried attachment cap.

- Retry uncovered attachment rims once after validating the joined host from the first set of closures.

- Seat planar attachment rims that graze a convex host within its numerical plane tolerance.

- Give already contained planar attachment rims a bounded numerical inset into convex hosts when cap clearance is insufficient.

- Verify explicit linear magnification of mipmapped GLB textures at fixed face UVs with uniform bilinear contributors.

- Verify nearest magnification on mipmapped GLB materials whose authored UVs are fixed on every triangle.

- Conform coincident seams when the two sides subdivide the same line at different positions.

- Repair several exact T-junctions on the same triangle when each has a unique complete reverse chain.

- Conform fully coincident T-junction boundary cycles without displacing source vertices.
- Conform one-to-many numerical seams before validating every opposite edge pair.
- Verify full attachment caps inside validated concave hosts before exact union.
- Retry a voxel shape refusal once at a finer bounded pitch and retain the unchanged full shape limit.
- Preserve voxel repair detail by preferring a validated fill without closing when both directed shape estimates hold or improve and at least one improves.
- Verify separate clamped edge and interior UV regions in a single GLB primitive under explicit non-mipmapped linear filtering.
- Verify disjoint mirrored UV tiles within one GLB primitive under explicit non-mipmapped linear filtering.
- Verify linear clamp and mirror on a single-texel axis of a varying atlas, including UVs spanning multiple tiles.
- Verify linear glTF clamping when a primitive on one clamped axis samples only a single outer texel coordinate.
- Verify non-mipmapped glTF mirrored sampling between the outer texel centers of a single signed tile.
- Accept explicit non-mipmapped linear clamping on UV axes confined to the interval between the first and last texel centers.
- Verify zero-weight contacts for explicit non-mipmapped linear glTF sampling through bounded exact support clipping.
- Check each periodic copy of an unlike bilinear texel when a UV triangle spans repeated tiles.
- Verify explicit non-mipmapped linear sampling using texel support over each UV triangle, excluding proven disjoint neighbors on diagonal faces.
- Verify linear or unspecified glTF magnification when a zero-scale UV transform selects an exact texel center.
- Check exact texture constancy for single-frame glTF images up to 262,144 pixels, including 512 × 512 swatches.
- Repair can stop a bounded rim extension inside a thin convex receiver when the maximum sweep would pass through it.
- Allow opt-in repair to extend a planar attachment rim into a convex solid within a 1 mm sweep bound and the current shape limit.
- Triangulate simple concave planar caps when repairing fully buried attachments.
- With repair enabled, join two closed shells directly when their interiors overlap and each contributes material outside the other.
- With repair enabled, weld complete opposite boundary pairs across components when their vertices match uniquely within 0.01 mm.
- With repair enabled, join open attachments before voxelization when every closure triangle lies strictly inside an existing convex solid.
- With repair enabled, close small coplanar triangular or quadrilateral gaps before trying voxel repair.
- Report each direction of the sampled shape comparison, including the number of samples above the shape limit.
- Accept valid glTF minification filters when a zero-scale UV transform fixes the sample point and magnification explicitly uses nearest.
- Accept glTF filters on small textures when an authored zero base-color factor masks every varying RGB channel, with constant alpha and the existing geometry checks.
- Reopen STL and indexed 3MF print parts in the independent benchmark audit, with volume checks against matching named assembly objects.
- Count and slice individual indexed 3MF fallback parts in the benchmark, including mixed STL/3MF bundles.
- Require a successful report, a completed plate and a nonempty toolpath before marking a Bambu Studio benchmark slice successful.
- Reject invalid or negative image buffer-view indices before accepting glTF texture colors.
- Verify GLB base-color images in data URI buffers so valid mixed samplers can export.
- Verify small exactly uniform base-color images before using filter and wrap invariance.
- Audit one footprint per face for single-texel images even when UVs span many repeats.
- Accept clamp and mirrored repeat on verified single-texel base-color images.
- Accept valid linear or mipmapped filters for verified single-texel base-color images.
- Stream the final texture audit without rebuilding the temporary cache when the fitting scan exceeds its limit.
- Reuse small completed GLB footprint scans between cut fitting and color verification.
- Skip rows outside each clipped UV column while retaining the original coverage budget and contact checks.
- Reuse per-material texel color conversion and source triangles during GLB coverage checks.
- Preserve texture-derived cut candidates for known colors when the coverage audit must report an additional color.
- Resolve ambiguous texel contacts with exact arithmetic while retaining real tiny color footprints.
- Retain tiny positive-area texel footprints when checking GLB repeat seams for lost colors.
- Preserve authored float glTF UVs across repeat seams and protect nearest sampling from wrap rounding at the last texel.
- Use the glTF row convention on both sides of nearest-repeat boundaries, including materials with identity UV transforms.
- Preserve the glTF top-left row convention across transformed texture previews, fitting and texel coverage.
- Apply per-material KHR_texture_transform to GLB color sampling and the full nearest-repeat texel audit.
- Validate base-color image bytes referenced by buffer views in external glTF buffers.
- Validate the decoded image bytes in glTF base-color data URIs before accepting an export.
- Refuse a GLB print export when the embedded base-color image in the binary chunk cannot be decoded.
- Resolve glTF base-color sampling checks from the active triangle materials. A clamped roughness map can now accompany a supported repeat color map.
- Fit axial cuts using surface UV colors on textured glTF faces, allowing two-color seams to cross triangle interiors.
- Refuse fallback-color print exports when an external glTF base-color image fails to decode.
- Refuse glTF export before scoring if an active base-color texture explicitly uses a non-nearest filter. Label missing filter metadata as a nearest-sampling assumption.
- Refuse print export when a glTF base-color texture references a missing external image.
- Check positive-area nearest-repeat GLB texel footprints and propose axial cuts at separable texture boundaries.
- Before accepting a textured glTF split, probe seven positions per supported textured face. A witnessed color mismatch identifies the face and blocks export.
- Re-imported print parts must retain each oriented triangle at the precision of STL or indexed 3MF.
- Axial export now refuses a split when a connected face-color region loses its required area coverage. The assembled 3MF is independently probed at one surface point per region.

## Unreleased

- Re-import the assembled 3MF to verify part coordinates, colors, solid geometry and overlap before saving the print bundle.

- Reject zero-area faces when validating individual print parts before export and after re-import.

- Test strong axial source color boundaries alongside grid positions to avoid cutting beside an existing color seam.

- Accelerate visible-color rasterization for triangles covering a single pixel while preserving depth ties and UV weights.

- Skip reference-body rasterization during trial ranking. The selected candidate still includes the full report.

- The opt-in coverage selector chooses a verified pair only when it improves registered color and depth matches over the best screened single insert.

- Preserve 3MF coordinate precision when an indexed part replaces STL. A narrow channel can survive re-import at a translated position.

- Added per-part round-trip verification and indexed 3MF fallback when STL cannot retain the topology.

- Added an offline A1 slice-evidence check for a completed single-filament plate and its embedded profile and toolpath metadata.

- Added bounded automatic screening and pairing of local insert locations, and recognition of explicitly identity glTF texture transforms.

- Added a bounded search of two pocket depths with an insert-core thickness guard and retained host-floor validation.

- Added a bounded, opt-in nonconvex translation envelope for inlay pockets, including independent nominal-clearance checks with double-precision booleans.

- Added optional nearest-texel GLB sampling at visible surface hits, plus reproducible synthetic controls and upstream compatibility notes. No third-party code incorporated.

- Added optional piecewise reconstruction of an experimental inlay host, with strict enclosed-cavity checks and a double-precision outer mesh round trip.

- Added a diagnostic six-view repair trial to measure silhouette and depth changes while rejecting disconnected or excessively carved targets.

- Added registered projected color/shape diagnostics for successful two-inlay assemblies, with a monochrome baseline and explicit missing and extra silhouette pixels.

- Added a diagnostic two-inlay trial with a retained stock core and final-host and cross-insert continuous clearance checks.

- Added a visibility-aware color patch diagnostic with opaque first-surface rasterization and nozzle, footprint and relief filters.

- Added optional height-aware clearance pockets with conservative per-slab projected envelopes and crossing-edge interpolation.

- Added a diagnostic clearance-pocket trial that verifies a conservative continuous path for one pair; the standalone synthetic coupon can generate STL test pieces at 0.10–0.40 mm.

- Experimental assembly diagnostics evaluate priority-based overlap allocation, discrete collision witnesses, bounded conservative sweeps, and six-direction extraction sequences without exporting print files.

- Experimental geometry-only inspection separates glTF scene instances, reports open edges and shell counts, and optionally measures per-instance repair and overlap without generating print files.

## 0.1.0-alpha

- Initial offline workflow: model input, limited two-color axial segmentation, solid booleans with Manifold, and separate print parts.
- Export of an assembled standard 3MF, individual STLs, fit coupon, JSON diagnostics and SVG assembly instructions in a ZIP bundle.
- Optional PySide6 interface alongside the CLI.
- GitHub Actions test matrix and an opt-in Windows portable executable build scaffold. A published binary, installer and physical validation are not included in this alpha milestone.
