# Development checkpoint

## Verify the staged cat extraction and isolate the remaining shape refusal

Base commit `44e370b0cf578ffdd0ac57bf108a3279fcdbc742`. Tested implementation `7259c159832beb269f49887f6b5dd1bd06792e7e` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53277045613), [implementation CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53283167628)).

At 65 mm the eight seated cat solids pass the continuous sequence sole −Z (0.10 mm), group 4 +X (0.25 mm), group 5 +Y (0.10 mm), then groups 2, 3, 6 and 7 −Z (0.10 mm). No swept intersection exceeds numerical tolerance. The four downward pockets remove 108.4925 mm³, leave one closed host and preserve its extents. The original-host p95 rises from 1.4790/1.0255 mm after the first three steps to 1.5756/1.2320 mm with all pockets, so the 1.5 mm source shape criterion still refuses the complete trial.

The separate 0.115 mm pocket cuts give forward host p95 of 1.5671, 1.5057, 1.4790 and 1.5671 mm for groups 2, 3, 6 and 7. Group 2 also exceeds the reverse limit at 1.5755 mm. Each of the four three-pocket combinations still exceeds the forward limit. Cutting the four leg pockets at 0.100 and 0.105 mm preserves all seven checks. Host p95 is 1.5587/1.0318 mm and 1.5642/1.0503 mm respectively. The 0.100 mm pockets for groups 2 and 7 still fail forward shape individually at 1.5552 and 1.5587 mm.

Bambu Studio 02.09.02.65 on Linux sliced the isolated keyed sole STL with the A1 profile at 0.2 and 0.4 mm nozzles in 10 and 5 layers, matching PrusaSlicer 2.8.1. Clean Windows 10/11, full-model color and slicer acceptance, and physical A1 fit remain open.

34 targeted tests, 646 full tests and the benchmark CLI smoke check passed on Debian 13.7 with Python 3.12.14, Qt 6.12.1 offscreen and Shapely 2.1.2. A fresh SHA-verified strict run remains at 0/30 native inputs. All 18 LINEAR_MIPMAP_LINEAR inputs return texture_sampling_unavailable. The stacked synthetic control passes independent STL/3MF verification.

## Bound hind-leg ownership and register the isolated cat sole

Base commit `2a24cc6c046ff808decd84aea848749c5c544f42`. Tested implementation `8e2ff3405b4f6bf5bd0ec742931e02e7374ca25b` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53259104476), [implementation CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53276773849)).

The ownership benchmark bounds authored host area deeper inside a seated obstruction than the shape limit minus required clearance. At 65 mm and 0.10 mm clearance, the fixed bunny hind leg blocks at least 0.5612% of the host reference. A 1.35 mm trim still blocks 0.5612%. Combining stock exterior and leg interior witnesses certifies 3.5730% of irrecoverable area for a subtract-only host with that leg seating. That geometric lower bound alone falls short of the 5% shape criterion.

Twelve shallow flank chamfers leave closed host and leg pieces. At most 1 of the 66 original lower-pocket witnesses return to tolerance. The tested shifts of the whole keyed leg preserve its original swatches and lower key seams in the translated geometry. The best forward host p95 is 1.7009 mm, with leg p95 1.2297/1.2297 mm and a whole-assembly forward p95 of 2.0470 mm. The largest recovery is 19 witnesses. All tested variants still refuse the whole-model shape gate. The best host trial keeps the full bounds within 0.000001 mm.

On the pinned cat hind leg, the 0.65 mm sole with two keys of 0.35 mm depth preserves all three closed solids and the original dimensions. The isolated seated p95 against the prepared leg is 3.608e-15/0.7650 mm. The 0.10 mm −Y sweep clears both other leg sections and the bounding boxes of all six static source neighbors. The original fixed-swatch print-scale certificate for the isolated unregistered leg is 95.3453% at 0.4 mm. The new result verifies registration separately.

The keyed sole and its two neighboring segments reopen as three manifold 3MF objects with their original diagnostic swatches and zero seated overlap. Both 8,000-point screens compare the reopened labels to the fixed source bands and require the 1.5 mm shape limit. They match 7967 and 7971 witnesses. PrusaSlicer 2.8.1 generates 10 and 5 layers for the sole STL at 0.2 and 0.4 mm nozzles. Complete cat assembly, Bambu Studio, clean Windows 10/11 and physical A1 fit remain open.

35 targeted and 643 full tests passed on Debian 13.7 with Python 3.12.14, Qt 6.12.1 offscreen and local Shapely 2.1.2. The fresh SHA-verified LINEAR_MIPMAP_LINEAR cohort remains at 0/18. The stacked control passes independent STL/3MF verification.

## Register the bunny panel and qualify the upper-leg guide limits

Base commit `4e371ecdb4406a0663b13373fbfd31c62f65f7ba`. Tested implementation `7ed92369404102e102090e88b3a8b3480b5a9eda` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53253538645), [implementation CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53258775759)).

The registered-panel benchmark adds bounded rectangular keys and verifies the seated and swept result. The successful 0.60 mm bunny panel uses asymmetric keys of width 2.2 and 1.6 mm, length 1.8 mm and depth 0.65 mm. The 0.115 mm cutter avoids the zero-area face seen at 0.101 mm. The separate 0.100 mm check confirms clear continuous −X travel against the receiver, both upper inserts and all four source legs. Both solids remain closed. Seating after a 180° rotation produces 6.7058 mm³ of overlap. Against the pre-pocket stock, receiver p95 is 0.7150/0.1081 mm and the seated shape is 1.137e-14/0.6000 mm.

The receiver and registered panel reopen in one diagnostic 3MF with zero seated overlap and 52 exact RGB witnesses on the panel surface. The receiver retains a display swatch for the geometry check. Against the original source it still exceeds the host shape limit at 1.6169 mm forward p95. The registered panel STL round trip passes. PrusaSlicer 2.8.1 sees two manifold 3MF objects and produces 12 layers at a 0.2 mm nozzle and six at a 0.4 mm nozzle for the panel STL. Bambu Studio, clean Windows 10/11 installations and physical A1 fit remain open.

All twelve tapered upper-leg profiles retain a closed host and pass the numerical seated and downward clearance checks. The profile with the smallest leg reverse p95 gives 1.7000/1.2479 mm for the host, 2.2041 mm reverse for the leg, and 2.0336/0.1422 mm for the seated model. The normal shape rule refuses. The remaining deviation is concentrated in the upper guide recess.

All 93 reverse outliers in the standard leg sample lie inside the original leg. The 26-direction check sees 34 on the separated leg and 0 in the seated model. The area bound verifies 92.8287% within 1.5 mm and 7.1413% above it. 0.0300% remains unresolved.

33 focused and 641 full tests passed on Debian 13.7 with Python 3.12.14, Qt 6.12.1 offscreen and local Shapely 2.1.2. The fresh SHA-verified LINEAR_MIPMAP_LINEAR cohort remains 0/18 strict exports. The stacked control passed independent STL/3MF verification.

## Close a planar bunny panel and bound lower-leg ownership

Base commit `af5754a243e14be3b3327717e2352d910cb68add`. Tested implementation `9fbc8e31fd3edc7b73538db28413c09d545c32a6` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53246981812), [implementation CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53253243710)).

The 8,000-point seed-7301 sample assigns all 66 new lower-pocket failures to central shell 0 inside the keyed leg. At the original seating, 49 points are more than 1.4 mm inside the leg. With 0.10 mm clearance their distance to any disjoint host surface exceeds 1.5 mm. Trimming the leg cap by 1.35 mm preserves 49 such witnesses and lowers the removed host volume from 369.72 to 239.10 mm³. The best host p95 is 1.7557/1.4408 mm, still above tolerance.

The nine open-top leg reliefs preserve the lower keyed seams. The best closed-host trial starts at Z=7.20 mm with a 5.50 mm square relief and p95 1.6169/1.5225 mm. It restores 51 of the 66 baseline above-limit witnesses. The leg reverse p95 reaches 2.7034 mm in that trial, so joint ownership remains open.

The new planar-shell benchmark creates one closed inward shell for a connected coplanar swatch. The rank-four bunny patch spans 408.04 mm² of swatch 0. At 0.60 mm thickness the stock and shell remain closed, and the host-to-pocket comparison gives p95 0.7000/0.0475 mm. The seated stock-shell union gives p95 1.139e-14/0.6000 mm against the pre-pocket host. All sampled color witnesses stay on the shell exterior within 0.000001 mm.

The panel clears the host, both upper inserts and all four seated source legs during an outward −X sweep with 0.10 mm clearance. The STL round trip retains the single shell and the 3MF round trip retains RGB (208, 124, 87). PrusaSlicer 2.8.1 imports the 44-facet manifold 3MF and slices the flat STL panel in six layers at a 0.2 mm nozzle and three at a 0.4 mm nozzle. Mounting the panel and preserving whole-body shape remain required. The larger rank-two patch clips outside its source and still fails swept clearance or host closure at the tested thicknesses.

32 focused and 640 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen with local Shapely 2.1.2. The fresh strict corpus remains at 0/18 SHA-pinned LINEAR_MIPMAP_LINEAR exports. The stacked control passes independent STL/3MF verification. Bambu Studio, clean Windows 10/11 and physical A1 fit for the diagnostic panel remain unverified.

## Conform the bunny color overlay and qualify its indexed geometry

Base commit `09cf4bf42975bb70fb84c59f235fb10ee4cc47a1`. Tested implementation `5ff599d0f8ceabc97b2c0eb3dbfb272e6849003a` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53241696649), [implementation CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53246795224)).

The new optional benchmark triangulates the labeled coplanar graph on every original host triangle. Adjacent triangles share edge nodes. The first closed bunny trial had seven zero-area faces after projection. Leaving the four affected original triangles and their neighbors (14 total) out of the affected color subdivision yielded 4330 faces with consistent winding, no open or overbooked edges and no zero-area faces. The closed overlay preserves bounds and signed volume, with bidirectional p95 below 0.000001 mm against the pre-overlay host.

The resulting body has 6762.75 mm² of assigned surface and 1050.22 mm² unassigned. The retained-host four-point connected check matches 679 subfaces and 60.0833% of full source body area. Uncovered fragments and overlapping swatches remain unassigned. Closed per-color host solids and whole-body qualification remain open.

The solid uses indexed 3MF after STL re-import rejects collapsed topology. PrusaSlicer 2.8.1 recognizes one manifold object with 4,330 facets. The round-trip 3MF verifies geometry with a single display color. The actual per-face swatches are stored in the diagnostic NPZ. No new Bambu Studio, clean Windows 10/11 or physical A1 validation was run.

Thirteen lower-leg directions were tested at 0.10 mm clearance. 12 keep the host closed. The best forward host p95 against the original source is 1.7644 mm. The straight downward direction preserves the clearance checks against both upper shells and all three other legs. It adds 15 above-limit witnesses to the standard forward sample. Of those, 4 are inside the 1.5 mm tolerance after seating the existing parts, and 0 are first hits on the original source. The area audit certifies 94.2808% within 1.5 mm, 5.4232% above it and 0.2960% unresolved.

37 targeted and 639 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen, including both overlay tests with local Shapely 2.1.2. Hosted CI uses the default dependencies. The fresh full SHA-verified run retains 0/18 native strict LINEAR_MIPMAP_LINEAR exports. The stacked control remains the sole strict export and passes the independent STL/3MF audit.

## Verify an isolated keyed leg and diagnose coplanar color seams

Base commit `3f8964d55ee63a7a7f7b49ae6279e3e733bc85de`. Tested implementation `a7168b4e84dd06932aa016e116ac4d3cfac379f9` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53234860036), [implementation CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53241281870)).

Coplanar clipping splits the retained host surface at the source subface boundaries and assigns 6764.38 mm² of stock. It leaves 168.35 mm² of stock and 880.24 mm² of cut surfaces unassigned. The source-side lower bound for certified coplanar overlap is 6703.13 mm² or 65.1581% of full body area. Total surface area changes by 7.6e-11 mm² and signed volume by 1.3e-10 mm³. Both directed p95 values against the unsplit host are below 0.000001 mm.

The initial edge-conformance trial still has 585 boundary and 445 overbooked edges. Six weld tolerance trials also fail solid validation. The shared original-edge registry reduces overbooked edges to 109, while 1,051 boundary edges remain. Of these, 670 are along the original host edges and 381 lie within the original triangles. The color overlay remains a surface diagnostic.

One offset 1.4 × 1.0 mm rectangular key per seam with 0.60 mm height and 0.20 mm radial clearance keeps all three hind-leg parts closed and preserves the assembled dimensions. All five sample sets, including 16,000 points, report both p95 values below 0.000001 mm. Independent area bounds put 100.00% of the source and 95.6491% of the assembled surface within 1.5 mm. Seated overlap and the maximum overlap over 61 samples of each axial lift are below 0.000001 mm³. Exact slice bounds also verify the continuous top-then-middle axial sequence by enclosing every protrusion in the receiver clearance until it exits.

The matching downward whole-leg pocket has a closed host and zero measured seated overlap. Its 0.10 mm sweep has no intersection above numerical tolerance with the host or either upper insert. Host p95 increases to 1.7644/1.2648 mm. The original shape gate still rejects the integrated body.

The assembly verifier now checks all pairs when reopening an externally assembled 3MF with more than two parts. The regression fixture accepts a three-part contact and rejects a collision between parts two and three. The isolated keyed hind leg reopens with three original swatches and 0 mm³ maximum pairwise overlap. The reopened leg matches its fixed palette exactly at all 704 source witnesses. All three print parts pass the STL round trip. PrusaSlicer 2.8.1 recognizes three manifold 3MF objects and generates G-code for all three at both 0.2 and 0.4 mm nozzles. Current strict CLI packaging supports its existing two-part export.

55 focused and 637 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. CI on the implementation passed four Ubuntu and Windows jobs and skipped Windows packaging. The fresh strict run confirms 0/18 on the SHA-verified LINEAR_MIPMAP_LINEAR cohort and independently verifies the stacked control. Bambu Studio, clean Windows 10/11 and physical A1 fit were not checked for the keyed parts.

## Track Boolean face origins and separate three colors on the bunny legs

Base commit `568a05cd3553d4cd9bbb2c29d98dfb4071106561`. Tested implementation `fbdde4a60d4b46cac7bab4c8d3894c91af6b85bc` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53228406451)).

The optional double-precision Boolean now returns operand and triangle ancestry. Tests distinguish the retained stock faces from inward-facing cut-tool faces and cover an empty Boolean result. The tagged symmetric bunny host differs from the untagged host in volume by 2.91e-11 mm³. Its standard directed p95 is 1.6169/0.8900 mm, so the original geometry refusal still applies.

On the tagged host, the nearest-face screen finds 23 wrong-swatch subfaces, all on retained stock, and 16 unassigned subfaces, including five with samples on cut-tool faces. Masking the new walls reduces matched body area from 65.6283% to 60.0551% for the host contribution, with both percentages normalized to the full body. Requiring aligned stock normals at cosines 0.5 or 0.9 gives the same 60.0551%. A total of 11,366 subdivided stock triangles covering 4,684.52 mm² lie within 0.000001 mm of one oriented source subface at every corner. All 23 wrong-swatch subfaces touch at least one such triangle. The color region boundaries still need to be transferred before triangulating the retained surfaces.

The four closed welded legs match all 704 authored subfaces to the fixed swatches with less than 0.000001 mm of sampled deviation. Each has three connected colors and two separate planar 16-edge seams, at Z 2.0211 and 5.9622 mm from the sole. Splitting on the planes forms 12 closed single-color solids with zero seated intersection, volume error and extent error at recorded precision.

One hind leg with paired 0.80 mm pins and 0.20 mm radial clearance retained its extents. Exact staged geometry estimates report seated overlap 6.61859e-15 mm³ and maximum overlap during 61 samples of each upward stage 2.91081e-15 mm³. Reverse p95 is 3.0211 mm, above the 1.5 mm gate. Three smaller trials still refuse, with a best reverse p95 of 2.6215 mm. On that variant all 91 above-limit sampled points are inside the original closed leg and none is visible in the 26-direction screen.

29 focused and 636 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. The base CI passed four Windows and Ubuntu jobs with Windows packaging skipped. An independent STL/3MF control audit passed. The fresh strict run refused all 30 native assets. The 18 SHA-verified LINEAR_MIPMAP_LINEAR inputs all returned texture_sampling_unavailable and produced no bundle.

PrusaSlicer 2.8.1 on Linux produced G-code for all 12 unregistered leg pieces at both 0.2 and 0.4 mm nozzles with generic 0.1 and 0.2 mm layer heights. Bambu Studio, clean Windows 10/11 and A1 physical fit remain unverified for these pieces.

## Test independent bunny extraction paths and source color ownership

Base and tested commit `24eba41c63c9273d235e50ff78a329d51e0b3f54` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53221403035)).

At 65 mm, the 73 baseline visible witnesses more than 1.5 mm from the seated body split into 39 within the +X upper-shell tool and 34 within the −X tool, with no intersection between those witness sets. Of 81 independently steered straight pairs, 62 kept a single closed host and clear 0.10 mm sweeps. The best standard host p95 was 1.5167/0.9215 mm. Its dense forward samples were 1.5652 and 1.5546 mm. It retains source body dimensions and has zero seated and insert-to-insert sweep overlap.

All 81 pairs in the local refinement retained a closed host. None passed the standard forward shape check. The closest pair used tilts of 17.5° and 7.5° and azimuths of −2.5° and 7.5°. Its standard p95 was 1.5005/1.0057 mm. Its two dense forward samples were 1.5158 and 1.5245 mm, both above the 1.5 mm limit.

Of 15 two-segment paths, 14 formed one closed host with clear 0.10 mm sweeps. One joined envelope refused. The best host p95 was 1.5209/0.9530 mm, using a 7.5 mm first segment and a 10° tilt on the second. The result still exceeds the 1.5 mm limit.

On the existing symmetric 15° body, restricting candidate color matches to known source-shell ownership increased the 0.4 mm four-point transfer score from 81.1609% to 85.8944% of body area at the same subdivision. All 480 source subfaces on the two upper shells match one connected patch each. The host matches 920/1116 subfaces and still has 474.57 mm² of unlabeled candidate surface. As fractions of full body area, 7.8072% was color-certified at source and failed the distance test, 2.4747% failed due to missing assignments, and 3.1676% failed with another assigned swatch. Leg transfer, closed per-color parts and complete assembly remain open.

27 targeted and 634 full tests passed on Debian 13.7 with Python 3.12.14 and Qt 6.12.1 offscreen. Prior-head CI passed four Ubuntu and Windows jobs. The Windows package job was skipped. The stacked control passed an independent STL/3MF audit. The strict bunny still refused with texture_sampling_unavailable and emitted no bundle. The last SHA-verified cohort result remains 0/18. The work is diagnostic. PrusaSlicer retains the prior stacked-control evidence. Bambu Studio, clean Windows 10/11 and physical A1 checks have no new evidence.

## Close the remaining bunny body rims

Base and tested commit `b17474ab192a29688b1687d3b3e979e24762e713` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53214569031)).

On the pinned 65 mm bunny, local collars at anchors 345 and 355 reach the central support in 3.00 mm along each mirrored direction toward shell 0. A straight +Y translation reaches in 3.75 mm on both sides. All 13 padded cap triangles per rim fit inside the host in the passing cap checks. The trials use the prior anchor-266 collar and retain the production 1 mm limit.

With opposed paths tilted 15° and 0.10 mm clearance, the host and both upper shells are closed solids. The assembled body preserves extents within 0.00000063 mm and measures 1.0940/0.1414 mm directed p95. Seated overlap and sweep-to-other-insert overlap are zero. The host sweep residual is at most 2.86e-14 mm³. Host p95 is 1.6169/0.8938 mm in the standard sample. The two 8,000-point forward host samples give 1.4608/1.4574 mm. Independent area bounds certify 95.0241% of the source host and 95.5328% of the reconstructed host within 1.5 mm of their counterpart. The standard sampled gate still refuses.

The standard forward host sample has 65 points above 1.5 mm. None is on either new rim. 21 are first hits on the original source in the 26-direction screen and lie outside the seated three-solid body. Of those, 21 lie in the upper-shell sweep tools, 15 lie in the uncarved stock and 18 stay more than 1.5 mm from the seated body surface.

Six additional mirrored azimuth trials keep the 15° tilt. At +10° azimuth, the number of the 89 baseline visible witnesses still outside and above 1.5 mm falls from 73 to 49, but both dense forward host p95 values rise to 1.6169 mm. Three azimuth trials split the host. No trial meets both the shape and clearance criteria.

At 0.4 mm, the four-point body color transfer screen reaches 81.1609% of source body area after 2 candidate subdivisions. 1215/1596 source subfaces match a single connected color patch. 460.99 mm² of candidate surface has no label in the screen. The prior fixed source-only bunny score is 99.4636% across all five nodes. Leg transfer and printable color separation still need verification.

The fresh SHA-verified strict run refused all 30 native models, including all 18 with declared LINEAR_MIPMAP_LINEAR and omitted magnification. All 18 returned texture_sampling_unavailable. The only export, a stacked synthetic control, passed independent STL/3MF verification. A single opaque atlas becomes spatially constant at the coarsest level, so a print-scale color reference is necessary to qualify a multicolor result on these inputs.

PrusaSlicer 2.8.1 on Linux generated G-code for both control STLs at 0.2 and 0.4 mm nozzle sizes with generic 0.1 and 0.2 mm layer heights. At each nozzle size it recognized two manifold 206-facet objects in the assembly 3MF. New Bambu Studio, clean Windows 10/11 and physical A1 results remain unavailable.

385 focused and 634 full tests passed on Debian 13.7 with Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Windows and Ubuntu test jobs passed at the base revision. Windows packaging was skipped. The reconstruction and new measurements were run outside the application.

## Close the bunny rim at anchor 266 locally

Base and tested commit `d5f1a1dcbe8022436ccbdeebc0f9353a25a63afc` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53207575729)).

At bunny anchor 266, the unshifted planar cap has 15.22659 mm² total area. The local area bound certifies 9.54423 mm² inside the host and leaves 5.68236 mm² unresolved. Each unshifted padded triangle prism has positive exterior volume. All three cap triangles certify inside at +Y 0.25 mm. The existing sweep declines because the original rim starts inside or on the host. An explicit diagnostic collar at that depth restores assembled body extents within 0.00000063 mm.

Carving 0.10 mm envelopes with opposite lateral extraction paths gives a closed host at forward/reverse p95 of 1.5049/0.8776 mm. With mirrored 10° tilt, the host p95 is 1.4107/0.8192 mm in the standard samples and forward p95 is 1.5183 and 1.4942 mm in two independent 8,000-point samples. The seated three-solid union reaches 1.1570/0.1436 mm against the complete body. Seated and insert-to-insert overlap are zero. Sweep-to-host residuals are at most 2.0e-14 mm³ at 10°. Shape remains unresolved at the 1.5 mm limit. With a 140,000-triangle refinement cap, the independent forward area bound at 10° certifies 94.7506% within 1.5 mm and 4.9988% above it, leaving 0.2506% unresolved. The bounds still straddle the 95% requirement.

After adding the collar, six of fifteen vertices on each rim at anchors 345 and 355 are outside and farther than the 1 mm extension limit. The worst witness on either rim is 2.9597 mm from the host. Both stock repairs refuse. The central shell at anchor 0 is the closest other body shell at all 12 witnesses. The nearest alternative shell is at least 6.3783 mm away, so the original neighboring body shells supply no closer support at those vertices.

136 focused tests and 634 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Windows and Ubuntu test jobs passed at the base revision. Windows packaging was skipped. The 65 mm stacked control at 0.4 mm passed independent STL/3MF verification. Native bunny export refused with texture_sampling_unavailable and produced no bundle. Native strict texture exports remain 0/18. The experiments ran outside the application. Clean Windows 10/11, Bambu Studio, PrusaSlicer and physical A1 checks were not rerun.

## Localize bunny shell repair and clearance

Base and tested commit `483f6c9a9329c5b81e07b31d3f010a690908a8ee` ([PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53186781040)).

The 50 above-limit witnesses on cleaned anchors 60 and 106 belong to closed upper body shells. All were inside the voxel body and farther than 1.5 mm from any original leg. Each shell overlaps the central body by about 490.817 mm³, and the two shells do not overlap each other. Exact union of four closed shells gives one solid. The bounded repair also retains three of six open attachments (152, 190 and 228). The partial exact body has p95 of 2.9873/0.000001 mm against the complete body reference. Anchors 266, 345 and 355 remain open. The rims at 345 and 355 are planar and only 9 of 15 vertices enter the support at the best tested 1 mm offset. The planar five-vertex rim at 266 still fails the full-cap proof although all endpoint vertices enter.

On the partial exact host, carving 0.10 mm envelopes for both original upper shells produced one closed host and zero seated overlap. Opposite lateral directions +X/−X clear the tested envelopes within numerical tolerance and give host p95 of 1.5542/0.8778 mm against the corresponding partial host reference. The reunited parts measure 1.1835/0.1483 mm against the complete body, with a 0.9645 mm loss in the Y extent because three attachments are still absent. The candidate remains local. The all-level texture check continues to refuse the native input.

50 targeted and 634 full tests passed. The Debian 13.7 environment used Python 3.12.14 and Qt 6.12.1 offscreen. Base CI succeeded. The 65 mm stacked 0.4 mm control independently passed STL/3MF verification. The native bunny refused with texture_sampling_unavailable and emitted no bundle. Native exports remain 0/18. Application code was unchanged. New slicer, clean Windows and physical A1 evidence remains unavailable.

## Bound potion relief limits and check bunny source colors

Base and tested commit `ba483fd3eaceb4a596076d189880702ffef4305c` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53178476269)).

On the fixed 0.10 mm potion cavity, the floor contributes at least 3.7326% of total host area beyond 1.5 mm and the ceiling contributes another 2.5785%. The other triangles contribute less than 0.00001 percentage points in this bound. On the original insert, at least 240.998 mm² of the lower disk and 401.540 mm² of the upper disk are farther than 3 mm from the host reference. By the triangle inequality, each such fixed original point has no common point within 1.5 mm of both it and the host reference. This excludes a local correspondence for those source points and leaves independent sampled gates in effect.

Vertical relief of 0.35, 0.75 and 1.20 mm preserves three closed solids, exterior dimensions and the continuous upward travel bound. The host area certified beyond 1.5 mm rises to 9.8872%, 10.5678% and 11.3365%, respectively, from 6.3111% in the matched control. Radial relief of 0.35 or 0.70 mm and the combined relief fail single-solid host closure and leave more than 23% of host area beyond tolerance. All modified host candidates fail. The rebuilt control p95 was 1.9112 mm versus 2.3442 mm in the previous reconstruction. Its independently bounded error area was unchanged, so the comparative decision does not depend on the triangulation-sensitive sample.

The pinned 65 mm cube-pets bunny with eight fixed print-scale swatches certifies 99.4507% at 0.2 mm and 99.4636% at 0.4 mm on its five source nodes. The method subdivides 86 source faces once. Four leg nodes certify essentially all area and the body certifies 99.3440% at 0.4 mm. These results qualify the source assignments used in the print-scale diagnostic. Production still applies the all-level texture gate.

The 0.45 mm bunny repair yields plausible leg geometry and body p95 of 3.5347/0.4176 mm. Four body-leg intersections measure 379.16–379.36 mm³. All eight tested assembly allocation orders still refuse shape. The 399-face cleaned body has ten islands and 59 open edges. Of 127 above-limit body witnesses, 25 each lie on the islands anchored at faces 60 and 106. The 26-direction source-group visibility probe finds zero first hits. The area check remains unresolved under its current budget.

27 targeted and 634 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows jobs passed at the base revision and Windows packaging was skipped. The 65 mm stacked 0.4 mm control passed independent STL/3MF verification. The native bunny refused with texture_sampling_unavailable and no bundle. Native strict texture exports remain 0/18. Application code was unchanged. No new clean Windows, slicer or physical A1 check was run.

## Measure potion cavity deviation and verify extraction

Base and tested commit `d8d7efefd9c14ff79c8e92009960dc2ffaae1449` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53171490741)).

The 0.10 mm gapped potion host reproduced reverse p95 of 2.3442 mm. All 71 standard and 536 dense above-limit points lie on the cavity wall. They are within 1.5 mm of the retained island and none was a first hit on the seated union in the 26 tested directions. The unsplit gapped host has the same failure class, with reverse p95 of 2.4088 mm. Conservative area bounds already put 6.3111% of the rejoined host beyond the 1.5 mm reference and leave 0.7711% unresolved. The seated three-solid union independently has forward/reverse p95 of about 0.000001/0.1000 mm and all reverse area bounded within 1.5 mm. The host shape criterion remains a refusal.

For 0.05, 0.10 and 0.20 mm gap trials, continuous axis-aligned Minkowski bounds for 70 mm travel with 0.001 mm XY padding returned empty intersections for the cap relative to the insert and then the insert relative to the base. The cap stays on the upper side of the split plane during its lift. This models the stated straight sequence at the checked scale. Mechanical fit remains unverified.

Use the fixed eight-swatch source assignment and the known host and insert lineage to label the three reconstructed solids. The four-point screen matches 88.0398% certified source area at the original triangulation. After one geometry-preserving subdivision, all 368 host subfaces and all 112 island subfaces match their label and a single connected candidate component, restoring the 97.0685% source color score. A second subdivision does not improve the score. About 827.2 mm² of host surface remains unlabeled after the first subdivision. This is a sampled color-transfer check with five connected host colors and four connected insert colors. Printable part separation still needs qualification. The four local `potion-gapped-*` probes and JSONL results are in the release-baseline directory referenced by NEXT_STEPS.md.

27 targeted and 634 full tests passed on Debian 13.7 with Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows test jobs passed at the base revision. Windows packaging was skipped. The 65 mm stacked control at 0.4 mm passed independent STL/3MF verification. The native potion still refused with texture_sampling_unavailable and produced no bundle. Native exports remain 0/18. Application code was unchanged. No new clean Windows, slicer or physical A1 tests were run.

## Map potion colors to connected patches and open the buried insert

Base and tested commit `ca0936671c01c75ab779480da702049969cae67f` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53157728777)).

The SHA-pinned 65 mm potion maps to nine edge-connected source components across eight fixed swatches. The closed source island anchored at cleaned face 54 contains 28 original faces and 112 conforming subfaces in four color components, with no edge connection to the other five. All island area meets the fixed-label print-scale color bound on the original surface. The closed 0.52 mm repaired mesh has 140 faces. Four-point nearest-patch matching assigns seven candidate components. It matches 22 of 112 island subfaces, for 76.7546% of total source area both color-certified and sample-matched to a single candidate component. Geometry-preserving subdivision to 560 faces recovers nine components and 86 island subfaces, reaching 85.7833% of total area. Subdivision to 2,240 faces does not improve that result. Forward p95 stays 2.3759 mm and the 95% transferred color target remains open.

Direct island subtraction preserved the insert shape (both p95 about 0.0000015 mm) and zero seated overlap. The host failed single-solid closure, had reverse p95 of 6.2950 mm and blocked all six sampled insert translations at 0.05 mm. Five horizontal host splits opened a sampled upward sequence but left four near-zero-volume shells in the lower host. Cutting the host with a box-expanded island and splitting it at z = 42.9200 mm produced three closed solids for 0.05, 0.10 and 0.20 mm expansion radii. No overlap was measured at seating or at 11 positions for the cap and then the insert along +Z. At 0.10 mm, the cut removes 86.0324 mm³ beyond the insert and the recombined host has the best reverse p95 at 2.3442 mm, above 1.5 mm. Continuous extraction, color ownership after separation and physical fit remain unverified. No native bundle was emitted. The local probes and JSON results use the `potion-connected-*` and `potion-anchor-*` names in the release-baseline directory in NEXT_STEPS.md.

27 targeted and 634 full tests passed on Debian 13.7 with Python 3.12.14 and Qt 6.12.1 offscreen. All four hosted Ubuntu and Windows test jobs passed on the base revision. Windows packaging was skipped. The 65 mm stacked control at 0.4 mm passed independent STL/3MF verification. The native potion still refused with texture_sampling_unavailable and no bundle. Native exports remain 0/18. Application code was unchanged. No new clean Windows, slicer or physical A1 results were collected.

## Separate cat joint limits and certify potion patch colors

Base and tested commit `db96110aa8e5716ea41a350aca3e698d5bec7e9b` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53150767369)).

Matched dense body points show baseline p95 of 1.8822/1.7903 mm and tapered p95 of 1.7999/1.7528 mm for the two seeds. The taper recovered 9 and 6 above-limit points and added none. Source faces 91 and 92 account for 160 and 136 retained exceedances. Those points were within tolerance on the raw repaired and pre-allocation stocks. All 487 and 468 retained body exceedances were inside the assembled candidate by oriented winding and had no first hit from the 26 tested source-union directions. The tested leg reverse baselines measured 1.4841 mm. All 402–429 above-limit reverse samples per tapered leg and seed were on new taper surfaces. A 0.05 mm step with a 0.025 mm Lipschitz margin excluded a shared point within 1.5 mm of both sources in 98 of 100 tested columns over z = 6.0–11.5 mm. One column had a feasible midpoint and one stayed unresolved. This is a pointwise local result and does not replace either p95 gate.

Resumed native texture work on the SHA-pinned 65 mm potion. With the same eight print-scale swatches, one label per 120 source faces certifies 94.0368% of area at both 0.2 and 0.4 mm footprints. One four-way subdivision on 48 source faces raises fixed-label coverage to 97.0685%, with 2.4414% outside tolerance and 0.4901% unresolved. This step certifies texture agreement on the assigned source surface. It does not construct separate printable solids. At 0.52 mm repair pitch the candidate still fails its forward shape p95 at 2.3759 mm. Strict native exports remain 0/18.

44 focused and 634 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows jobs passed at the base revision and Windows packaging was skipped. The 65 mm, 0.4 mm stacked control passed independent STL/3MF verification. The native cat still refused with texture_sampling_unavailable and no bundle. No new slicer, clean Windows or physical A1 evidence was collected. Application code was unchanged.

## Fit a source-guided taper on the cat leg interface

Base and tested commit `cf00b6f9ee142b2fb8555794edf86de917c0e4ea` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53144118745)).

The pinned cat group-7 rectangular control reproduced body p95 of 1.4744/1.5860 mm and leg p95 of 1.5890/1.4841 mm. The clip created 74 new above-limit source-leg witnesses. Faces 28, 37 and 7 accounted for 32, 13 and 11 points. The mean of the new witnesses was (4.8169, 0.7897) mm in the XY plane, compared with (8.3111, −0.3805) mm for the previous reverse body witnesses. A taper toward the leg-loss region preserved additional leg material. The best single-leg trial used x = 8.35 mm, depth 1.43 mm and slope 0.34. It reached body p95 of 1.4744/1.5190 mm and leg p95 of 1.4893/1.4841 mm, with both changed solids closed, zero seated overlap above 0.00001 mm³, unchanged extents, five clear insert envelopes and no group-4 envelope overlap. The body reverse check still exceeds 1.5 mm.

The mirrored group-6/7 taper at x cap 8.35 mm, depth 1.36 mm and slope 0.34 passed the standard directed checks. Body p95 was 1.4744/1.2688 mm and both legs were 1.4841/1.4841 mm. All 13 solids were closed with unchanged assembly extents, no seated overlap above 0.00001 mm³ and all five insert envelopes clear. Seven translations per modified leg between 0.15 and 20 mm along −Z found no overlap after omitting the five inserts and group 4. This is a discrete check of a conditional sequence. At 8,000 points, body forward p95 was 1.7999 and 1.7528 mm on two seeds, and the leg reverse worst cases were 1.5730 and 1.5757 mm. The dense checks therefore refused the candidate and it was not promoted. The unchanged application continued to refuse the native cat export.

44 focused and 634 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Base CI passed four hosted Ubuntu and Windows jobs and skipped packaging. The stacked synthetic control at 65 mm and 0.4 mm passed independent STL/3MF verification. PrusaSlicer 2.8.1 produced G-code for both control STLs with a 0.4 mm nozzle and 0.2 mm layer height. The native cat still refused with texture_sampling_unavailable and produced no bundle. Native strict exports remain 0/18. No new Bambu Studio, clean Windows or physical A1 evidence was collected.

## Attribute compact joint outliers and transfer buried leg stock

Base and tested commit `037a9f20122223a313f030c3fc81d1e673a292cc` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53136856513)).

On the pinned compact cat key at 65 mm, the standard reverse seed reproduced 1.6929 mm and 65 of 1,200 samples above the 1.5 mm gate. The leg cutters accounted for 57 (15, 12, 11 and 19 from groups 2, 3, 6 and 7). The key and socket accounted for four, tail for three and one point was unmatched at 0.00001 mm. On the same mesh, seed 4637 at 8,000 points measured 1.3208 mm with 370 above-limit samples. Legs accounted for 334, distributed 87, 84, 82 and 81. No standard or first dense outlier was a first hit on the assembled union from the tested 26 directions. The dense distribution does not support treating group 7 as a unique geometric cause. The additional second-seed visibility pass was stopped to bound runtime. Its earlier distance-only result remains in the previous checkpoint.

The first group-7 trial transferred a clipped volume inside the pre-cut gray stock from the leg to the lower body. All five variants left both changed bodies closed, their combined assembly extents unchanged, no seated overlap above 0.00001 mm³ and all five checked insert envelopes clear. With the clip capped at x = 8.25 mm and depth 1.25 mm, the body passed at 1.4744/1.4379 mm but the leg failed at 1.9403/1.6239 mm. With x = 6.25 mm and depths 0.75 and 1.25 mm, the leg passed at 1.4841/1.4841 mm while the body failed the reverse check.

Six intermediate clips with x caps of 6.75–7.75 mm and depths of 1.10 or 1.25 mm also preserved the seated and insert checks. The lowest worst directed p95 was 1.5890 mm at x = 7.25 and depth = 1.25 mm (body 1.4744/1.5860 mm, leg 1.5890/1.4841 mm). No variant passed both shape checks. The joint dimensions and production acceptance remained unchanged.

44 focused and 634 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows jobs passed at the base revision. The 65 mm stacked 0.4 mm control independently verified its STL/3MF bundle. The pinned native cat still refused with texture_sampling_unavailable and emitted no bundle. Strict native texture exports remain 0/18. No new clean Windows, slicer or physical A1 evidence was collected. Application code was unchanged.

## Refine reverse surface area and expose diagnostic bounds

Base `13c03804708c0e1556b5dc9ac6c75344f3ded524` ([base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53131581503)). Tested `9158330d55c1fbc3d0da3c87140688123fc2383c` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53136300845)).

On the pinned 65 mm cat with a 1.0 mm radius and protrusion, adding source faces nearest the patch vertices at the original refinement budget reproduced the 94.8959% lower bound. Refining the largest remaining patches raised it to 95.0792% within 1.5 mm, 4.3772% above and 0.5436% unresolved. The implied within-limit area interval is 95.0792–95.6228%. A paired run on one fixed reconstruction produced standard p95 of 1.4793/1.6929 mm, dense reverse values of 1.3208/1.4541 mm and the same area interval. The earlier 1.8712 mm result used a separate reconstruction of the same dimensions. The standard reverse check refused both. The diagnostic geometry run produces no printable export.

The optional inspect surface check now reports candidate-to-source area bounds. It checks patch centers and nearest source faces from the centers and vertices, uses largest patches first when limited by the query budget, and reports unmeasured area as unresolved. It does not participate in production acceptance. The stacked control inspected with 0.85 mm repair reported unresolved area on both groups and independently verified its strict STL/3MF export. On the native cat, the diagnostic certified all candidate area for groups 2–7 and left 80.41% unresolved for the voxelized body under the CLI budget. The native cat still refused with texture_sampling_unavailable and emitted no bundle. Strict native exports remain 0/18.

44 focused and 634 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows jobs passed with Python 3.11/3.12. Packaging was skipped. No new clean Windows, slicer or physical A1 evidence was collected.

## Verify compact cat keys against the sampled shape gate

Base and tested commit `a7140d4a8fdf5bd672b7cf4b4ae67bf9c78c7a4c` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53125060774)).

Tested four compact pin variants on the SHA-pinned 65 mm CC0 cat. The 1.0 and 1.25 mm radii used 0.75 and 1.0 mm protrusions. All four kept 13 closed parts, five unobstructed 0.10 mm insert envelopes, 0.25 mm guarded clearance and the modeled 0.8 mm socket wall bands. No seated intersection or change outside the joint envelope exceeded 0.00001 mm³. At radius 1.0 mm and protrusion 0.75 mm, reverse p95 was 1.3174/1.3470 mm on the two 8,000-point seeds. The lowest standard reverse p95 among the compact trials was 1.7850 mm at radius 1.25 mm and protrusion 0.75 mm. Every standard forward p95 was 1.4793 mm. All four refused at the existing 1.5 mm limit.

The reverse-area diagnostic used centroid distances with a patch radius bound, then bounded each remaining patch against a single convex source triangle using its vertex distances. At a 1.0 mm protrusion, the 1.0 mm radius certified 94.8959% within 1.5 mm, 4.0002% above and 1.1039% unresolved. The 1.25 mm radius certified 94.8259% within, 4.0711% above and 1.1030% unresolved. Both area intervals straddle 95%. The tighter geometric bounds corroborate sample sensitivity and do not establish a passing shape gate. The checked candidates were withheld from slicer and extraction qualification. Strict texture exports remain 0/18.

43 focused and 633 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. The 65 mm stacked control at 0.4 mm passed independent STL/3MF verification. Base CI passed four hosted Ubuntu and Windows test jobs. Windows packaging was skipped. Application code was unchanged. Clean Windows, slicer and physical A1 checks for the compact joint remain unverified. The probe scripts and JSONL are in the cat-allocation-guard directory referenced in NEXT_STEPS.md.

## Measure shallower and narrower cat registration keys

Base and tested commit `6ed8a03eb1908735cae8c0544894371aea9010dd` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53118608634)).

On the SHA-pinned 65 mm CC0 cat, tested seven pin protrusions from 0.5 to 3 mm with a 2.5 mm radius. All cases retained 13 single closed solids, seated intersections below 0.00001 mm³, five unobstructed 0.10 mm insert envelopes and the modeled 0.8 mm radial and back wall bands. No exterior volume change above tolerance was found outside the joint envelope. The 1,200-sample reverse p95 still exceeded 1.5 mm throughout the sweep. Independent reconstruction of the nominal 3 mm geometry had the same face count and area as the original yet changed the sampled percentile. Dense repeats on broad 0.5 and 1.0 mm pins bracketed 1.5 mm. The unkeyed control measured 1.1905 and 1.2780 mm reverse p95 on two 8,000-point seeds.

The second sweep tested 1.5, 1.75 and 2.0 mm radii with 0.75–1.5 mm protrusion. The 1.5 mm radius and 1.0 mm protrusion had the best worst-case dense reverse result of 1.4711 mm across seeds 4637 and 7301 (1.4711/1.4210 mm). It kept the 13 solids, 0.25 mm guarded pin clearance, wall bands, outer seam and five insert envelopes. Its standard directed samples were 1.4793/1.7131 mm, so the 1.5 mm shape gate still refused it. No trial was promoted. Full extraction, mechanical strength, slicer behavior and physical fit remain unverified.

43 targeted and 633 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows test jobs passed at the base revision with Python 3.11/3.12. Windows packaging was skipped. The 65 mm stacked control at 0.4 mm passed independent STL/3MF verification. The native cat CLI still returned texture_sampling_unavailable with exit 2 and no bundle. Native strict exports remain 0/18. This run changed the checkpoint and kept application code unchanged.

## Trace opposite contact crossings and fix diagnostic occupancy

Base `232f9bb6f3b3b0bdf49f6600f5936e5d4a316b6b` ([base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53111992788)). Tested `b06167d8661491e9d3cc206635c3f64aa03ef726` ([draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53117776014)).

On the cat source face 92 witness at 2.5379 mm, the mixed assembly union produced entering and leaving intersections at the same distance to within 2e-15 mm. The section trace found similar opposing pairs at the gray seam before cleanup and in the cut lower section after cleanup. Collapsing close hits to one changed parity on 5/30 mixed and 17/60 baseline rays. Retaining oriented crossings gave net +1 on all six directions for all 15 retested points.

The optional surface-area diagnostic now uses oriented solid-angle sums on positive closed meshes. Opposing contacts cancel and non-unit, nonzero winding stays unresolved. On the pinned 65 mm cat, all 86 mixed and 94 baseline above-limit source-to-assembly samples returned inside winding. This is sampled evidence for the assembled volume. Whole-assembly and per-part distance limits still apply. The native CLI still refused with texture_sampling_unavailable at 0.4 mm and produced no bundle. Native strict exports remain 0/18.

Of 104 reverse body outliers on the mixed re-cut, 63 touch the four leg cutters, 24 the key or socket and five the tail. Twelve have no cutter match at 0.00001 mm. On the cleaned baseline, all 75 reverse outliers match a cutter: 52 leg, 22 key or socket and one tail. Neither set has a first hit on its assembled union across 26 directions. These sampled visibility results do not establish unmeasured exterior fidelity.

43 body and assembly tests, six targeted occupancy and deviation tests, and all 633 full tests passed on Debian 13.7 with Python 3.12.14 and Qt 6.12.1 offscreen. All four hosted Ubuntu and Windows test jobs passed. Windows packaging was skipped. The 65 mm synthetic control at 0.4 mm independently verified its STL/3MF bundle. No new clean Windows, slicer or physical A1 evidence was collected.

## Check candidate visibility and cat assembly occupancy

Base `827a21763ebccb19ade6655274c1c06dc48798da` ([Draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [base CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53104812118)). Tested `c6358f576f0dc7d7b982fced9ac3858424d42ce3` ([CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53111562203)).

The opt-in inspect visibility audit now measures candidate-to-source samples on the candidate mesh. It reports a first-hit count and flags for up to eight existing witnesses, with separate source and candidate ray budgets. This diagnostic leaves strict color and shape acceptance in effect.

For the 65 mm cat, the mixed direct re-cut had 86 source samples above 1.5 mm and the cleaned baseline had 94. The initial containment classified 84/86 and 91/94 inside, respectively. There were four and eight disagreements between containment and the nearest-surface sign. None of the initially outside points was a first hit from the 26 fixed or two local face-normal directions. Six additional ray directions found conflicting parity on four of five retested mixed witnesses and eight of ten retested baseline witnesses. Direct triangle intersection reproduced every hit count for all 15 retested points. The ambiguous points remain unresolved, and the shape gates still reject both assemblies.

19 focused and 632 full tests passed on Debian 13.7 with Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows test jobs passed with Python 3.11 and 3.12. Windows packaging was skipped. The 65 mm stacked 0.4 mm control passed independent STL/3MF round-trip verification. The native cat inspect diagnostic measured all seven groups, with zero candidate outliers before assembly. Native texture exports remain 0/18. This run added no clean Windows, slicer or physical A1 evidence.

## Fit the cat leg interfaces independently

Base `f363d528bc9d4e74f03d3e27e95ac71683c4dad6` ([Draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53080742358)).

On the SHA-pinned CC0 cat, the cleaned 65 mm baseline reproduced 13 closed solids, no seated overlap above 0.00001 mm³, and five unobstructed 0.10 mm insert paths. Body p95 reproduced at 1.4793/1.9152 mm. The individual sweep scans overlap-height fractions 0.50–0.80 and plane tilts 0 and ±0.25, retaining the first passing fraction per tilt. No already-trimmed leg had a passing option. Raw leg stock yielded three passing planes for each leg. All 81 combinations reported overlap and exceeded both shape comparisons. The best body p95 was 1.2450/2.0671 mm. The best whole-assembly p95 against the concatenated source groups was 1.9904/0.8401 mm.

Subtracting the four fitted leg solids directly from both gray sections and removing the three detached remnants produced 13 closed solids with no seated overlap above 0.00001 mm³ and five unobstructed 0.10 mm insert sweeps. The mixed plane settings were 0.65/+0.25, 0.62/+0.25, 0.62/−0.25 and 0.62/−0.25 for groups 2, 3, 6 and 7. Body p95 worsened to 1.4793/3.0187 mm. The horizontal re-cut also failed shape and the seated intersection check returned 8.6421 mm³ after rebuilding the largest component, despite reporting no intersection before the rebuild.

For the mixed direct re-cut, whole-assembly p95 was 2.1413/0.8401 mm against the concatenated source groups. Of 86 forward samples above 1.5 mm, 0 were first hits from the tested view directions. Reverse samples had 0 first hits out of 15 above 1.5 mm. This sampled visibility probe does not certify occlusion. The strict CLI on the same GLB at 65 mm and 0.4 mm still returned `texture_sampling_unavailable` with exit 2 and no bundle. The 18-input native export count remains unchanged. No geometry candidate was enabled for export.

18 focused and 631 full local tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. Four hosted Ubuntu and Windows test jobs passed for the base revision. Windows packaging was skipped. The real cat build has no new slicer or physical A1 evidence. The probe scripts and JSONL are in `../colorsplit-verification/release-baseline/cat-allocation-guard/`.

## Localize reverse shape errors on the integrated cat

Base `fe83f34de62c1518a57b3417edb32da087bfcab6` ([PR #223](https://github.com/Vkobblet/ColorSplit-3D/pull/223), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53074558022)). The reverse body diagnostic reports the count and up to eight farthest sampled points, with positions in normalized millimeters and their reconstructed face indices. A synthetic regression checks strict threshold comparison, stable ranking and the output limit.

The 1.6689 mm seating candidate had 65 of 1,200 reverse samples above 1.5 mm. 36 of those samples lie on the four leg cutter surfaces and two lie on the tail cutter. 27 samples have no cutter contact under the numeric tolerance used in this probe. The isolated keyed body has only 11 above-limit samples and reverse p95 of 0.4734 mm when compared in the same frame. The seeded comparison is saved under `../colorsplit-verification/release-baseline/cat-allocation-guard/`.

18 focused tests and all 631 local tests passed on Debian 13.7 with Python 3.12.14 and Qt 6.12.1 offscreen. All four hosted Ubuntu and Windows test jobs passed for `78b149892ac827f7bda52df2b439342a0c59056c`. The packaging job was skipped. The synthetic stacked control at 65 mm and 0.4 mm passed independent STL and 3MF verification. [Draft PR #224](https://github.com/Vkobblet/ColorSplit-3D/pull/224) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53080182817).

Complementary planar leg cuts were swept across five overlap-height fractions from 0.60 to 0.80. None passed closure and shape together. Fraction 0.60 passes sampled body shape at 1.274/1.228 mm, while all four legs exceed the 1.5 mm gate at 1.910 mm. Fraction 0.70 passes all four leg shape checks at 1.433 mm, while the body's reverse p95 is 1.718 mm. The lower section has 32 connected components in all five trials.

The +X group 4 clearance cut alone creates three detached components totaling 0.2953 mm³. For these components the separating-axis probe found separation from all nearby original source triangles. The tail and four seated leg cuts each leave the lower section as one solid when applied in isolation. Tilts of ±0.25 at fraction 0.70 pass the sampled leg shape checks and worsen body reverse p95 to 2.011–2.337 mm.

The refined −0.25 tilt at fraction 0.62 passes all leg shape checks, with a maximum p95 of 1.4651 mm, but leaves 32 lower-section components and body reverse p95 of 2.1881 mm. Deleting the three detached group 4 remnants in the original seating trial yields 13 closed solids. Seated intersections stay below the 0.00001 mm³ measurement tolerance, and all five small inserts have a clear sampled extraction in application −Y at a 0.10 mm margin. Body p95 is 1.4793/1.9152 mm, still above 1.5 mm in reverse. This was a local probe. Full assembly, target slicers, clean Windows 10/11 and physical A1 tests remain unconfirmed. All 18 strict mipmapped exports still refuse.


## Check the keyed body with the leg and tail allocation

Base `7e745848d6df113f6de33d9a025fbcd3b7eb8097` ([PR #223](https://github.com/Vkobblet/ColorSplit-3D/pull/223), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/53067256531)). The isolated keyed gray sections were registered to the existing leg and tail allocation. Seating subtraction removed positive pair overlap. The lower gray section failed the single-solid test, and its assembled body directed p95 values were 1.4793/1.6689 mm. Opening the four −Z leg paths with 0.25 mm swept envelopes cleared those paths and increased body p95 to 1.6591/2.2495 mm. The 0.25 mm facial insert and eye insert envelopes also reported mutual contacts when the other parts were fixed. Neither integration candidate passes the existing shape gate.

An unpadded +X sweep of group 4 intersects the first yellow insert by 0.06592 mm³, so that order has a witnessed geometric collision. The five small inserts have zero measured intersection against group 4 in their own sweeps with 0.10 mm clearance. The small inserts can therefore precede group 4 in this pairwise test. At 0.25 mm, the corresponding paths encounter mutual envelope contacts. The all-part sequence remains unverified.

Applying the insert pockets and pin to the already allocated host instead of cutting the keyed host afterward also failed. The stock provides the pin anchor and socket wall, and the five inserts close individually. Both gray sections retain fragments, and reverse shape p95 is 1.7328 mm with zero seated overlap. The two approaches establish a lower-body shape and closure blocker.

29 focused local tests passed on Debian 13.7 and Python 3.12.14. The full Ubuntu and Windows CI results apply to the unchanged code on the tested PR base.

The local comparison is in `../colorsplit-verification/release-baseline/cat-allocation-guard/colorsplit-cat-key-integrated.jsonl`.

## Measure color below source-face resolution

Base `120b88e21d3bc538bbfc92e52b1a9f27030329e2` ([PR #222](https://github.com/Vkobblet/ColorSplit-3D/pull/222), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52954149573)). The print-scale benchmark accepts a four-child midpoint subdivision in a source face label. Each child carries its own swatch index or unresolved assignment. The measurement preserves original face texture density and weights children by area. The RGB bounds apply to the supplied assignment. The cat probe uses normal-ray samples to propose that assignment.

Three subdivision levels reach 89.21%/89.11% color certified against the sampled labels at 0.2/0.4 mm. The largest unresolved faces are 137 and 138. Projecting the original triangles in +Z finds 97.94 mm² of unresolved area already covered by other original faces in that direction. The diagnostic still counts those faces in total area. Normal-ray labels are sampled ownership.

The 0.10 and 0.25 mm flat gray section gaps keep all seven pieces closed and produce their nominal axial clearance. They remove 184.75 and 461.96 mm³, respectively. The reverse directed p95 against the source rises to 13.52 and 12.86 mm because the gaps expose interior faces. Neither candidate passes the 1.5 mm shape limit.

Five subdivision levels reached 90.994% and 90.898% at the 0.2 and 0.4 mm footprints. At 0.4 mm the diagnostic rejected 4.365% and left 4.737% unresolved. These bounds qualify the sampled labels. The 95% assembled color target is still open.

Six focused tests and all 630 local tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. All four Ubuntu and hosted Windows CI jobs passed on Python 3.11 and 3.12. The stacked 65 mm control at 0.4 mm passed independent bundle verification. [PR #223](https://github.com/Vkobblet/ColorSplit-3D/pull/223) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52962646368)
On the five-level labels, source faces 137 and 138 still have 46.45 mm² unresolved. In the +Z projected comparison, 26.01 mm² is occluded in both meshes, 10.40 mm² only in the original, 3.80 mm² only in the assembly and 6.24 mm² in neither. These numbers diagnose directional visibility and do not change the all-area score.

A 2.5 mm radius internal pin spanning 3.0 mm into the upper section, with a 2.8 mm radius socket and a closed external seam, gave seven closed parts and unchanged overall extents at three tested centers. The center at X=0 and Z=0 yielded bidirectional body p95 of 0.4364/0.5139 mm and 2.25e-14 mm³ seated overlap. A circumscribed envelope for 0.25 mm radial pin clearance had zero measured intersection with the upper section. The five insert sweeps remained clear against the gray sections. Physical registration and fit remain unverified.


## Verify fixed source face colors

Base `bd1fe236e583a28be0dd2c1850d7530229f3122f` ([PR #221](https://github.com/Vkobblet/ColorSplit-3D/pull/221), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52922105356)). The mip benchmark accepts one palette index per original source face. A null assignment counts as unresolved area. The reference certifies the supplied swatch per face and reports excluded and unresolved fractions using the existing RGB bounds.

A single declared cat body assignment using 6e7085, ffc356, 4d505e and 7e8298 confirms 95.254% and 95.161% at the 0.2 and 0.4 mm footprints. Three dark contour extrusions at 1.2 mm depth produced separate closed inserts. The two yellow eye sweeps had at most 3.31e-16 mm³ overlap after adding the dark inserts. The upper body failed the single-solid condition, so the candidate remains experimental. The fixed assignment measures source colors before geometric attribution. Local reproduction data is under `../colorsplit-verification/release-baseline/cat-allocation-guard/`.

Six focused tests and all 630 local tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. The four hosted Ubuntu and Windows jobs passed on Python 3.11 and 3.12. [PR #222](https://github.com/Vkobblet/ColorSplit-3D/pull/222) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52929340573)

At 1.2 mm dark insert depth, removing one 0.000434 mm³ remnant with no source triangles overlapping its expanded bounds leaves seven closed bodies. Cutting the combined +Z envelopes into the two gray sections keeps all seven closed at both 0.10 and 0.25 mm dark gaps, with no new fragments, unchanged extents and zero seated overlap. At 0.25 mm the five measured sweep intersections are at most 2.37e-15 mm³ across all blockers. Body p95 is 0.4364/0.4640 mm. These checks cover the insert paths within the isolated body assembly. The join between gray sections and other model parts remain open.
The assembled-surface screen used four normal rays per original triangle. It hit 998 of 1,100 samples within the distance band and accepted a face label only when all four agreed. It assigns 205 of 275 faces. The atlas bounds certify 50.52%/50.42% at 0.2/0.4 mm, reject 1.67%/1.76% and leave 47.81%/47.82% unresolved. A mixed or missed sample marks its entire face unresolved. This sampled attribution is a diagnostic, so the 95% assembled color target remains open.

PrusaSlicer 2.8.1 generated G-code for all three inverted dark inserts at 0.2 and 0.4 mm nozzles, with 0.1 mm layers. The first insert produced 23/22 layers and the other two produced 15/15. In the original orientation the first insert had no extrusions on its first layer. The stacked export control independently reopened as a verified STL/3MF bundle.


## Validate clearance frames and measure the eye pockets

Base `c9bfcdaf6961d32bd7fbe12a0db0656f1177c0cf` ([PR #220](https://github.com/Vkobblet/ColorSplit-3D/pull/220), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52914235992)). The double precision sweep now rejects invalid frames and nonfinite end planes. A scaled XY frame had narrowed the nominal sweep of a 2 mm solid to 0.75 mm. All 75 targeted tests passed.

On the 65 mm cat, 1.2 mm eye inserts with a 0.25 mm +Z gap have zero measured seated overlap and at most 1.20e-15 mm³ swept overlap against the two body sections and the other insert. Both body shape p95 measurements remain below 0.45 mm. All 1,200 sampled rays per eye patch hit the intended insert. The upper section fails the single-solid check, so the trial does not qualify the assembly. Probes and results are in `../colorsplit-verification/release-baseline/cat-allocation-guard/`.
At 0.25 mm gap the two eye projections each cover the 85.556 mm² source patch to within 6e-9 mm² of numerical error. The reference bounds certify the yellow swatch over both patches at 0.2 and 0.4 mm. Four gap values (0.10 to 0.25 mm), three seam positions and insert depths of 0.65 to 2.4 mm all leave upper-body fragments in the tested configurations. At the base seam and a 0.25 mm gap, the 12 fragments total 0.0261 mm³. Isolating the largest upper solid gives four closed parts with zero measured seated overlap, unchanged body extents and 0.439/0.444 mm directed p95. Convex hull separation then ruled out source-triangle contact for all 12 fragments in this fixture. For triangle and fragment pairs with overlapping bounds, the smallest measured separating margin was 0.30618 mm. The cleared body after fragment removal is a subset of the cut body, so it preserves the checked eye sweep. The complete body color partition and remaining extraction sequence still need qualification.

All 18 SHA-verified native inputs still refuse with texture_sampling_unavailable. The synthetic stacked control reopened without overlap at both nozzle sizes. PrusaSlicer 2.8.1 sliced both control STLs and reopened the assembly 3MF.

630 full local tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. All four Ubuntu and hosted Windows CI jobs passed. [PR #221](https://github.com/Vkobblet/ColorSplit-3D/pull/221) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52921229520)


## Measure local inset color on an axial seam

Base `8cdb8481fcb462782baab3aeb52a195075d11fc8` ([PR #219](https://github.com/Vkobblet/ColorSplit-3D/pull/219), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52907553009)). The print-scale diagnostic now assigns a fixed override swatch to the part of a selected node inside a box, keeping the axial palette outside it. Barycentric clipping certifies surface area without centroid-only decisions. A synthetic control verifies that the inset plus the remaining area sum to one, including faces lying on the box and the axial plane.

Five local box trials on the 65 mm cat body each split the repaired volume into three closed solids with zero measured seated overlap. The best front inset, from (−17, −3.4, 29.8) to (17, 4, 31) mm in centered glTF coordinates, uses 6e7085 and reaches 90.60%/90.52% at 0.2/0.4 mm, compared with 89.17%/89.09% for the base seam. The best brow inset reaches 90.37%/90.29%. None qualifies the 95% target. The probe reports are in `../colorsplit-verification/release-baseline/cat-allocation-guard/`. Native export behavior is unchanged.

A single four-swatch assignment to whole source faces certifies 95.25% and 95.16% at 0.2 and 0.4 mm before geometry. Its 48 shared seam edges separate 15 surface components after welding seams. The two yellow eye patches are planar and each has a single 24-vertex boundary enclosing 85.556 mm². Extruding their measured contours at depths of 0.65, 1.2 and 1.8 mm produces four closed solids including two body sections. Maximum seated overlap is at most 4.84e-7 mm³. At 1.2 mm the two inserts are about 90.91 mm³ each. PrusaSlicer 2.8.1 produced 17 layers at 0.1 mm layer height for each isolated insert at both nozzle sizes. The full per-face color partition still needs solid geometry, and the inset candidates still need a verified clearance and extraction path.

Six targeted and 627 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. CI passed on Ubuntu and hosted Windows with Python 3.11 and 3.12. The stacked 65 mm GLB independently reopened its STL/3MF bundle with zero overlap. [PR #220](https://github.com/Vkobblet/ColorSplit-3D/pull/220) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52913806992)

## Localize excluded color at proposed seams

Base `24f806ac42b90db9a8ed8a99ad662db83c2e3b58` ([PR #218](https://github.com/Vkobblet/ColorSplit-3D/pull/218), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52885391856)). The print-scale benchmark can select one scene node while retaining the source model center and scaling. With a fixed palette, it can list the faces with the largest definitely rejected surface area.

On the SHA-pinned cat at 65 mm, a sample-ranked trial per world axis favors centered glTF Y on both the body and rear-left leg. At body Y = −4.8284 mm, the 6e7085/7e8298 pair certifies 89.17%/89.09% at 0.2/0.4 mm. At leg Y = −27.8441 mm, the reverse pair certifies 88.85% at both footprints. Both Y trials split the respective repaired input volume into two positive watertight solids with zero measured seated overlap. These are isolated geometry trials without joined parts, clearance or extraction checks. At the leg sole, source faces 40 and 41 contribute 64.20 mm² of definitely rejected surface; the body has mirrored contributors around Y = 14–16 mm. A full-width third slab on the body at centered glTF Y = 12, 14 or 16 mm worsens certified coverage to 69.13%, 72.33% or 74.83% at 0.4 mm. All three slab trials have zero measured seated overlap, confirming that a more localized seam is needed for this palette. Native export is unchanged. Raw probes and results are in `../colorsplit-verification/release-baseline/cat-allocation-guard/`.

A third swatch (4d505e) on a closed sole raises the isolated leg result to 96.47% at 0.50 mm, 95.72% at 0.60 mm and 95.35% at 0.65 mm, at both footprints. A 0.70 mm sole gives 94.96%. All four trials produce three closed solids and zero measured seated overlap. PrusaSlicer 2.8.1 generated six 0.1 mm layers from the flat 0.65 mm experimental sole at both nozzle sizes. This validates isolated slicing. Fitting the sole and exporting the original cat remain unresolved.

Five targeted and 626 full tests passed on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. CI passed on Ubuntu and hosted Windows with Python 3.11 and 3.12. The stacked control at 65 mm and the 0.4 mm design nozzle passed independent bundle verification. [PR #219](https://github.com/Vkobblet/ColorSplit-3D/pull/219) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52907112848)

## Require source shape after a clearance pocket

Base `3e19997c827ce8ec1d8a4ee5c6d4f8d1bfb0dd57` ([PR #217](https://github.com/Vkobblet/ColorSplit-3D/pull/217), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52877658322)). The pocket diagnostic now checks both parts against their normalized source surfaces after confirming continuous pair clearance. It preserves the pair clearance evidence and refuses when either directed sampled p95 exceeds 1.5 mm or a distance is unavailable. A synthetic 40 × 20 × 20 mm host has a collision-free channel that removes only 2.86% of its volume but produces a reverse p95 of 7.735 mm. The CLI still reports pair geometry only.

On the SHA-pinned 65 mm cat, group 4 overlaps the partly allocated host by 19.0885 mm³ out of 25.5885 mm³. Its center is 0.1755 mm from the first host surface along −Y. The existing pocket solver certifies the isolated original 1/4 pair at a 0.85 mm repair pitch, with host p95 0.7889/0.7667 mm and zero swept overlap. With the four leg interfaces and the 0.45 mm host, −Y removes 66.214 mm³ at 0.25 mm gap and eight bands. The swept envelope is clear against all five other parts, but host p95 rises to 1.4790/1.8236 mm. A face-prism pocket removes just 44.533 mm³ in the same direction and still fails at 1.4790/2.1313 mm. The best +X trial at a 0.10 mm gap reaches 1.4790/1.5274 mm. +Y crosses a neighbor and +Z disconnects the host in the banded trials. The fixture, probes and JSON are under `../colorsplit-verification/release-baseline/cat-allocation-guard/`.

The follow-up at 70% leg overlap height and the same 0.45 mm host pitch admits an exploratory +X face-prism pocket at a 0.25 mm gap. Seven solids meet the sampled shape test. The host p95 is 1.4790/1.0370 mm, all remaining parts are at or below 1.4842 mm, and maximum seated overlap is 5.4104e-6 mm³. The pocket removes 76.921 mm³ over 30.350 mm of travel, with zero swept-envelope overlap against the host and all other groups. It certifies the first extraction step only. With group 4 out, all four legs report envelope contact in −Z and group 5 has a witnessed −Z collision with the host.

The four previously tested RGB swatches certify 59.06%/59.09% at 0.2/0.4 mm when assigning exactly one swatch to each original scene node. Even choosing the best possible one from those four swatches per node, certified exclusion gives a maximum possible coverage of 70.19%/70.20% under this assignment. The earlier 99.50%/99.40% bound freely selects a swatch per patch. It cannot qualify the seven single-color parts without new color seams.

Code commit `1351408938a5ca2bf621d11ff0b51a80e43ed9d4` passed 87 targeted and 625 full local tests on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. GitHub CI passed on Ubuntu and hosted Windows with Python 3.11 and 3.12. Both stacked GLB bundles independently reopened two watertight parts and zero overlap. PrusaSlicer 2.8.1 generated 405 and 276 layers from the separate STLs at each nozzle diameter (0.2 and 0.4 mm, 0.1 mm layers), and its CLI recognized both manifold components in assembly.3mf. This run supplies no physical A1 or fresh Bambu Studio qualification. [PR #218](https://github.com/Vkobblet/ColorSplit-3D/pull/218) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52884790779)

## Guard shape during assembly overlap allocation

Base `e1b9e4f9289125c3041b220f495f7ff49b939c95` ([PR #216](https://github.com/Vkobblet/ColorSplit-3D/pull/216), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52868884589)). A collision-free Boolean trim could proceed to extraction testing with large surface loss. The audit now tries another priority when either directed sampled p95 against the original normalized source exceeds 1.5 mm or a measurement is unavailable. It reports the measurements or nulls and skips extraction when all priorities fail. The extraction cap remains six solids.

At 65 mm and 0.85 mm repair pitch, the licensed cat's seven prepared solids have a maximum directed p95 of 0.789 mm. The allocation-only probe refused all eight priorities. Six removed or disconnected a solid, and two exceeded the host's shape limit. The best guarded order measured 1.663/2.131 mm. Each of the four leg cuts tested in isolation passed the host bound, but their combined cut measured 1.663/2.057 mm. A separate probe placed groups 4 and 5 first and tried all sixteen ways of prioritizing the legs relative to the host. None met the limit on all parts. The probe scripts and JSON are under `../colorsplit-verification/release-baseline/cat-allocation-guard/`.

In the follow-up, four shared horizontal interfaces at 70% of the overlap heights and a finer 0.52 mm host pitch preserve seven single solids. The maximum seated overlap is 3.8594e-6 mm³. The host p95 is 1.5529/0.8419 mm and all other groups stay at or below 1.3566 mm. Common radial plane tilts at 0.85 mm pitch did not pass. At 0.45 mm host pitch and 80% overlap height, all seven solids pass the sampled shape gate: host p95 1.4790/1.0378 mm, at most 0.9894 mm on other groups and maximum seated overlap 7.4805e-6 mm³. Group 4 collides with the host at sampled positions in all six axial directions. This candidate has no verified clearance or complete extraction sequence.

Code commit `809853a45f3be31e12e3ffaa5e9a334abd28bc3f` passed 40 targeted tests and the full 623-test suite on Debian 13.7, Python 3.12.14 and Qt 6.12.1 offscreen. CI passed on Ubuntu and hosted Windows with Python 3.11 and 3.12. The two-color stacked control at 65 mm independently reopened two closed solids at both design nozzles (0.2 and 0.4 mm), with zero seated overlap. The pinned cat still refuses strict export with texture_sampling_unavailable. [PR #217](https://github.com/Vkobblet/ColorSplit-3D/pull/217) · [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52876854951)

## Compare print-scale palettes without a cut

Base `61dc64998229894b1389ff5ba0fe0b0c1c950a9d` ([PR #215](https://github.com/Vkobblet/ColorSplit-3D/pull/215), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52831444162)). The print-scale diagnostic now compares a fixed palette without a spatial cut, reusing its existing subdivision bounds. Opposite synthetic stripes share the same axial coordinates: the fixed cut certifies 50%, the unconstrained pair certifies 100%, and a missing swatch is still excluded. Strict export is unchanged.

The potion certifies 58.09% with two centroid-proposed colors without a cut and 98.64% with eight at both footprints. The pinned Kenney cat certifies 65.49%/65.48% with two and 99.50%/99.40% with four at 0.2/0.4 mm. At 65 mm and 0.85 mm pitch all seven cat groups yield solids within the 1.5 mm directed shape limit (highest p95 0.789 mm). The complete assembly audit stops at its six-solid limit. Single joint 1/2 at -Z, 0.25 mm gap and eight bands passes with 626.344 mm³ removed and zero measured seated and swept overlap. The other five joints and complete extraction order remain unresolved.

Matched SHA-verified candidates reach at least 95% certified area at both footprints on 0/16 models with two colors, 3/16 with four and 16/16 with eight. Two skinned models are outside the static reference. These are candidate-specific palette bounds, not exports. The cat's reverse priority 7,6,5,4,3,2,1 yields seven solids after removing 2191.378 mm³ with maximum seated overlap 1.2622e-6 mm³. The trimmed host fails shape with directed p95 values 1.663 and 2.605 mm; all other groups remain within 1.5 mm.

Run `python -m pytest -q tests/test_mip_bounds.py`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aexperiment%2Fcompare-mip-palettes)

## Bound deviation across complete island surfaces

Base `0b9ba0dce0a71884a01b2b19986c1966bd003a35` ([PR #214](https://github.com/Vkobblet/ColorSplit-3D/pull/214), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52822182945)). The optional inspect surface audit bounds patch distances and containment using subdivided triangle enclosures. It reports buried, within-limit, outside-limit and unresolved area for islands with above-limit samples. Budget exhaustion preserves unresolved area. Shape acceptance and export are unchanged.

At 65 mm and 0.52 mm pitch, the potion island at clean face 54 is 17.87% certified buried, 36.58% within 1.5 mm, 0% certified outside beyond the limit and 45.55% unresolved. A separate double-precision Boolean difference leaves 0.000667 mm³ outside the candidate, so full burial remains unproved. For the potion's centroid-proposed palette DD684F/AAB0D0 and centered glTF world Y cut at -12.1875 mm, both footprints certify 52.54% of surface area, exclude 46.69%, and leave 0.77% unresolved. This tests one axial candidate and supplies no export.

Run `python -m pytest -q tests/test_body_audit.py`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aexperiment%2Faudit-deviation-surface)

## Refine mipmap bounds against an axial palette

Base `867a071b0664627f00c19c1293fb41616951bed2` ([PR #213](https://github.com/Vkobblet/ColorSplit-3D/pull/213), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52811585465)). The read-only mip diagnostic clips a proposed axial cut and recursively subdivides only color-ambiguous pieces. It tightens bilinear bounds at cell boundaries, accounts for adjacent mip levels and includes nearest magnification when the sampler leaves it possible. The strict exporter is unchanged.

At 65 mm, shield palette CA704E/7D8198 and centered glTF world Z offset -3.1906802379162174 mm, refinement from depth 0 to 5 reduces unresolved area from 13.91% to 0.86% at either footprint. The final area is 53.19% within RGB tolerance and 45.95% necessarily outside for this candidate. This is one centroid-proposed palette and cut, not an optimized global bound. At 0.85 mm voxel pitch the CC0 potion bounded interface repair has source-to-prepared p95 1.796 mm against 1.5 mm. Parrot and panda measure 3.545 and 8.851 mm. The chest exceeded the 55 s diagnostic limit.

At 0.52 mm the potion's bounded interface candidate has source-to-candidate p95 of 2.376 mm (1,200 audit samples). All 67 above-limit samples belong to the island with clean face anchor 54. None was a first hit in 26 tested directions. This is sampled visibility evidence, not proof of complete burial.

Run `python -m pytest -q tests/test_mip_bounds.py`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aexperiment%2Frefine-mip-palette-bounds)

## Measure authored atlas bounds at a print-scale reference

Base `ef6559e70a4a9e78de672ff8608c4cb1132ba139` ([PR #212](https://github.com/Vkobblet/ColorSplit-3D/pull/212), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52778036571), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52778033544/artifacts/18252621675)). The print-scale reference uses the maximum UV Jacobian singular value, linear-light box mipmaps and weighted channel bounds over adjacent levels. The synthetic atlas control includes seam and repeat-wrap contributions. Measured 16/18 pinned models; two skinned models stayed out of scope. At 65 mm and either 0.2 or 0.4 mm footprints the giraffe RGB box diameter is at most 24 for 62.08% of body and 45.14% of each leg surface. For the round shield it is at least 95.32% of measured surface at both footprints. These are bound widths, not color agreement, and no exports were attempted by the diagnostic.

Static geometry triage found no single welded solid among the 16 measured inputs. The round shield has 24 open edges. Voxel fill at 0.85 and 0.52 mm closes the shield but source-to-prepared p95 remains 5.231 and 4.976 mm, above the 1.5 mm limit.

Run `python -m pytest -q tests/test_mip_bounds.py`. See [candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aexperiment%2Fprint-scale-mip-bounds).

## Prove mipmapped face color invariance

Base `ce7f80cdb9acc4c8418d321bde8f0d80b6080b2e` ([PR #211](https://github.com/Vkobblet/ColorSplit-3D/pull/211), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52768624949), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52768622801/artifacts/18247784061)). A textured two-color control with varying UVs was refused even when per-face vertex RGB masked every varying image channel. The loader now accepts this case only after proving exact per-face color invariance across all mip levels. A nonzero multiplier on the varying channel still causes refusal.

All 18 pinned LINEAR_MIPMAP_LINEAR inputs with omitted magnification use one opaque base-color atlas, one material and no COLOR_0. In the coarsest 1x1 mip level the same material samples one color everywhere, so exact preservation of distinct fine-level colors across every level is impossible for these inputs. See [candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-mipmapped-face-colors).

## Release qualification and independent color audit

Base `8cdf01740eec5a3a0ecf47ce4f243700cbc79194` ([PR #210](https://github.com/Vkobblet/ColorSplit-3D/pull/210), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52766773568), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52766771108/artifacts/18247058550)). Two synthetic wrong-color bundles previously passed independent audit. Assigned object colors and indexed part colors are now verified. Portable Windows CI checks reopened positive-control exports at both design-nozzle settings and records the inner ZIP checksum and source revision. See [release readiness](docs/RELEASE_READINESS.md) and [candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Arelease%2Fverify-portable-exports).

Kenney CC0 giraffe group 4 -Z, eight bands, 65 mm and a 0.25 mm gap: 0.52 mm pitch removes 731.843618 mm³ over 6.365585 mm. At 0.85 mm it removes 765.985975 mm³ over 6.490585 mm. Both measure zero swept and seated overlap.

## Refuse malformed GLB mesh and primitive entries

Base `1f8478be273e13055d07dbffe71ce76a30bd056a` ([PR #209](https://github.com/Vkobblet/ColorSplit-3D/pull/209), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52756506691), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52756505803/artifacts/18243237618)). Synthetic GLB mesh and primitive arrays containing null elements caused uncaught AttributeError in split and inspect. The shared importer now checks array and entry types and returns actionable JSON errors through both commands. Run `python -m pytest -q tests/test_io.py -k invalid_gltf_mesh_entries`.

At 65 mm, 0.85 mm repair pitch and eight bands, the pinned Kenney CC0 giraffe group 4 -Z cut at a 0.40 mm gap removes 824.315040 mm³ over 6.640585 mm. At 0.25 mm it removes 765.985975 mm³ over 6.490585 mm, and at 0.15 mm it removes 728.702007 mm³ over 6.390585 mm. All three measure zero swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-invalid-gltf-primitives)

## Refuse invalid glTF metadata

Base `350718170d69e0abb37e03182e58c15baeda7965` ([PR #208](https://github.com/Vkobblet/ColorSplit-3D/pull/208), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52747625334), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52747626585/artifacts/18239037982)). Synthetic GLB and glTF files whose JSON root was an array or whose asset was null raised AttributeError in split. The importer now validates the metadata and reports a JSON error without writing a ZIP. Run `python -m pytest -q tests/test_io.py -k invalid_gltf_metadata`.

At 65 mm, 0.85 mm repair pitch and eight bands, the pinned Kenney CC0 giraffe group 4 -Z cut removes 728.702007 mm³ over 6.390585 mm at a 0.15 mm gap, versus 765.985975 mm³ over 6.490585 mm at 0.25 mm. Both have zero measured swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-invalid-gltf-metadata)

## Report damaged compressed 3MF data

Base `8ddfc38fbc663f45e9b83ea6a6ce9351438ad3aa` ([PR #207](https://github.com/Vkobblet/ColorSplit-3D/pull/207), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52738420279), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52738417743/artifacts/18236335729)). A synthetic 3MF with damaged compressed model data raised an uncaught zlib.error through the split command. The importer now reports it as a model load error. The CLI regression checks JSON on stderr, exit status 1 and no ZIP output. Run `python -m pytest -q tests/test_io.py -k corrupt_3mf_compression`.

At 65 mm, 0.85 mm repair pitch and a 0.25 mm gap, the Kenney CC0 giraffe group 4 -Z cut removes 965.078302 mm³ with one band versus 854.198038 with two, 789.803578 with four, 775.099332 with six and 765.985975 with eight. All travel 6.490585 mm with zero measured swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-corrupt-3mf-compression)

## Warn about existing desktop export destinations

Base `b41054da9de3a4065591f59667bcdb164cc46950` ([PR #206](https://github.com/Vkobblet/ColorSplit-3D/pull/206), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52728650397), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52728645385/artifacts/18232002855)). The desktop save dialog could offer to replace an existing ZIP even though the bundle writer rejects overwrites. The dialog now warns and asks for another filename before starting export, including when the ZIP suffix is added automatically. Run `python -m pytest -q tests/test_gui.py -k existing_zip`.

At 65 mm, 0.85 mm repair pitch and a 0.25 mm gap, the pinned Kenney CC0 giraffe group 4 -Z cut removes 854.198038 mm³ with two bands, 789.803578 with four, 775.099332 with six and 765.985975 with eight. All travel 6.490585 mm and measure zero swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fdesktop-export-existing-zip)

## Remove failed bundle output on close

Base `2a06c5425db47d92beb3f57b6b3d4e05ab5d861b` ([PR #205](https://github.com/Vkobblet/ColorSplit-3D/pull/205), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52718203893), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52718202316/artifacts/18227397115)). An injected destination flush error left the output ZIP in place and blocked a retry. Export now cleans up the exclusively created destination when copying or closing fails. The regression verifies that a retry can write a readable ZIP to the same path. Run `python -m pytest -q tests/test_engine.py -k bundle_removes_destination`.

At 65 mm, 0.85 mm repair pitch and a 0.25 mm gap, the pinned Kenney CC0 giraffe group 4 -Z cut removes 789.803578 mm³ with four bands, 775.099332 mm³ with six and 765.985975 mm³ with eight. All travel 6.490585 mm and measure zero swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fclean-up-incomplete-bundle-on-close)

## Require finite buried-cap clearance

Base `e0809700f2cc6a476d6586b9166c2977ab4ae755` ([PR #204](https://github.com/Vkobblet/ColorSplit-3D/pull/204), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52708822886), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52708821118/artifacts/18224145750)). A synthetic cap spanning a slot in a concave host was accepted when the proximity backend returned infinite distances for the tested interior centers. The cap check now rejects nonfinite distance measurements before comparing clearance. Run `python -m pytest -q tests/test_engine.py -k buried_cap_requires_clearance`.

At 65 mm, 0.85 mm repair pitch and a 0.25 mm gap, the Kenney CC0 giraffe group 4 -Z cut removes 775.099332 mm³ with six bands and 765.985975 mm³ with eight bands. Both travel 6.490585 mm with zero measured swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-nonfinite-buried-cap-clearance)

## Report unavailable inlay host measurements

Base `82bc44db71413a3c478a4d9010493e5979a60162` ([PR #203](https://github.com/Vkobblet/ColorSplit-3D/pull/203), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52700872278), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52700872504/artifacts/18219743418)). A synthetic two-inlay trial aborted on ValueError and RuntimeError from the host proximity query. It now returns host_surface_measurement_unavailable, a null distance and no geometry for the candidate. Run `python -m pytest -q tests/test_local_inlays.py -k unavailable_host_surface_measurement`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm gap, the Kenney CC0 giraffe group 4 -Z pocket removes 765.985975 mm³ over 6.490585 mm with zero swept or seated overlap. The earlier giraffe six-band cut at 0.52 mm pitch removes 740.702329 mm³ over 6.365585 mm. The deer at 0.85 mm with eight bands removes about 499.7 mm³ over 5.71 mm. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-inlay-proximity-failures)

## Require finite voxel comparison distances

Base `d99b2d8520073165af9ac22b2548f99d05c914fb` ([PR #202](https://github.com/Vkobblet/ColorSplit-3D/pull/202), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52684164089), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52684163890/artifacts/18212378940)). A single infinite distance in any of the four directed voxel measurements was hidden by the 95th percentile, so the comparison incorrectly selected direct fill. The optional screen now retains the closed-fill candidate when either directed measurement contains a nonfinite value. Run `python -m pytest -q tests/test_engine.py -k nonfinite_distance`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm gap, the pinned Kenney CC0 giraffe group 4 +Z cut exceeded the 8% host-removal budget. The proposed cut removed 10229.625528 mm³ (11.238712%) over 66.275002 mm. The deer +Z trial instead failed the single-solid check. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-nonfinite-voxel-screen)

## Preserve voxel repair after proximity failures

Base `7d9408ff9b5ddfb03624f98ae39fb302161f7d11` ([PR #201](https://github.com/Vkobblet/ColorSplit-3D/pull/201), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52677410014), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52677407468/artifacts/18209643382)). A synthetic grooved block with an open corner reproduced a repair abort on ValueError and RuntimeError in the optional voxel comparison. Both exceptions now retain the closed-fill candidate, which still proceeds through the normal shape and color checks. Run `python -m pytest -q tests/test_engine.py -k voxel`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm gap, the pinned Kenney CC0 giraffe group 4 -Y cut removes 903.373997 mm³ over 29.652530 mm, versus 594.703897 mm³ over 30.186426 mm on the deer. Both have zero measured swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-voxel-screen-errors)

## Refuse unavailable split proximity queries

Base `cd70b66a5176b0aeb21cbb0e80f546b93722e165` ([PR #200](https://github.com/Vkobblet/ColorSplit-3D/pull/200), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52668638290), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52668637088/artifacts/18207127846)). Synthetic closed blocks reproduced a split abort from ValueError in the forward shape query or RuntimeError in the reverse query. Both now produce the existing shape_measurement_unavailable refusal before color sampling. Optional refinement uses the existing fallback to the measured candidate. Run `python -m pytest -q tests/test_engine.py -k unavailable_shape_measurement`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm gap, the pinned Kenney CC0 giraffe group 4 -X cut removes 2056.693059 mm³ over 47.651037 mm, versus 912.449471 mm³ over 29.422130 mm along +X and 1346.695250 mm³ over 41.445221 mm along -X on the deer. All three have zero measured swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-source-proximity-errors)

## Isolate proximity failures in body diagnostics

Base `1242813be1017c3790110a00cdb3a9fbf844886d` ([PR #199](https://github.com/Vkobblet/ColorSplit-3D/pull/199), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52660198064), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52660196503/artifacts/18203855911)). A synthetic GLB reproduced a body diagnostic abort when the nearest-surface backend raised ValueError or RuntimeError. Each direction now converts backend failures to the existing unavailable-distance result and retains other geometry diagnostics. Run `python -m pytest -q tests/test_body_audit.py tests/test_clearance_pocket.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm gap, the pinned Kenney CC0 giraffe group 4 +X cut removes 912.449471 mm³ over 29.422130 mm versus 596.186496 mm³ over 25.136398 mm for the deer. Both measure zero swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-body-proximity-errors)

## Preserve unavailable body measurements in JSON

Base `13f07a67e4443b0fcfbb357d0d8e7bc33128b2cf` ([PR #198](https://github.com/Vkobblet/ColorSplit-3D/pull/198), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52653417856), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52653417324/artifacts/18201135661)). Injecting a NaN into either directed surface measurement produced a non-JSON percentile in the inspect report. The audit now marks the affected percentile unavailable, preserves the other direction and retains the geometry checks. Run `python -m pytest -q tests/test_body_audit.py tests/test_clearance_pocket.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm gap, the SHA-pinned Kenney CC0 deer group 4 -Y cut removes 594.703897 mm³ over 30.186426 mm, versus 1350.156838 mm³ over 36.395193 mm along +Y. Both have zero measured swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-unavailable-body-distances)

## Refuse unavailable source shape measurements

Base `7b5a0e4c2c97342829543c8cd1c1b722bf7fa442` ([PR #197](https://github.com/Vkobblet/ColorSplit-3D/pull/197), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52643224005), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52643223499/artifacts/18197490188)). Synthetic closed blocks reproduce invalid nearest-face indices and nonfinite distances in both shape directions. The splitter now refuses unavailable initial measurements before indexing colors. An unavailable optional refinement leaves the previously measured candidate in place. Run `python -m pytest -q tests/test_engine.py -k unavailable_shape_measurement`.

At 65 mm, 0.85 mm repair pitch, eight bands and 0.25 mm gap, the pinned Kenney CC0 deer group 4 -X cut removes 1346.695250 mm³ over 41.445221 mm. +X removes 596.186496 mm³ over 25.136398 mm and -Z removes 499.654112 mm³ over 5.714155 mm. All three measure zero swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-unmeasured-source-shape)

## Validate 3MF color witness measurements

Base `1883246b70f974a921611db56e897368d75e1672` ([PR #196](https://github.com/Vkobblet/ColorSplit-3D/pull/196), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52634083429), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52634082643/artifacts/18193076498)). Synthetic assembly controls inject a nonfinite distance, a negative face index, and an index beyond the reopened mesh. The 3MF verifier now rejects each unavailable color witness before indexing the face colors. Run `python -m pytest -q tests/test_export_roundtrip.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm gap, the pinned Kenney CC0 deer group 4 +X cut removes 596.186496 mm³ over 25.136398 mm with zero swept and seated overlap. At identical settings, -Z removes 499.654112 mm³ over 5.714155 mm and +Y removes 1350.156838 mm³ over 36.395193 mm, both with zero overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fvalidate-3mf-color-witnesses)

## Reuse pocket host components

Base `71817a1650678a6f480766a7a7d86737dcc5d013` ([PR #195](https://github.com/Vkobblet/ColorSplit-3D/pull/195), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52615461971), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52615459889/artifacts/18185311094)). The severed-box control called mesh splitting twice on the cut host. The solid check and refusal report now share one component decomposition. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and six bands, the pinned Kenney CC0 deer group 4 +Z cut leaves two watertight components at the 0.10 mm gap. The smallest fragment measures 5.203597 mm³ versus 4.555769 mm³ at 0.15 mm and 3.477044 mm³ at 0.25 mm. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freuse-pocket-host-components)

## Quantify pocket host fragmentation

Base `37ea86a135b68539dec33f9d0a3e78f7d0a175f5` ([PR #194](https://github.com/Vkobblet/ColorSplit-3D/pull/194), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52604024040), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52604021633/artifacts/18178514879)). A synthetic severed host reported its component count but omitted their scale. The diagnostic now includes the smallest component volume when all component volumes are valid and finite. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and six bands, the SHA-pinned Kenney CC0 deer group 4 +Z pocket still leaves two watertight components at a 0.15 mm gap. Its smallest fragment measures 4.555769 mm³ versus 3.477044 mm³ at 0.25 mm. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-pocket-fragment-volume)

## Describe rejected pocket hosts

Base `24d7ea0e46c968bbf1be532abcdc29c1dd32d015` ([PR #193](https://github.com/Vkobblet/ColorSplit-3D/pull/193), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52593820517), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52593824950/artifacts/18175387754)). The synthetic severed-host control and the licensed deer originally returned only host_not_single_solid_after_cut. The diagnostic now reports the number of remaining connected components and whether the result is watertight. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and a 0.25 mm gap, the pinned Kenney CC0 deer group 4 +Z cut fails the single-solid check with six and eight bands. The six-band cut leaves two watertight components of 53224.944763 and 3.477044 mm³. Double-precision subtraction independently finds the same two components. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fexplain-invalid-pocket-host)

## Isolate failed inlay sweep construction

Base `82182c5b4e10fdac090acb7a92e67ab399e03791` ([PR #192](https://github.com/Vkobblet/ColorSplit-3D/pull/192), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52582667150), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52582668635/artifacts/18172170742)). Synthetic controls reproduced an exception that aborted the inlay check when either sweep backend failed to build its envelope. The check now blocks that path and retains the remaining order checks. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py tests/test_face_sweep.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm requested gap, the pinned Kenney CC0 deer group 4 +Z trial refused with host_not_single_solid_after_cut. The -Z trial removes 499.654112 mm³ with 5.714155 mm travel and zero measured swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-inlay-envelope-construction)

## Refuse unavailable inlay sweep intersections

Base `1fc9a6566e38989ef19165b567c294adf06f4228` ([PR #191](https://github.com/Vkobblet/ColorSplit-3D/pull/191), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52572481172), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52572484273/artifacts/18166758183)). An injected intersection backend error aborted the local inlay extraction check on synthetic boxes. Both sweep modes now treat an unavailable overlap measurement as blocked and preserve other candidate orders. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py tests/test_face_sweep.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm requested gap, the SHA-pinned Kenney CC0 deer group 4 pocket removes 499.654112 mm³ over 5.714155 mm along -Z, versus 1350.156838 mm³ over 36.395193 mm along +Y. Both have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-inlay-sweep-backend-errors)

## Refuse invalid face-prism inlay sweeps

Base `f27cd4aead38679c86258c838445f89b0fb0a809` ([PR #190](https://github.com/Vkobblet/ColorSplit-3D/pull/190), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52550280335), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52550308219/artifacts/18157027392)). Synthetic boxes reproduced a false clear path when an invalid face-prism sweep reached the overlap measurement. The inlay diagnostic now requires one closed solid for both sweep modes. Regression cases inject empty and disconnected envelopes in each mode. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py tests/test_face_sweep.py`.

At 65 mm, 0.85 mm repair pitch and eight bands, the pinned Kenney CC0 deer group 4 +Y pocket removes 1350.156838 mm³ over 36.395193 mm at a 0.25 mm requested gap, versus 1290.628213 mm³ over 36.295193 mm at 0.15 mm. Both have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-disconnected-face-sweeps)

At 65 mm, 0.85 mm repair pitch and eight bands, the SHA-pinned Kenney CC0 deer group 4 +Y pocket removes 1441.850249 mm³ over 36.545193 mm at a 0.40 mm requested gap. At 0.25 mm it removes 1350.156838 mm³ over 36.395193 mm, and at 0.15 mm it removes 1290.628213 mm³ over 36.295193 mm. All three have zero measured swept and seated intersection. On Debian 13 with Python 3.12.14 and Qt offscreen, 28 focused and 565 total tests passed.

## Refuse invalid banded inlay sweep envelopes

Base `d50f7a83b8345b4550a96a478db8278b96917a2b` ([PR #189](https://github.com/Vkobblet/ColorSplit-3D/pull/189), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52539350093), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52539450823/artifacts/18152945923)). On synthetic boxes, a disconnected banded sweep envelope could report a clear inlay path, and an empty envelope raised a TypeError when reading bounds. The inlay sweep now requires one closed positive-volume solid before measuring overlap. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py tests/test_clearance_pocket.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.15 mm requested gap, the pinned Kenney CC0 deer group 4 +Y pocket removes 1290.628213 mm³ over 36.295193 mm, versus 1992.131589 mm³ over 42.220639 mm for the giraffe at identical settings. Both have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-invalid-inlay-sweep-envelope)

## Retry banded pocket union errors

Base `0673319a540f03a253cfd941e94be7d667184284` ([PR #188](https://github.com/Vkobblet/ColorSplit-3D/pull/188), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52528824947), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52528920493/artifacts/18147118503)). An injected ValueError or RuntimeError from a banded pocket union prevented the double-precision retry. The same prisms now receive one retry when the standard backend raises either error. If both backends raise, the original exception remains visible to the caller. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and eight bands, the pinned Kenney CC0 giraffe group 4 +Y pocket removes 1992.131589 mm³ over 42.220639 mm at a 0.15 mm gap, 2069.870070 mm³ over 42.320639 mm at 0.25 mm and 2190.131213 mm³ over 42.470639 mm at 0.40 mm. All three have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fretry-pocket-union-errors)

## Retry a disconnected banded pocket union

Base `50b7efd75e78973339d56e9bbe292e329acfbe8e` ([PR #187](https://github.com/Vkobblet/ColorSplit-3D/pull/187), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52517747123), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52517837640/artifacts/18144270896)). A single-precision union of eight cut prisms produced two connected components on the Kenney CC0 giraffe. Retrying those same prisms with double-precision Manifold produced one solid. Synthetic controls verify the retry and safe refusal when the double-precision backend fails. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and a 0.25 mm requested gap, the SHA-pinned Kenney CC0 giraffe group 4 +Y trial removes 2072.736101 mm³ with six bands and 2069.870070 mm³ with eight bands after the union retry. Both travel 42.320639 mm and have zero measured swept and seated intersection. The original eight-band trial refused with invalid_cut_envelope. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fretry-banded-pocket-union)

## Isolate unavailable assembly path measurements

Base `02a4f4bd7566177a15b1b920eaff5133113f340f` ([PR #186](https://github.com/Vkobblet/ColorSplit-3D/pull/186), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52508751888), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52508775559/artifacts/18138994861)). An injected error measuring overlap at a translated position of a synthetic box aborted the extraction report. The audit now marks the affected blocker path unavailable and continues checking other directions. An unavailable path cannot qualify for a sampled or certified extraction order. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and eight bands, the SHA-pinned Kenney CC0 giraffe group 4 +Y pocket refuses at a 0.25 mm requested gap with invalid_cut_envelope. The trial stops before measuring removal, travel or swept and seated intersection. At a 0.40 mm gap it removes 2190.131213 mm³ over 42.470639 mm with zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-assembly-path-errors)

## Reuse verified seated overlap during extraction

Base `7a96ed91339fe96a3e7e063c23bbafb9a6f91510` ([PR #185](https://github.com/Vkobblet/ColorSplit-3D/pull/185), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52498517618), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52498545524/artifacts/18136190817)). On synthetic boxes, a backend error when remeasuring a pair already verified by allocation aborted the extraction audit. Direction trials now reuse the seated result from allocation and still check translated positions and swept envelopes. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.40 mm requested gap, the SHA-pinned Kenney CC0 giraffe group 4 +Y pocket removes 2190.131213 mm³ over 42.470639 mm. At the same settings the fox group 4 removes 1050.935963 mm³ over 6.005613 mm. Both have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freuse-seated-assembly-overlap)

## Preserve an unavailable joint overlap

Base `e793213fd92efb84783ada7c77aa5d54cf5cdbc5` ([PR #184](https://github.com/Vkobblet/ColorSplit-3D/pull/184), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52489421314), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52489438120/artifacts/18132455495)). After an injected backend error on a synthetic two-box GLB, the positional report showed an unavailable intersection but the pocket audit attempted another measurement and could pass. The pocket audit now preserves an explicitly unavailable result, while standalone calls measure the overlap when omitted. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and eight bands, the SHA-pinned Kenney CC0 fox group 4 +Y trial removes 1050.935963 mm³ over 6.005613 mm at a requested gap of 0.40 mm. At 0.25 mm it removes 960.909562 mm³ over 5.855613 mm, and at 0.15 mm it removes 903.110128 mm³ over 5.755613 mm. All three have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fpreserve-unavailable-joint-overlap)

## Reuse positional overlap for reversed joint IDs

Base `ae8664db6de5c33206218e0b64ea7ad5e15a1c99` ([PR #183](https://github.com/Vkobblet/ColorSplit-3D/pull/183), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52479986415), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52480003469/artifacts/18128265369)). On the synthetic two-box GLB, injecting NaN into the positional overlap check produced inconsistent pocket results when the host group ID exceeded the insert group ID. Both orders now use the same pair measurement and preserve the requested host and insert roles. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch and eight bands, the SHA-pinned Kenney CC0 fox group 4 +Y trial removes 903.110128 mm³ over 5.755613 mm at a requested gap of 0.15 mm, versus 960.909562 mm³ over 5.855613 mm at 0.25 mm. Both have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freuse-reversed-joint-overlap)

## Refuse unmeasured inlay depth removal

Base `9d0f2cf32c145d6ab2dce61e9885df9a9c4e957b` ([PR #182](https://github.com/Vkobblet/ColorSplit-3D/pull/182), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52470470964), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52470469627/artifacts/18122399882)). An injected infinite carved-host volume made the first depth trial win with -Infinity. The search now records nonfinite_host_removal with a null measurement and ranks the remaining trials. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm requested gap, the SHA-pinned Kenney CC0 fox group 4 removes 1139.213303 mm³ along +Z over 37.628192 mm and 930.798074 mm³ along -Z over 33.852412 mm. Both have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-unmeasured-inlay-depth-removal)

## Isolate inlay depth trial errors

Base `87b0f4bc9b04fe9ef88fda5a4473f736afb5e6d6` ([PR #181](https://github.com/Vkobblet/ColorSplit-3D/pull/181), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52462183697), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52462182326/artifacts/18120985332)). An injected RuntimeError in the first depth combination previously aborted the two-inlay search. The report now records the failing depths and error, and selects a passing later combination within the same bounded grid. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a 0.25 mm requested gap, the SHA-pinned Kenney CC0 fox group 4 removes 1130.492339 mm³ along -X and 1130.492367 mm³ along +X. Both travel 29.999711 mm and report zero swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-inlay-depth-trial-errors)

## Report the pocket removal budget

Base `37d48a161af5deb9c41605545abf9ce88fc1f2b7` ([PR #180](https://github.com/Vkobblet/ColorSplit-3D/pull/180), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52438944147), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52438943888/artifacts/18110900821)). Pocket reports now include host_removal_budget_fraction for each direction. The synthetic CLI test verifies the default 0.08 budget and the direct API test checks a refusal with a custom 0.005 budget. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

The SHA-pinned Kenney CC0 fox group 4 -Y trial at 65 mm, 0.85 mm pitch, eight bands and a requested 0.25 mm gap requires 15356.519755 mm³, or 41.039707% of host volume, at 66.474998 mm travel. It exceeds the 8% budget before measuring swept and seated intersections. At the same settings, +X removes 1130.492367 mm³ with 29.999711 mm travel, versus 960.909562 mm³ with 5.855613 mm travel along +Y. Both directions have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-pocket-removal-budget)

## Preserve valid JSON for unmeasured pocket removal

Base `3c1d9576c552e32f1821b259c5d50d19d6ba80b1` ([PR #179](https://github.com/Vkobblet/ColorSplit-3D/pull/179), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52431433522), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52431432954/artifacts/18106408817)). Injecting an infinite carved host volume used to emit -Infinity in two removal fields and report a budget breach. The candidate refuses with nonfinite_host_removal and null removal measurements. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.85 mm repair pitch, eight bands and a requested 0.25 mm gap, the SHA-pinned Kenney CC0 fox group 4 pocket removes 930.798074 mm³ along -Z over 33.852412 mm. The +Y trial removes 960.909562 mm³ over 5.855613 mm. Both report zero swept and seated intersections. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fserialize-unmeasured-pocket-removal)

## Refuse unmeasured inlay surface distances

Base `099f2a594d27bcbc7063d4320f1feec44dababb5` ([PR #178](https://github.com/Vkobblet/ColorSplit-3D/pull/178), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52423398201), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52423396749/artifacts/18103636956)). A synthetic NaN nearest-surface measurement previously passed the single-inlay surface gate. Nonfinite distance samples now refuse with nonfinite_host_surface_distance and a null p95. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py`.

The SHA-pinned CC0 fox group 4 -Y trial at 65 mm, 0.65 mm repair pitch, 0.25 mm gap and eight bands refuses with host_removal_budget_exceeded. The cut removes 15521.120523 mm³, 42.021779% of the host versus an 8% budget. The reported travel is 66.575001 mm. The calculation stops before swept and seated verification. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-unmeasured-inlay-surface-distance)

## Refuse unmeasured stock in a single inlay

Base `dbe24d63b91548154714d6370b1f913932594ff7` ([PR #177](https://github.com/Vkobblet/ColorSplit-3D/pull/177), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52414355873), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52414354497/artifacts/18099809144)). Injected NaN bypassed the insert core and immediate floor stock checks on a single synthetic inlay. Both now refuse with nonfinite_retained_stock, return no geometry, and serialize the unavailable retained volume as null. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py`.

The SHA-pinned Kenney CC0 fox group 4 trial at 65 mm, 0.65 mm pitch, eight bands and 0.25 mm requested gap removes 1077.695137 mm³ in -Z with 33.652412 mm of travel. +Y removes 1106.993816 mm³ with 6.405612 mm travel. Both report zero swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-unmeasured-inlay-core-stock)

## Refuse unmeasured inlay extraction sweeps

Base `e53f8fb36d63d18b796219dd9cadb70739d0f12a` ([PR #176](https://github.com/Vkobblet/ColorSplit-3D/pull/176), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52406074504), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52406073556/artifacts/18096632770)). The convex and nonconvex sweep checks both returned clear after a synthetic NaN intersection. Both now require a finite result before allowing that extraction direction. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py tests/test_face_sweep.py`.

The SHA-pinned Kenney CC0 fox group 4 +Y trial at 65 mm, 0.65 mm pitch and 0.25 mm requested gap removes 1106.993816 mm³ with eight bands versus 1217.706540 mm³ with six. Both travel 6.405612 mm and report zero swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-unmeasured-inlay-sweep)

## Refuse unmeasured final inlay floor loss

Base `ce6d4bc6726c2b1d5d417e868986db3ed18820c5` ([PR #175](https://github.com/Vkobblet/ColorSplit-3D/pull/175), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52395734381), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52395732303/artifacts/18091848806)). An injected NaN during the final stock measurement was clamped to zero loss and allowed the two-inlay assembly. The candidate refuses with nonfinite_final_core_floor_loss and preserves the unavailable measurement as JSON null. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py`.

The SHA-pinned Kenney CC0 fox group 4 +Y trial at 65 mm, 0.85 mm pitch and 0.25 mm requested gap removes 960.909562 mm³ with eight bands versus 1049.232508 mm³ with six. Both travel 5.855613 mm with zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-unmeasured-inlay-floor-loss)

## Refuse nonfinite final inlay pair overlap

Base `3cb34ee6c6085b760c1d28ab822ceda9c42e22bf` ([PR #174](https://github.com/Vkobblet/ColorSplit-3D/pull/174), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52387377049), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52389095692/artifacts/18090416259)). An injected NaN in the final insert-to-insert overlap was accepted by the two-inlay verifier. The candidate rejects the pair with nonfinite_pair_overlap and reports null for the unavailable measurement. Run `python -m pytest -q tests/test_local_inlays.py tests/test_auto_inlays.py`.

The Kenney CC0 fox group 4 +Y trial at 65 mm, 0.85 mm repair pitch and 0.25 mm requested gap removes 1370.915380 mm³ with four bands versus 1049.232508 mm³ with six. Both travel 5.855613 mm with zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-nonfinite-inlay-pair-overlap)

## Reuse pocket edge ranges and crossing endpoints

Base `481fd80b5a0dfa5697cee41090d8481a2dc98450` ([PR #173](https://github.com/Vkobblet/ColorSplit-3D/pull/173), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52375854220), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52375852338/artifacts/18084596592)). Pocket clipping now computes each edge depth range once and gathers the crossing endpoints once per plane. A synthetic 81,920-triangle icosphere matched the base profile arrays exactly across 42 signed-axis and band-count cases. Median profile time over 12 alternating runs at six bands was 39.177 ms on the base and 27.950 ms on the candidate. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_local_inlays.py`.

At 65 mm and 0.85 mm pitch, the SHA-pinned Kenney CC0 fox group 4 +Y pocket removes 1957.865372 mm³ with one band and 1049.232508 mm³ with six, both at 5.855613 mm travel and with zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-pocket-edge-ranges)

## Skip redundant edge clipping at pocket end planes

Base `3198ded041b2a48f38d5174c2e979ba251f880d2` ([PR #172](https://github.com/Vkobblet/ColorSplit-3D/pull/172), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52365480094), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52365480104/artifacts/18080810694)). A traced synthetic sphere confirmed redundant scans of all edges at the minimum and maximum planes. Skipping both scans preserves exact profiles across all six signed axes with two through eight bands. End-plane vertices still participate in the outer bands. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_local_inlays.py`.

The SHA-pinned Kenney CC0 fox group 4 +Y trial at 65 mm, 0.65 mm repair pitch and 0.25 mm requested gap removes 2137.414623 mm³ with one band versus 1217.706540 mm³ with six. Both travel 6.405612 mm and have zero measured swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Fskip-pocket-end-plane-clipping)

## Read the pocket host extent along the extraction axis

Base `cf582d2b5e8cbfc1fa5dd7f456bb8a3418b0e8d2` ([PR #171](https://github.com/Vkobblet/ColorSplit-3D/pull/171), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52354647063), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52354647059/artifacts/18075801049)). A synthetic pocket regression catches full host vertex projection. The extraction calculation now reads the extremum of the signed host axis directly from the vertices. The existing rotation controls cover all six signed axes. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_face_sweep.py tests/test_local_inlays.py`.

The SHA-pinned Kenney CC0 fox group 6 -Z trial at 65 mm, 0.65 mm repair pitch and 0.25 mm requested gap removes 397.707935 mm³ with one band versus 320.130130 mm³ with six. Both travel 4.998335 mm and show zero swept and seated intersection. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Favoid-projecting-pocket-host)

## Isolate invalid-volume joint failures by direction

Base `330c698a2cf90763d40954957a359fdca0e3dbb9` ([PR #170](https://github.com/Vkobblet/ColorSplit-3D/pull/170), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52344579345), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52344578082/artifacts/18071801206)). An injected Trimesh invalid-volume ValueError used to abort the joint report at the first subtraction. It now records pocket_geometry_backend_failed for that axis and keeps the remaining trials. The hull and RuntimeError regressions remain covered. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

The SHA-pinned Kenney CC0 fox group 6 -Z trial at 65 mm, six bands and 0.25 mm requested gap removes 343.471122 mm³ over 5.198335 mm at 0.85 mm pitch, versus 320.130130 mm³ over 4.998335 mm at 0.65 mm. Both swept and seated overlap measurements are zero at both pitches. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-pocket-invalid-volume)

## Report unavailable original joint overlap

Base `465be4a8ca20aeeb7ab8085837eb2d468fbd4154` ([PR #169](https://github.com/Vkobblet/ColorSplit-3D/pull/169), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52333982111), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52333980048/artifacts/18065058965)). A persistent positional intersection backend failure previously aborted the full joint diagnostic. An injected RuntimeError now leaves the initial overlap as JSON null and gives every requested axis the refusal original_overlap_unavailable. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, repair pitch 0.65 mm, six bands and a 0.25 mm requested gap, the Kenney CC0 fox group 6 -Z trial removes 320.130130 mm³ over 4.998335 mm. The initial overlap is 255.262375 mm³ and both swept and seated intersections measure zero. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-unavailable-joint-overlap)

## Isolate joint geometry backend failures by direction

Base `bf826e32165ebfcacd1766e7682897d1fdc3089d` ([PR #168](https://github.com/Vkobblet/ColorSplit-3D/pull/168), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52323660981), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52323657091/artifacts/18061482654)). An injected RuntimeError in the first pocket subtraction aborted the entire report. The diagnostic now records pocket_geometry_backend_failed for that axis. The hull failure keeps its existing reason and later axes are still evaluated. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.65 mm repair pitch, six bands and a 0.25 mm requested gap, the Kenney CC0 fox groups 1 and 5 start with 255.097075 mm³ overlap. The -Z trial removes 319.912404 mm³ over 4.998335 mm with zero swept and seated overlap. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-pocket-boolean-failures)

## Isolate joint hull failures by direction

Base `ae23258cf640afd96320f5561b08b4931e97da7c` ([PR #167](https://github.com/Vkobblet/ColorSplit-3D/pull/167), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52312145783), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52312148556/artifacts/18058530156)). An injected Qhull failure in the first direction used to abort the complete joint report. The diagnostic now records pocket_hull_failed for that direction and evaluates the remaining axes. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.65 mm repair pitch, six bands and a 0.25 mm requested gap, the Kenney CC0 fox group 3 -Z trial removes 320.130116 mm³ over 4.998335 mm. Swept and seated intersections both measure zero. Initial body-to-limb overlap is 255.262364 mm³. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fisolate-pocket-hull-failures)

## Refuse nonfinite assembly overlap

Base `1d5b2e7d25bca35c2749c4f655476bb93e52b054` ([PR #166](https://github.com/Vkobblet/ColorSplit-3D/pull/166), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52301570890), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52301589361/artifacts/18051678825)). Fault injection previously let NaN bypass overlap comparisons during allocation, post-trim validation, and seated and sampled extraction checks. All four cases now refuse the affected allocation or direction audit with a diagnostic. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At 65 mm and 0.65 mm repair pitch, the Kenney CC0 fox groups 1 and 2 start with 255.097066 mm³ of overlap. With six bands and a 0.25 mm requested gap, the -Z pair trial removes 319.912386 mm³ over 4.998335 mm. Swept and seated intersections are both zero. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-nonfinite-assembly-overlap)

## Refuse nonfinite pocket overlap

Base `b79fecfa62be8bcaa695d04124ed9140fb347df5` ([PR #165](https://github.com/Vkobblet/ColorSplit-3D/pull/165), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52292115440), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52292119433/artifacts/18047968853)). The base accepted an injected NaN for initial, swept, or seated overlap. All three cases now refuse with nonfinite_overlap_measurement. The diagnostic serializes unavailable measurements as JSON null. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py tests/test_local_inlays.py tests/test_face_sweep.py`.

At 65 mm, 0.65 mm repair pitch, six bands and a 0.25 mm requested gap, fox groups 1 and 4 pass in five directions. -Z removes 1110.340525 mm³ with 33.652412 mm travel, versus 960.400669 mm³ and 33.852412 mm at 0.85 mm. +Y removes 1217.706540 mm³ with 6.405612 mm travel, versus 1049.232508 mm³ and 5.855613 mm at 0.85 mm. Both directions have zero swept and seated intersections at both pitches. -Y exceeds the removal budget at both pitches. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefuse-nonfinite-pocket-overlap)

## Reuse joint insert projection

Base `5e603000d0f91f42f6746912cf0721dde566ed20` ([PR #164](https://github.com/Vkobblet/ColorSplit-3D/pull/164), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52282884516), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52282892581/artifacts/18044988180)). The six-band synthetic pocket projected the same insert vertices twice. The regression verifies one projection in the signed-axis frame. The paired inlay blocker check also shares its projected vertices with the band calculation. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_local_inlays.py`.

At 65 mm and 0.85 mm repair pitch, the SHA-pinned Kenney CC0 fox groups 1 and 4 overlap by 455.058360 mm³. With six bands and a 0.25 mm requested gap, five directions pass for the pair. -Z removes the least host material, 960.400669 mm³ over 33.852412 mm. +Y removes 1049.232508 mm³ over 5.855613 mm. Both have zero measured swept and seated intersection. -Y exceeds the host-removal budget. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-joint-insert-projection)

## Reuse stationary blocker conversion across sweep checks

Base `2e998c3dc103aae098310495aa8370c0fbd6449f` ([PR #163](https://github.com/Vkobblet/ColorSplit-3D/pull/163), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52274234043), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52274238280/artifacts/18040333370)). A synthetic touching pair uses the same stationary blocker in five sweep comparisons. The regression observes five Manifold conversions of that blocker on the base and one with the per-audit cache. The cache is populated only when a sweep envelope is available for comparison. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At 65 mm and 0.85 mm repair pitch, the SHA-pinned Kenney CC0 fox trims 1554.321657 mm³ on the first order and leaves maximum pair overlap 0.000000619 mm³, versus 1587.927167 and 0.000000418 mm³ at 0.65 mm. Group methods are identical and both runs find the same sampled order. Neither has continuous certification. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Fcache-assembly-blocker-solids)

## Audit six-solid assemblies

Base `046904dfc0be869db3c759d31f348b231c0dc6cb` ([PR #162](https://github.com/Vkobblet/ColorSplit-3D/pull/162), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52263782185), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52263788586/artifacts/18036963508)). The CLI rejected a six-box GLB at the five-candidate limit. It now checks 36 directions and 15 pairs and certifies a digital extraction order. A seven-box GLB still reports the size limit. The 160,000-face budget and eight unique allocation attempts are unchanged. Run `python -m pytest -q tests/test_body_audit.py tests/test_assembly_audit.py`.

For the SHA-pinned Kenney CC0 fox at 65 mm and 0.65 mm repair pitch, group 1 uses voxel_fill, group 4 uses paired_seam_weld, and groups 2, 3, 5 and 6 use weld_manifold. The first allocation trims 1587.927167 mm³ with maximum residual overlap 0.000000418 mm³. The sampled order is 1 +Z, 2 -X, 3 -X, 4 +X, 5 +X, then 6. Continuous extraction remains uncertified. Strict export separately refuses with texture_sampling_unavailable. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afeat%2Faudit-six-solid-assemblies)

## Validate unchanged overlap allocation solids once

Base `8e2000e6f7e038b68038674035e5d782e56bcbd9` ([PR #161](https://github.com/Vkobblet/ColorSplit-3D/pull/161), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52254557351), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52254565724/artifacts/18033368357)). Two disjoint boxes used to be validated twice each during overlap allocation. The regression verifies one validation of each unchanged solid. Subtraction results still require single-solid validation. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At 65 mm and 0.85 mm repair pitch, the SHA-pinned Kenney CC0 deer trims 1651.865548 mm³ on the first priority order and leaves maximum pair overlap 0.000000047 mm³. At 0.65 mm, the values are 1627.411725 and 0.000001117 mm³. Both produce sampled order 1 +Z, 2 -X, 3 -X, 4 +X, then 5, with no continuous certificate. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Fvalidate-unchanged-allocation-once)

## Defer extraction sweep envelopes until certification

Base `ba747fa928042af975bbfde45a3c8f5f8b52d9e2` ([PR #160](https://github.com/Vkobblet/ColorSplit-3D/pull/160), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52245557991), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52245567412/artifacts/18029218446)). Two separated boxes have a sampled +X collision. The base built an unused sweep envelope for that direction. The regression verifies that the direction still reports sample_collision and skips envelope construction. Within each direction, the first blocker requiring certification builds the envelope and subsequent blockers reuse the result. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At size 65 mm with six bands and a 0.25 mm requested gap, the CC0 deer group 5 -Z pair removes 507.002026 mm³ at 0.85 mm repair pitch, versus 497.090870 mm³ at 0.65 mm. Both use voxel_fill for the host, travel 5.714155 mm, and have zero swept and seated intersection. Directed host p95 values are 1.126908/0.807651 mm at 0.85 mm and 0.931875/0.616395 mm at 0.65 mm. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Fdefer-extraction-sweep-envelopes)

## Reuse extraction samples across blockers

Base `fdcca8cb331de0f6b21cb3b10af4af3a7533cf16` ([PR #159](https://github.com/Vkobblet/ColorSplit-3D/pull/159), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52221857658), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52221856619/artifacts/18019579450)). Two touching blockers previously received separate copies of the same +Z sample. The regression verifies they now share the translated mesh. Independent stacked-two ZIP reimport verifies two closed STL solids, the blue and red assembly colors, and zero assembly overlap. The CC0 deer full assembly report at 0.65 mm pitch matches the base byte for byte. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

Group 5 -Z at 65 mm, 0.65 mm repair pitch, six bands and 0.25 mm requested gap removes 497.090870 mm³ with 5.714155 mm travel and zero swept or seated intersection. Groups 2–4 remove 499.314211, 497.590800 and 497.923242 mm³ with the same travel and zero measured intersections. Each result measures an independent pair. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-extraction-sample-meshes)

## Skip copies for separated extraction samples

Base `6dcb63673071d3099feedfb7f8c5db2afbce4e3b` ([PR #158](https://github.com/Vkobblet/ColorSplit-3D/pull/158), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52215589295), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52215587822/artifacts/18017154302)). The assembly audit checks translated bounds before copying a mesh at a sampled position. A gap greater than the existing bounds pad skips the copy. The thin-blocker regression still reports envelope contact between clear samples and now verifies zero sample mesh copies. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At 65 mm, 0.65 mm pitch, six bands and 0.25 mm gap, CC0 deer group 4 along -Z removes 497.923242 mm³ over 5.714155 mm, with zero swept and seated intersection. Groups 2 and 3 removed 499.314211 and 497.590800 mm³ at the same travel. These are independent pair trials. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Fskip-clear-extraction-samples)

## Reuse seated collision checks across extraction directions

Base `dc9d8f7f93602fda69ef7a263920917b96ccd813` ([PR #157](https://github.com/Vkobblet/ColorSplit-3D/pull/157), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52207373313), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52207371367/artifacts/18014673292)). The assembly audit evaluates each required ordered pair once at its seated position, then uses the same result across direction checks. The synthetic overlapping-box control goes from six seated checks per order to one. Displacement samples and continuous envelopes still run as needed. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

At 65 mm, 0.65 mm pitch, six bands and 0.25 mm gap, the SHA-pinned CC0 deer group 3 -Z trial removes 497.590800 mm³ versus 499.314211 mm³ for group 2. Both travel 5.714155 mm and report zero swept and seated intersection. This is pair-only evidence. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-seated-collision-checks)

## Reuse the positional overlap in a joint trial

Base `ac9b55644acb4a2d8a8de064c159e3c2cf056b0f` ([PR #156](https://github.com/Vkobblet/ColorSplit-3D/pull/156), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52200106295), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52200103729/artifacts/18012087748)). When inspect already measured the selected pair in host–insert order, the joint trial reuses that calculation. A missing value or reversed order uses the existing measurement path. The synthetic control verifies one original measurement and parity with standalone direction results. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_body_audit.py`.

At 65 mm, 0.65 mm repair pitch, six bands and 0.25 mm requested gap, the SHA-pinned CC0 deer group 2 -Z trial removes 499.314211 mm³ (0.8555%) over 5.714155 mm. Swept and seated intersections are zero. This is evidence for the selected pair. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-inspect-joint-overlap)

## Skip sweep envelopes for separated bounds

Base `bbfb87ddb7e6847d729d0a621a934bc6a1a1c5e3` ([PR #155](https://github.com/Vkobblet/ColorSplit-3D/pull/155), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52193010333), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52193009247/artifacts/18010065308)). Assembly now checks swept bounds before building a direction's Minkowski envelope. Directions separated from every other piece use the existing bounds result. A diagonally separated synthetic pair goes from 12 envelope calls to zero with the same certified order. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

The SHA-pinned CC0 deer at 65 mm and 0.65 mm pitch has four body-to-limb overlaps of 406.206741–408.136915 mm³ and zero mutual limb overlap. First-order trim removes 1627.411725 mm³ and leaves at most 0.000001117 mm³ in any pair. The sampled order starts with body +Z. No continuous order is certified. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Fskip-unneeded-sweep-envelopes)

## Retry finer voxel repair after topology rejection

Base `e57ee7c444bf7cf027809795b6aba60f031d8b2e` ([PR #154](https://github.com/Vkobblet/ColorSplit-3D/pull/154), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52186884172), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52186885376/artifacts/18005789150)). Split now uses the bounded finer grid once if the initial voxel candidates fail single-solid validation. The synthetic grooved control uses a real finer candidate after an injected coarse rejection. Failure at both pitches retains the refusal. Run `python -m pytest -q tests/test_engine.py -k 'voxel or groov'`.

At 65 mm and 0.65 mm pitch, the SHA-pinned CC0 deer group 1 (580 faces) reconstructs with `voxel_fill`. Source-to-candidate and candidate-to-source p95 are 0.931875 and 0.616395 mm. Groups 2–5 use `weld_manifold`. This is geometry-only inspect evidence. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Frefine-after-voxel-topology-rejection)

## Try direct voxel fill when closing fails validation

Base `62a729269221a8515aa4a9c7628f95ceaa914115` ([PR #153](https://github.com/Vkobblet/ColorSplit-3D/pull/153), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52178907697), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52178906755/artifacts/18003697297)). A closed-candidate rejection used to end voxel repair before a distinct direct fill could be verified. Fault injection on the existing grooved control reproduces that path. Direct fill must enclose voxels, pass the same single-solid validation and clear the normal shape and color gates. Run `python -m pytest -q tests/test_engine.py -k 'voxel or groov'`.

The SHA-pinned CC0 cow at 65 mm returns `repair_not_single_solid` in group 1 at 0.75 mm, as at 0.65 and 0.85 mm. Group 1 has no candidate p95 values. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Ftry-direct-fill-after-close-rejection)

## Identify unreconstructed groups in assembly diagnostics

Base `ec37cbe88cea8aef20ede82f562baa370f97a91f` ([PR #152](https://github.com/Vkobblet/ColorSplit-3D/pull/152), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52172733907), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52172732817/artifacts/18000943552)). Assembly and joint diagnostics report the source-group IDs and volume methods when a required group has no solid. The synthetic open/closed GLB reproduces the generic baseline warning. Run `python -m pytest -q tests/test_body_audit.py tests/test_clearance_pocket.py`.

The SHA-pinned CC0 cow at 65 mm and 0.65 mm repair pitch has 334 faces, 11 islands, 3 closed islands and 78 open edges in group 1. It reports `repair_not_single_solid` without p95 values for that group. Groups 2–6 reconstruct through `weld_manifold`. The report now names group 1 and its volume method when assembly is requested. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-unreconstructed-group-reasons)

## Validate joint group IDs before reconstruction

Base `75e8207928df22aea08a1b63b4cca386e8854045` ([PR #151](https://github.com/Vkobblet/ColorSplit-3D/pull/151), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52135847726), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52135846426/artifacts/17987126567)). After loading source groups, `inspect --joint` now rejects duplicate and out-of-range IDs before reconstruction. The later candidate check still verifies that both selected groups yielded solids. Run `python -m pytest -q tests/test_clearance_pocket.py`.

At 65 mm with six bands and a requested 0.25 mm gap, the CC0 giraffe group 5 -Z pocket removes 774.158395 mm³ and travels 6.490585 mm at 0.85 mm pitch. At 0.52 mm it removes 739.450857 mm³ and travels 6.365585 mm. Swept and seated intersections are zero at both pitches. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fvalidate-joint-group-ids)

## Reuse verified overlap after assembly trimming

Base `45ea135155a549036ab4ab794756486657e1cc5b` ([PR #150](https://github.com/Vkobblet/ColorSplit-3D/pull/150), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52128362336), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52128362129/artifacts/17984335505)). Assembly allocation now reports the intersections already verified during trimming, mapping the pair IDs back to source group order. The regression tracks one final pair measurement instead of two. Run `python -m pytest -q tests/test_assembly_audit.py tests/test_body_audit.py`.

For the SHA-pinned CC0 giraffe at 65 mm, both 0.85 and 0.52 mm pitches trim successfully on the first order. Trimmed volume is 2583.335877 and 2470.650961 mm³, respectively. Maximum residual intersections are 0.000000428 and 0.000001131 mm³. Both report the same sampled extraction sequence starting with body +Z, with no continuous certificate. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-trimmed-pair-volumes)

## Report completed assembly direction checks

Base `271c199f134aeae8a858a182f31687f11bcf4f52` ([PR #149](https://github.com/Vkobblet/ColorSplit-3D/pull/149), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52120433652), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52120432605/artifacts/17980394264)). The five-group CLI control previously returned `assembly_checked: false` alongside 30 direction records. The flag now indicates that the diagnostic reached direction testing. A six-group skip keeps the flag false. The trial separately reports certification and physical fit. Run `python -m pytest -q tests/test_body_audit.py tests/test_assembly_audit.py`.

The CC0 giraffe's group 5 pair at 65 mm, 0.52 mm pitch, six bands and 0.25 mm gap passes along -Z. It removes 739.450857 mm³ over 6.365585 mm, with zero swept and seated overlap. Independently tested groups 2–5 span 738.578234–740.702329 mm³ at the same travel. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Freport-assembly-check-status)

## Validate joint options before mesh loading

Base `6cf634607b67da4f2962745cab3abbc288439385` ([PR #148](https://github.com/Vkobblet/ColorSplit-3D/pull/148), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52114044886), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52114044509/artifacts/17978331384)). A bad signed axis, gap or band count now returns its configuration error before loading the model. The three regressions used a missing model path to prove the validation order. Run `python -m pytest -q tests/test_clearance_pocket.py`.

The six-band CC0 giraffe host/group 4 joint at 65 mm, 0.52 mm repair pitch and 0.25 mm gap passes in -Z. It removes 740.702329 mm³ with 6.365585 mm travel and zero swept or seated intersection. The same pair trial for groups 2 and 3 removed 740.100969 and 738.578234 mm³, respectively. Each trial covers its own pair. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fvalidate-joint-options-before-repair)

## Run a single joint direction on demand

Base `56a1021e34ff4794c1aac2aa32008f7bb16aaba4` ([PR #147](https://github.com/Vkobblet/ColorSplit-3D/pull/147), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52107325518), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52107324281/artifacts/17975089796)). For repeated joint diagnostics with a known axis, `inspect --joint-direction=-Z` performs one directional envelope trial. The default command still tests all six directions. The synthetic CLI compares the selected result with its equivalent entry in the full report and checks that the option requires a joint pair. Run `python -m pytest -q tests/test_clearance_pocket.py`.

The six-band CC0 giraffe host/group 3 trial at 65 mm, 0.52 mm pitch and requested gap 0.25 mm passes five directions. -Z removes 738.578234 mm³ and travels 6.365585 mm, with zero swept and seated intersections. Group 2 removes 740.100969 mm³ over the same travel. Group 3 +Z exceeds the 8% removal cap at 10.7448%. This is pair-only evidence. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Fselect-joint-direction)

## Reuse projected hulls in pocket envelopes

Base `1abc8c0ccad8242785a03e1e8ce1b1245f3bd9b1` ([PR #146](https://github.com/Vkobblet/ColorSplit-3D/pull/146), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52100107264), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52100107171/artifacts/17971893667)). The clearance check shares each convex projected band outline between the cut and verification envelopes. The synthetic passing control uses 18 convex hull calls with six bands, down from 30. One band uses three calls, down from four. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_local_inlays.py tests/test_face_sweep.py`.

At 65 mm, 0.52 mm repair pitch and requested gap 0.25 mm, the CC0 giraffe's host/group 2 joint passes in five directions with six bands. -Z removes 740.100969 mm³ (0.8344%) versus 921.596254 mm³ (1.0391%) with one band. Swept and seated intersections measure zero for that pair. +Z still refuses at 11.3559% against the 8% cap. The candidate matches all six baseline outcomes with a 0.000020 mm³ change in the +Y removed-volume reading. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-pocket-band-hulls)

## Reuse joint preflight across six directions

Base `f3ee6e87bde2b1446194b8df0c72d96c0fbef3ae` ([PR #145](https://github.com/Vkobblet/ColorSplit-3D/pull/145), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52092673118), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52092672523/artifacts/17969945274)). `inspect --joint` now validates the two input solids and measures their starting overlap once per directional audit. The regression measures six original-pair intersection calls on the base and one on the candidate. Individual direction records are identical to six standalone calls. Run `python -m pytest -q tests/test_clearance_pocket.py tests/test_face_sweep.py`.

The one-band CC0 giraffe host/group 2 trial at 65 mm and 0.52 mm pitch starts with 618.053919 mm³ overlap. Five directions pass at 0.25 mm requested gap with zero measured intersection for the swept clearance envelope. The least material removal is 875.707092 mm³ (0.9873%) for -X. +Z refuses at 10072.019742 mm³ (11.3559%) against the 8% cap. The full joint report matches the base byte for byte. This evidence is for one pair. The strict textured model retains its sampler refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Aperf%2Freuse-joint-pair-checks)

## Straight extraction audit for five solid candidates

Base `501fa89a7f12f5873c3b2a4b470ca09407c2b434` ([PR #144](https://github.com/Vkobblet/ColorSplit-3D/pull/144), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52086059365), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52086057584/artifacts/17967190456)). A five-box GLB now reaches the geometry-only assembly trial and returns ten pairs, thirty direction checks and a certified digital extraction order. A six-group control still refuses. Run `python -m pytest -q tests/test_body_audit.py tests/test_assembly_audit.py`.

At 65 mm and 0.52 mm repair pitch, the CC0 giraffe previously stopped at the four-solid limit. Before trimming, the body intersects limbs 2–5 by 618.0539, 616.6617, 618.5255 and 617.4098 mm³. The first allocation retains the body and trims 2470.6510 mm³ from the limb solids. Maximum residual paired overlap is 0.000001131 mm³ under the existing 0.00001 mm³ numerical tolerance. A sampled straight extraction sequence exists, with the body moving +Z first. No complete continuous sequence was certified. The strict textured model still refuses its sampler. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faudit-five-solid-assembly)

## First-hit samples in repair diagnostics

Base `84e634fe370cfa732dd04cfd2fdc20a618bb85f3` ([PR #143](https://github.com/Vkobblet/ColorSplit-3D/pull/143), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52080287885), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52080287150/artifacts/17964606550)). With `inspect --check-visible-deviation`, each sample over 1.5 mm can count once as a first hit against its cleaned source group in 26 axial and diagonal directions. A ray work limit is explicit in the report. The nested-shell CLI control reports zero first hits for nine inner-shell samples above the reference, and the exposed sample control counts a surface point once. Run `python -m pytest -q tests/test_body_audit.py`.

The CC0 giraffe at 65 mm stays within the 0.52 mm grid budget. Group 1 p95 is 2.162105/0.502297 mm versus 2.177292/0.549530 mm at 0.55 mm. It retains 83/1,200 samples above 1.5 mm, with anchors 188, 346 and 324 contributing 30/66, 12/20 and 11/21. None of the 83 is a first hit in the 26 directions tested. This finite screen leaves the strict texture refusal and shape gate in effect. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Finspect-visible-repair-deviation)

## Source island deviations in geometry inspection

Base `3e98bc3c59a5de61aaebfe41bfe60c094ffa5589` ([PR #142](https://github.com/Vkobblet/ColorSplit-3D/pull/142), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52073886467), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52073885044/artifacts/17962015811)). The existing source-to-candidate samples now identify up to five islands ranked by hits above the 1.5 mm reference. On nested synthetic shells the group p95 is 0.425 mm, and the diagnostic identifies nine inner-shell samples above 1.5 mm with a maximum of 29.675 mm. The separate stacked-two split still passes independent STL/3MF re-import with zero assembled overlap. Run `python -m pytest -q tests/test_body_audit.py`.

At 65 mm, the pinned CC0 giraffe's 422-face group has 12 islands, 6 closed, and 70 open edges. The two directed p95 values are 2.386752/0.800407 mm at 0.85 mm and 2.177292/0.549530 mm at 0.55 mm. Sample counts above 1.5 mm are 92/1,200 and 84/1,200. Cleaned face 188 is the leading island at both pitches (30/66 and 29/66). All other existing report fields match the base, and the strict textured export is still a sampler refusal. These samples include internal surfaces. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Flocalize-source-repair-deviation)

## Omitted magnification with fixed face UVs

Base `b93d6409dfbcd6df41205584ca2aebaf3b074c8e` ([PR #141](https://github.com/Vkobblet/ColorSplit-3D/pull/141), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52055296378), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52055296034/artifacts/17954272363)). Two new synthetic positives refused before the change and pass with the existing uniform bilinear proof. A mixed neighborhood and a varying corner still refuse. A local repainted BoxTextured derivative (geometry © 2017 Cesium, CC BY 4.0) with its magnification filter removed goes from zero cuts to one accepted cut. Independent ZIP re-import verifies two closed STL parts, red and blue assembly materials, and zero overlap. Full suite: 502 passed on Debian 13, Python 3.12.14, Qt offscreen. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'omitted-mag and mipmapped'`.

The SHA-pinned CC0 giraffe at 65 mm still refuses its sampler before the first cut. It has a 512 × 512 atlas, minFilter 9987 and omitted magFilter. Only 64 of 598 faces have fixed UVs. Geometry is the next independent check. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-omitted-mag-on-fixed-mipmapped-faces)

## Numerical seam subdivision on multiple sides

Base `b4e9ebd29a9897205292463a6d5e890c1020d416` ([PR #140](https://github.com/Vkobblet/ColorSplit-3D/pull/140), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52048634678), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52048633612/artifacts/17951936537)). The existing conforming subdivision now handles several sides of a coarse triangle in a numerical seam. Opposite winding, unique pairing, the 0.01 mm tolerance and single-solid validation apply. The synthetic GLB moves from voxel closure to paired seam weld, with p95 going from 0.4417 to 0.0036 mm. Independent re-import verifies closed STLs, colors #FC8691 and #87AAEF, and zero overlap. Run `python -m pytest -q tests/test_engine.py -k subdivide_multiple_sides`.

On the SHA-pinned 65 mm CC0 lion, all six cross-support rim pairs had zero samples within the seam tolerance in either direction. The nearest sampled separation is 4.814070 mm, for anchor 0 against either 433 or 443. This does not certify a seam. The original textured lion retains its sampler refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fconform-multiple-numerical-seam-sides)

## Bounded extension of both bridge rims

Base `adf9c3ae890644cb0f9956f2b04abc034fd89629` ([PR #139](https://github.com/Vkobblet/ColorSplit-3D/pull/139), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52042927419), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52042926400/artifacts/17949745933)). A two-rim bridge can extend both rims on a temporary copy. Each must satisfy the existing displacement and cap-clearance checks before the bridge is updated. On a synthetic GLB, sampled p95 improves from 0.7337 to 0 mm. Independent re-import verifies two closed STLs, colors #FC8691 and #87AAEF, and zero assembled overlap. The out-of-range second-rim control still skips exact repair. Run `python -m pytest -q tests/test_engine.py -k pending_bridge`.

On the SHA-pinned 65 mm CC0 lion, rims 0 and 50 yield 34/36 and 80/108 samples within 1 mm of the primary support. Rims 352, 433 and 443 yield 33/63, 19/135 and 19/135 near the secondary support. No rim has samples within 1 mm of both. These samples do not certify cap coverage. The original GLB remains a sampler refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fextend-both-verified-bridge-rims)

## One bounded rim extension on a bridge

Base `43ba6dd535e0830ec8657dc90219987f66768987` ([PR #138](https://github.com/Vkobblet/ColorSplit-3D/pull/138), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52036804014), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52036804208/artifacts/17945659679)). A pending bridge may extend one rim if every other rim is already fully supported. The candidate's synthetic GLB uses bounded extension in place of the base's voxel closure, with p95 improving from 0.7337 to 0 mm. Independent ZIP re-import verifies two closed STL solids, both 3MF colors and zero assembly overlap. A gap over 1 mm and a bridge requiring two sweeps still skip the exact path. Run `python -m pytest -q tests/test_engine.py -k pending_bridge`.

The 268-face and 92-face CC0 lion supports have zero overlap at 65 mm. Their nearest sampled distances to the other surface are both 4.277864 mm, and zero of 4,000 samples per body lie within 1 mm. The full textured lion retains its sampler refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fextend-one-rim-of-verified-bridge)

## Pending bridge between validated closed supports

Base `74bf85e85daef56c0aa48ed6859ff73c45f84e72` ([PR #137](https://github.com/Vkobblet/ColorSplit-3D/pull/137), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52029754546), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52029753014/artifacts/17944396109)). The one pending-attachment retry can now use separate intermediate closed solids as supports. Both rims must certify, and the final union must be a single validated solid. On the synthetic GLB, the local repair replaces voxel closure and reduces sampled p95 from 0.7337 to 0 mm. Re-import verifies two closed STL parts, both 3MF colors and zero assembled overlap. Touching and separated bridge rims still skip this exact path. Run `python -m pytest -q tests/test_engine.py -k pending_bridge`.

On the SHA-pinned 65 mm CC0 lion, the isolated components at anchors 381 and 453 join as a 92-face secondary solid. Its volume intersection with the 268-face body is zero, and exact shell union skips the two solids. The original GLB remains a texture refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fretry-bridge-between-closed-supports)

## Attachment caps spanning overlapping supports

Base `bebaee5584adb25d0df9b7a7d55b1efd23b8c650` ([PR #136](https://github.com/Vkobblet/ColorSplit-3D/pull/136), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52023748639), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52023746808/artifacts/17941917155)). When no attachment can join against the original supports, the solver can now certify the same cap against the validated exact union of overlapping supports. On the two-color synthetic GLB, p95 moves from 0.7881 to 0 mm. Independent re-import verifies two closed STL parts, colors #FC8691 and #87AAEF, and zero assembly overlap. Merely touching and separated supports skip the exact repair. Run `python -m pytest -q tests/test_engine.py -k span_overlapping_closed_hosts`.

For the SHA-pinned 65 mm CC0 lion, none of the six isolated open components at anchors 0, 50, 352, 433, 443 or 453 joins the 268-face host at anchors 64, 146 and 228 within 1 mm. The next check measures a separate supporting component. The original textured asset remains a sampler refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fretry-against-overlapping-closed-hosts)

## Connected volume overlaps for four closed shells

Base `331f41ea1664071683243af36c0027fcf7a6b401` ([PR #135](https://github.com/Vkobblet/ColorSplit-3D/pull/135), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52016062581), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52016060496/artifacts/17937848745)). The four-shell synthetic GLB changes from voxel closure to exact union, with p95 moving from 0.7121 to 0 mm. Independent re-import verifies two closed STL parts, both 3MF colors and zero assembly overlap. A mutually overlapping trio and a fourth touching shell fail the connected positive-overlap check. Run `python -m pytest -q tests/test_engine.py -k 'four_closed_shells or four_shell_union'`.

The four-shell CC0 cow subset at face anchors 44, 98, 152 and 334 moves from 26,168 voxel faces to 242 exact faces. The 65 mm subset's directed sampled p95 moves from 1.732152/0.789615 mm to 0.926139/below 0.000001 mm. On the lion, none of the 187 misses for component 228 was a first hit across 26 axial and diagonal views. Both original textured assets retain their sampler refusals. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Funion-four-connected-shells)

## Exact union of three overlapping closed shells

Base `a1b0465e591b778dc838d427280050de242607bb` ([PR #134](https://github.com/Vkobblet/ColorSplit-3D/pull/134), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52002577948), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/52002576661/artifacts/17933226771)). A three-shell synthetic GLB only used voxel closure on the base. All three shells now join by Manifold when connected by positive overlaps and each contributes volume outside the others. The sampled p95 goes from 0.425 to 0 mm. Independent re-import verifies two closed STL solids, both 3MF colors and zero overlap. Touching, disjoint, contained and collectively covered shells skip the exact repair. Run `python -m pytest -q tests/test_engine.py -k 'overlapping_closed_shells or closed_shell_union or three_shell_union'`.

The 65 mm lion at 0.55 mm pitch has zero first hits for the 156 component-0 samples above 1.5 mm across 26 axial and diagonal views. The isolated CC0 lion components at face anchors 64, 146 and 228 join as a single 268-face solid. The full textured model remains a separate sampler refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Funion-three-overlapping-shells)

## Local caps with straight boundary subdivisions

Base `4a7e4114c71828ed5706274eac976b32bbc4a946` ([PR #133](https://github.com/Vkobblet/ColorSplit-3D/pull/133), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51995296714), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51995295687/artifacts/17929464338)). A GLB with a straight rim side divided by an existing vertex now uses a local cap. The rim normal is measured across the complete loop, and a straight subdivision must continue forward. Triangulation preserves the boundary vertices. The same control with a concave turn skips the local cap. CLI sampled p95 decreases from 0.4417 mm to 0 mm. Independent re-import verifies two closed STL solids, colors #FC8691 and #87AAEF, and zero overlap. Run `python -m pytest -q tests/test_engine.py -k pentagonal_gap`.

At 65 mm and 0.55 mm pitch, none of the 156 samples above the lion component-0 shape threshold were first hits in six axial views. That result adds to the zero axial first hits among 187 misses for component 228. The repair acceptance and the original texture refusal are unchanged for the full asset. The next check adds oblique views. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fcap-collinear-rim-vertices)

## Bounded coplanar polygon caps

Base `0b5f85666432e38d1cabb9bb9eca4322678d1ac9` ([PR #132](https://github.com/Vkobblet/ColorSplit-3D/pull/132), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51987917276), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51987917167/artifacts/17928027023)). A synthetic pentagonal gap now uses the local planar cap path. The original CLI fell back to voxel closure. Sampled p95 decreases from 0.4417 to 0 mm; independent ZIP re-import verifies two closed STL volumes, both 3MF colors and zero assembled overlap. The span limit, coplanar neighbors, convexity, simple-contour check and single-solid validation apply. Run `python -m pytest -q tests/test_engine.py -k pentagonal_gap`.

In the SHA-pinned CC0 lion main group, component anchors 228 and 0 account for 187 and 156 samples exceeding 1.5 mm in the 1,200-sample run at 0.55 mm pitch, respectively. The six-axis first-hit check found zero visible samples among the 187 misses for anchor 228. This sample does not establish visibility at other angles. The lion main group already has six open contours of mixed geometry. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fcap-small-polygonal-gaps)

## Finer voxel candidate within both shape limits

Base `3078dbe38ddc6319bac139e5366a1d3b5f1648e7` ([PR #131](https://github.com/Vkobblet/ColorSplit-3D/pull/131), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51980990296), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51980988483/artifacts/17924654588)). The 28 mm grooved synthetic control has coarse directed p95 of 0.3250/0.5526 mm and finer p95 of 0.3833/0.3833 mm. The base refuses at a 0.45 mm limit because one direction worsens. The candidate selects the finer repair and exports; the 0.35 mm control refuses. Run `python -m pytest -q tests/test_engine.py -k trade_error`.

At 65 mm the SHA-pinned CC0 lion main group still has 69 open edges. At 0.55 mm pitch, source-to-candidate p95 decreases from 7.924573 to 7.612343 mm and candidate-to-source from 0.800061 to 0.511925 mm. The sampled error remains above the default 1.5 mm budget. The original GLB sampler outcome is separate. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faccept-voxel-refinement-within-shape-limit)

## Coincident seams measured against the longer edge

Base `be5f120decafbdfd9abeb21b0cc503bc4950705a` ([PR #130](https://github.com/Vkobblet/ColorSplit-3D/pull/130), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51973837014), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51973836081/artifacts/17922476141)). Comparing the shorter segment to the longer supporting line avoids amplifying tiny discrepancies outside the seam. Opposite winding, continuous coverage and the 1e-8 mm tolerance apply. A synthetic two-color GLB changes from voxel closure to coincident seam weld and improves sampled p95 from 0.4417 mm to 0 mm. Independent re-import verifies both closed STLs, colors #FC8691 and #87AAEF, and zero overlap. Run `python -m pytest -q tests/test_engine.py -k seam`.

On the SHA-pinned CC0 lion at 65 mm, group 4 has three boundary edges and repairs to a 206-face solid. Its directional sampled p95 goes from 0.7393/0.7966 mm to below 0.000002 mm in both directions. Group 1 still relies on voxel fill with 69 open edges in the source, and the original textured model refuses its sampler before export. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fcoincident-seam-long-edge)

## Bounded midpoint check for thin concave support

Base `36c9ad9ca4cf7e7465575d13bb40631265d57579` ([PR #129](https://github.com/Vkobblet/ColorSplit-3D/pull/129), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51966292089), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51966290786/artifacts/17918908161)). A thin roof over a tunnel can support a planar cap at the sweep midpoint even when the endpoint enters the tunnel. The synthetic GLB now uses bounded extension in place of voxel closure and moves both sampled p95 values from 0.6821 to 0 mm. Independent re-import verifies two closed STL solids, colors #FC8691 and #87AAEF, and zero overlap. An excessive gap and a pocket through part of the cap still preclude the local repair. Run `python -m pytest -q tests/test_engine.py -k thin_concave_support`.

On the SHA-pinned CC0 cow at 65 mm, the 334-face main group still has 78 open edges and no single-solid candidate at 0.55 mm pitch. The 396-face host contains no sampled boundary points of either four-edge rim at 0, 0.5 or 1 mm. At 1 mm it can certify only 7/13 cap triangles for each of rims 24 and 34. The original textured GLB remains a texture refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fcheck-thin-concave-rim-support)

## Bounded rim extension against a newly joined host

Base `4d09b09886da1e0dc709a9a424de21ba56da81b3` ([PR #128](https://github.com/Vkobblet/ColorSplit-3D/pull/128), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51959930270)). A pending rim can now use the same displacement limit on the single retry against the newly validated host. On the synthetic GLB, the base used voxel closure and the candidate uses bounded extension. Both sampled p95 values move from 0.5273 to 0 mm. The reverse sampled maximum moves from 4.0184 to 2.9948 mm. Independent re-import verifies both STL solids, both 3MF colors and zero overlap. Beyond-limit and partial-support controls still skip the exact repair. Run `python -m pytest -q tests/test_engine.py -k staged_bounded_extension`.

The SHA-pinned CC0 cow geometry report at 65 mm and 0.85 mm pitch is identical before and after. The main group has 334 faces, 11 islands, 3 watertight islands and 78 open edges. It provides no single-solid candidate or corresponding p95. The other five groups pass with sampled p95 below 0.000001 mm in each direction. The isolated seven-component group (anchors 44, 98, 152, 0, 10, 258 and 296) already joins as a 396-face solid. The full cow remains a sampler refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fretry-bounded-rim-extension)

## Benchmark module execution and CC0 cow replay

Base `a1876e2dfd86e18ee733603dc0a8e23c6491212c` ([PR #127](https://github.com/Vkobblet/ColorSplit-3D/pull/127), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51952273016), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51952272547/artifacts/17913622648)). The saved command `python -m benchmarks.run` stopped at the controls import. The module and script now resolve the same controls. The manifest-pinned CC0 cow at 65 mm refuses both strict and repair-lossy before geometry with `texture_sampling_unavailable` and no ZIP. Its 512 × 512 atlas declares mipmapped minification (9987), omits magnification and has 510 of 578 faces with varying UV corners. The stacked-two synthetic control exports through the same runner and passes the independent ZIP audit. Run `python -m pytest -q tests/test_benchmark_bambu.py -k entry_point`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fbenchmark-module-entrypoint)

## Bounded extension into a concave host

Base `97d2ad8a85c29ba61f7463063d6efcf75630a7cd` ([PR #126](https://github.com/Vkobblet/ColorSplit-3D/pull/126), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51946393656), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51946404894/artifacts/17912065493)). On a synthetic GLB with a pocketed host and a detached planar rim, the base fell back to voxels. The candidate certifies the entire displaced cap in the same validated host at the existing sweep limit. The directed sampled p95 values improve from 0.6821/0.6821 mm to 0/0 mm. The reverse sampled maximum remains 2.7797 mm, down from 5.8426 mm. Independent re-import verifies two STL solids, colors #FC8691 and #87AAEF, and zero assembled overlap. A pocket intersecting the cap and a gap beyond the limit still preclude local repair. Run `python -m pytest -q tests/test_engine.py -k bounded_rim_extension`. The SHA-pinned CC0 deer at 65 mm still lacks verified support for rims 526 and 536 in the original closed components or the 554-face joined host within 1 mm. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fverify-concave-rim-extension)

## Declared nearest wrapping in mixed-sampler scenes

Base `b9638c45e1b1a32064640ee76f8c6c8b571a31ee` ([PR #125](https://github.com/Vkobblet/ColorSplit-3D/pull/125), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51938883235), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51938875313/artifacts/17909265042)). A material with both filters NEAREST can now use bounded UV mapping before the scene-wide bilinear proof required by another material. Missing minification and clamp-center crossings still refuse. The two-material BoxTextured repaint now exports with score 1 across 20 audited cells. Its independent re-import verifies #0100E1 and #008900 with zero overlap. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k mixed_material_filter`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-mixed-scene-nearest-wrap)

## Bounded wrapping with both filters declared nearest

Base `29032d3befff06e5d7fc10c57b3d775e639c44d5` ([PR #124](https://github.com/Vkobblet/ColorSplit-3D/pull/124), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51920103309), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51920096122/artifacts/17901531717)). A scene with declared NEAREST filtering can now run bounded clamp or mirror mapping and the complete bilinear equivalence proof. Equal contributors guard against nearest tie changes after reflection. Mixed contributors and unproved UV crossings still refuse. BoxTextured now exports with score 1 over 20 audited cells and reimports #0100E1 and #008900 with zero overlap. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'linear_clamp or linear_mirror or wrap_sampler'`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-declared-nearest-wraps)

## Bounded texture wrapping across mixed materials

Base `841adc9419757e329aac22b7d0b6314db10169ad` ([PR #123](https://github.com/Vkobblet/ColorSplit-3D/pull/123), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51913809796), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51913804762/artifacts/17898957529)). When one material requires a mandatory bilinear proof, another with NEAREST minification and omitted magnification can now use its bounded wrap mapping before the same proof. Missing minification and clamp-center crossings still refuse. BoxTextured goes from refusal to score 1 over 20 audited cells and reimports #0100E1 and #008900 with zero assembled overlap. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k mixed_material_filter`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-mixed-material-texture-wraps)

## Explicit mixed base-level texture filters

Base `cbff0c977ae41fea8fdd78ebc74d8a0cdc38206a` ([PR #122](https://github.com/Vkobblet/ColorSplit-3D/pull/122), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51907302676), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51907297079/artifacts/17895879711)). Declared NEAREST and LINEAR filters in either order now require the complete bilinear equivalence proof and existing bounded clamp and mirror mapping when applicable. The BoxTextured repaint now exports with score 1 across 20 audited cells and reimports #0100E1 and #008900 with zero assembled overlap. Unlike contributors and unproven wrap crossings still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'linear_clamp or linear_mirror'`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-mixed-texture-filters)

## Wrapped nearest minification with omitted magnification

Base `3d2b8adc2a4fba55bd96258b363e09120d7f76f0` ([PR #121](https://github.com/Vkobblet/ColorSplit-3D/pull/121), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51901660866), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51901655279/artifacts/17894500473)). Bounded clamp and mirror addressing now require the complete bilinear proof before certifying omitted magnification with authored NEAREST minification. The BoxTextured clamp repaint now exports with score 1 across 20 audited cells and reimports #0100E1 and #008900 with zero overlap. Mixed neighborhoods and boundary crossings still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'linear_clamp or linear_mirror or vertex-omitted'`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-nearest-wrap-omitted-mag)

## Bounded texture wrapping with omitted magnification

Base `050ba04e8d97cee49362dd155caa75c3b04801c5` ([PR #120](https://github.com/Vkobblet/ColorSplit-3D/pull/120), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51889186973), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51889181897/artifacts/17888928423)). With authored LINEAR minification and omitted magnification, the bounded clamp and mirror UV mapping can now run before the mandatory bilinear proof. Clamp-center and mirror-tile crossings and mixed contributors still refuse. The clamp-wrapped BoxTextured repaint now exports with score 1 across 20 audited cells and reimports #0100E1 and #008900 with zero assembled overlap. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'linear_clamp or linear_mirror or vertex-omitted'`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-linear-wrap-omitted-mag)

## Proven linear minification with omitted magnification

Base `d7dfbb8308fe9ea0b4a106a47ba98544352b59e8` ([PR #119](https://github.com/Vkobblet/ColorSplit-3D/pull/119), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51881832285), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51881824639/artifacts/17886138178)). Declared LINEAR minification with omitted magnification now uses the mandatory bilinear equivalence proof. A mixed neighborhood still fails the filter proof, and omitted minification grants no new certification. BoxTextured goes from refusal to score 1 across 20 audited cells with #0100E1 and #008900 and zero re-imported overlap. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex-omitted`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-linear-minification-omitted-mag)

## Proven equivalence when magnification is omitted

Base `92388dde59f26dff81bf3c0b0906438354c250de` ([PR #118](https://github.com/Vkobblet/ColorSplit-3D/pull/118), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51875460889), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51875455658/artifacts/17883217137)). With declared nearest minification and absent magnification, the importer can now certify uniform bilinear contributors and enable the exact vertex-color masking audit. If the optional proof fails, the existing nearest assumption still cannot certify varying vertex RGB. Missing minification remains excluded from this proof. The BoxTextured repaint now exports with score 1, 20 audited cells, #0100E1 and #008900, and zero re-imported overlap. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex-omitted`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Fprove-omitted-magnification)

## Vertex RGB masking at exact texel centers

Base `a41400311985a132b0547afb760f5ff36b437583` ([PR #117](https://github.com/Vkobblet/ColorSplit-3D/pull/117), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51868647961), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51868641260/artifacts/17880916373)). An authored zero-scale transform with an exact texel center previously passed the filter proof but refused harmless vertex RGB variation. The existing footprint audit now runs in this scope. The contributing red channel and off-center transform still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex-texel-center`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faudit-texel-center-vertex-rgb)

## Vertex RGB masking with proven nearest magnification

Base `2dbad9383f1c2141e7d3543d872db56d51b25294` ([PR #116](https://github.com/Vkobblet/ColorSplit-3D/pull/116), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51862966315), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/51862959088/artifacts/17878882324)). Mipmapped GLB faces with verified fixed UVs and declared nearest magnification may now use the texel footprint audit for varying vertex RGB. A nonzero red texel at the sampled coordinate still refuses, and changing one UV corner prevents the filter proof. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k mipmapped_glb_magnification_on_fixed_face_uv`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faudit-nearest-magnification-vertex-rgb)

## Vertex RGB masking with proven linear neighborhoods

Base `edfb86e96603a33ca8d0470d02c0afe22f393c0c` ([PR #115](https://github.com/Vkobblet/ColorSplit-3D/pull/115), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50809389546), [Windows ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50809375093/artifacts/17439579960)). A GLB with a red texel outside bilinear support previously failed the vertex audit after passing the uniform-neighborhood proof. The existing proof permits reuse of the budgeted texel scan. A nonzero red contributor still blocks the vertex audit, and a mixed neighborhood still fails import. The local Cesium BoxTextured repaint (CC BY 4.0) now exports with score 1 across 20 footprints. Re-import verifies #0100E1 and #008900 and zero overlap. Eighteen focused tests passed. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'mipmapped_glb_magnification_on_fixed_face_uv or vertex_rgb_factors'`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faudit-linear-vertex-rgb-footprints)

## Vertex RGB masking on covered nearest texels

Base `dd397df9f26ca537dfcdfa38671fc496749bf8e3` ([PR #114](https://github.com/Vkobblet/ColorSplit-3D/pull/114), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50797856653), [Windows portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50797856253/artifacts/17437136501)). One nonzero red texel outside all sampled columns previously blocked export. With declared nearest filtering, the audit now checks each face's varying channels against each positive-area covered texel inside the existing scan budget. The contributing-red control still refuses. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex_rgb_factors`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faudit-vertex-rgb-by-texel-footprint)

## Vertex RGB masked by a black texture channel

Base `20ced6d372803a9056f6aebbeaf2d42371587f76` ([PR #113](https://github.com/Vkobblet/ColorSplit-3D/pull/113), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50789046099), [Windows portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50789448808/artifacts/17432652344)). An opaque textured GLB previously refused when its only varying vertex color channel was red and every decoded red texel was zero. The bounded proof uses the same RGB bytes as the sampler and checks every pixel before ignoring variation. A single contributing red texel of value 1 still refuses. The synthetic GLB now audits 320 texel cells, exports with score 1, and reopens colors #0033C2 and #001C3E with zero assembled overlap. Eight focused tests passed on Debian 13 and Python 3.12.14. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex_rgb_factors`. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faudit-black-texture-channel)

## Vertex RGB masked by an authored zero material factor

Base `440affb2c24766fdd03fa392aa4dcb562652a202` ([PR #112](https://github.com/Vkobblet/ColorSplit-3D/pull/112), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50778896174), [Windows portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50778920329/artifacts/17427463935)). A two-color GLB whose red vertex multiplier varies within one triangle previously refused at `interpolated_vertex_color` despite an authored zero red material factor. The candidate preserves authored material factors in the default UV path and proves exact equality of the surviving RGB channels on each face. Every corner still needs valid RGB, and an authored red factor of 1e-12 remains a refusal even when the sampled red byte rounds to zero. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex_rgb_factors`.

The synthetic GLB now exports with score 1 and 320 audited texel cells. Independent ZIP/STL/3MF re-import confirms colors #0033C2 and #001C3E. A local repainted Cesium BoxTextured control (CC BY 4.0, explicit linear magnification) also goes from refusal to score 1, with 20 audited cells and colors #0000E1 and #008900. Both have sampled shape p95 0 mm and zero assembled overlap. All six focused tests passed on Python 3.12.14. A black-red-channel atlas with a nonzero red material factor still reproduces the next refusal. [Candidate PR and CI](https://github.com/Vkobblet/ColorSplit-3D/pulls?q=head%3Afix%2Faudit-zero-masked-texture-rgb)

## Exact per-face vertex RGB in the texel audit

Base `141b3a26615c3998d6e5f45a9360ea4f7904cd3e` ([PR #111](https://github.com/Vkobblet/ColorSplit-3D/pull/111), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50766934534), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50766965604/artifacts/17423876037)). A textured span with two multipliers across faces previously refused the audit, even though each face had exactly equal RGB corners. The candidate proves equality and valid range on each face, uses its own multiplier in the color table and keeps a 64-table cache for each span. Existing filter and coverage checks remain active. Both normalized 8- and 16-bit controls with an altered single corner still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex_rgb_factors`.

The normalized 16-bit control now exports with score 1 and 320 audited cells, verified RGB #2B33C2 and #B91C3E, and 0 mm³ overlap after independent ZIP/STL/3MF re-import. A local Cesium BoxTextured repaint with one face using a distinct tint and explicit linear magnification audits 20 cells and reopens both colors with zero overlap.

## Texel audit for a constant vertex multiplier

Base `6b0e75d7bf0ea6629ffda58f9782a64f7b831788` ([PR #110](https://github.com/Vkobblet/ColorSplit-3D/pull/110), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50758616198), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50758638601/artifacts/17419342467)). A textured GLB with normalized UNSIGNED_SHORT COLOR_0 had correct decoded preview colors but refused the texel audit. If all RGB corners in a textured span have exactly the same finite multiplier from 0 to 1, the candidate multiplies the material factor by that RGB in both preview and texture sampling. The existing coverage audit can then verify the result. A single changed corner and a separate face with a different constant multiplier remain explicit refusal controls. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k vertex_rgb_factors`.

The original synthetic GLB now exports with score 1 and 320 audited texel cells. Independent ZIP/STL/3MF re-import confirms both colors and 0 mm³ overlap. A repainted Cesium BoxTextured control (CC BY 4.0) with a constant vertex tint and proven linear magnification audits 20 cells and reopens colors #0000E1 and #BC0000 with zero overlap. The focused suite passed 15 tests.

## Linear glTF vertex color multipliers on textured faces

Base `f8c0623e744f8d197afa0cebe855250eb2beec82` ([PR #109](https://github.com/Vkobblet/ColorSplit-3D/pull/109), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50749783234), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50749803174/artifacts/17414909344)). A normalized UNSIGNED_SHORT COLOR_0 accessor multiplied the texture by the raw RGB divided by 255, saturating both colors to white. The textured preview and texture span now share one conversion. Unsigned RGB is divided by the component maximum while valid linear FLOAT remains unchanged. The candidate matches FLOAT for face RGB, decoded corner factors and per-hit sampling. The 8-bit control continues to match, and the existing CLI proof still refuses at `interpolated_vertex_color`. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k normalizes_vertex_rgb_factors`.

An independent untextured FLOAT/UNSIGNED_SHORT pair imports the same face colors. The next experiment will verify that a single constant multiplier for an entire textured span can use existing texel coverage checks, with varying corner colors preserved as a refusal control.

## Normalized unsigned glTF texture coordinates

Base `184855b3a7dffe974171b98b1974319bf6580633` ([PR #108](https://github.com/Vkobblet/ColorSplit-3D/pull/108), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50741702266), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50741718053/artifacts/17411594704)). The base interpreted normalized unsigned UV integers as raw values, including when the reader flipped V. A 16-bit GLB refused as monochrome while its matching FLOAT control exported two colors. The candidate preserves the authored top-left accessor, converts unsigned values to 0–1 using the storage maximum, and uses the decoded data for both face and texel checks. A declared UV transform uses the normalized values from its selected set. Invalid non-normalized integer UVs refuse explicitly.

The cached 16-bit GLB now exports red and blue with score 1, sampled p95 0 mm and zero overlap on independent ZIP/STL/3MF re-import. The SHA-pinned original crab still refuses on its sampler. Focused verification passed 24 checks. Reproduce the 8- and 16-bit, transformed UV1 and malformed controls with `python -m pytest -q tests/test_gltf_base_color_filter.py -k decodes_normalized`.

## OBJ repeat texture indices at floating-point seams

Base `9d872f039b12a509ff90f0f3f20dff764e088a81` ([PR #107](https://github.com/Vkobblet/ColorSplit-3D/pull/107), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50733191936), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50733207542/artifacts/17409212833)). The remainder of a tiny negative OBJ UV can round to 1. On U it indexed beyond the atlas, and on V the resulting negative row selected the opposite edge. The sampler now limits each index to the last texel before restoring OBJ's V-up orientation. Exact integer seams still wrap to zero. The base failed three of four repeat controls. The candidate passes all 21 import tests. Two closed OBJ controls reproduced a monochrome refusal for negative V and a load error for negative U plus V. Both now export blue and red with score 1, sampled shape p95 0 mm and zero assembled overlap after independent re-import. Reproduce with `python -m pytest -q tests/test_io.py -k repeat_uv_just_below`.

The geometry-only deer check held on the 554-face host. At 65 mm scale the exterior witnesses for anchors 526 and 536 are 2.985337 mm from its surface. A ray along each cap axis first enters at 3.587929 mm. The allowed 1 mm sweep cannot support those rims.

## Bounded extra subdivision for concave cap clearance

Base `f14987573b25064bc7dd5ef03f07515c3f97300c` ([PR #106](https://github.com/Vkobblet/ColorSplit-3D/pull/106), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50726244269), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50726304054/artifacts/17407200126)). A cap with at most four triangles still uncertain after level four gets one extra subdivision and at most 16 additional interior-ball checks. The 0.00001 mm clearance and complete coverage requirements still apply. The same synthetic two-color GLB goes from voxel fill at sampled p95 0.6583 mm to exact local closure at 0 mm. Both print bundles independently reopen with two colors and zero overlap. Reproduce the near-slot positive and the through-slot and exhausted-depth negatives with `python -m pytest -q tests/test_engine.py -k clearance_from_concave`.

In the SHA-pinned CC0 deer, use the verified 432-face host (anchors 0, 50, 241, 390, 377 and 483) and the open attachments anchored at 228 and 334. Two triangles that exhausted the prior limit now certify. The base used voxel fallback with 19,096 faces and directed sampled p95 of 0.815849/0.791193 mm. The candidate builds one 554-face solid with directed p95 of 0/0 mm and a 2.22217 mm sampled reverse maximum. The single production call on the isolated eight original components also joins. The whole model still has other openings and refuses its original texture filter.

## One retry for dependent attachment rims

Base `1d366214c069d2156a6447e497ea9207bf2a6beb` ([PR #105](https://github.com/Vkobblet/ColorSplit-3D/pull/105), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50719418383), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50719958589/artifacts/17403938166)). In a synthetic two-color block, an open upper attachment receives support only after the lower attachment closes and joins the body. The solver can defer such a rim and test it once against a validated joined host. The second pass requires full cap containment. Geometry with unsupported remaining parts still refuses this route. The same GLB went from voxel fill at p95 0.4618 mm to staged closure at 0 mm. Independent ZIP/STL/3MF re-import verified both colors and zero overlap. Run `python -m pytest -q tests/test_engine.py -k 'interface or buried_cap'` (20 focused checks passed).

For the checksum-pinned CC0 deer, normalize to 65 mm and weld and clean as in _prepared. The isolated group with anchors 0, 50, 241, 390, 377 and 483 had 18,572 faces after the base voxel fallback. One staged repair yields a 432-face solid. Directed sampled p95 falls from 0.830136/1.128707 mm to 0.000001/0.000003 mm. The sampled reverse maximum is 3.922592 mm. The entire deer still refuses local repair and independently fails its texture check.

## Numerical inset for near-contact rims

Base `e9b25d58b16b8b1faf5ae641750f93586d0fb81a` ([PR #104](https://github.com/Vkobblet/ColorSplit-3D/pull/104), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50712710301), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50712704033/artifacts/17400329270)). On the SHA-pinned CC0 deer at 65 mm, neither 15-edge rim (components 526 and 536) reaches full coverage within the 1 mm sweep limit. Nine points per edge gave 83/135 inside the best closed host at 1 mm and 113/135 at 3 mm. The eight-edge rim of component 50 has 6/8 vertices inside host 0 and falls within 0.00001 mm of every supporting half-space. A 0.0001 mm inset brings the entire cap within the original strict interior clearance. The existing shape, color and volume checks apply.

For isolated components 0, 50, 241 and 390, base voxel fallback produced 18,006 faces and directed shape p95 of 0.825039/0.842015 mm. The candidate produced one 312-face solid with directed p95 of 0.000001/0.000001 mm. The maximum sampled reverse error is still 4.4925 mm. No full deer export was produced. The synthetic regression tests both sides of the receiver plane, insufficient sweep length and larger crossings. Reproduce with `python -m pytest -q tests/test_engine.py -k 'interface or buried_cap'` (18 passed locally).

## Numerical clearance for planar rims already contained in a convex host

Base `9aae4d4a69ca75fbc70d0bea10b8779dd8b24db8` ([PR #103](https://github.com/Vkobblet/ColorSplit-3D/pull/103), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50706171339), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50706165547/artifacts/17397733900)). On the checksum-pinned CC0 deer, normalize to 65 mm and apply the weld and cleanup from _prepared. The five-edge rims on components anchored at faces 241 and 390 lie entirely inside convex component 0. Their least supporting-plane clearance is 0.00000647 mm, below the existing 0.00001 mm cap clearance. The base sweep also refused them because the rims are already inside. The candidate permits a sweep of at most 0.0001 mm for fully contained rims and still requires the original clearance at the translated cap. Convexity keeps the added side walls within the host.

The isolated 246-face group formed by components 0, 241 and 390 now joins as one 280-face solid. The base voxel fallback produced 16,866 faces and directed sampled p95 values of 0.81088 and 0.79219 mm. Both directed p95 values are 0 mm after the local repair. The full deer has nine open components, including seven outside this local repair, and independently still refuses its texture filter. The synthetic sloped-rim regression exercises the repair and export, plus a clearance budget that is too short and a partly exterior rim. Run `python -m pytest -q tests/test_engine.py -k 'interface or buried_cap'`.

## Linear magnification for fixed mipmapped face UVs

Base `8dd73e0ed0dcf7da82b31337ab527a643d15989c` ([PR #102](https://github.com/Vkobblet/ColorSplit-3D/pull/102), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50699411026), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50699400323/artifacts/17395872897)). The base refused fixed per-face UVs with explicit linear magnification and mipmapped minification on a shared, nonuniform atlas. The candidate requires equal authored UV corners first and then runs the existing bounded uniform-bilinear-contributor proof. An exact texel center beside a different color and an off-center point surrounded by matching texels now export both colors with verified zero overlap. A fixed point with positive weights on two colors and a uniform neighborhood with a moving UV corner still refuse. The focused tests passed 20/20. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'fixed_face_uv or constant_transformed_uv or reported_at_export'`.

The identical repainted Cesium BoxTextured GLB (CC BY 4.0) with explicit linear magnification refused on the base and now exports red and blue. The report counted 20 audited texture footprints. Independent ZIP/STL/3MF re-import confirmed both colors and 0 mm³ assembled overlap. The original SHA-pinned crab and a local explicit-linear variant both still refuse.

## Nearest magnification for fixed mipmapped face UVs

Base `c42d805c1c154db9f1bf071cb451da7baa1b1ad0` ([PR #101](https://github.com/Vkobblet/ColorSplit-3D/pull/101), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50692873001), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50692865018/artifacts/17393177440)). A two-color GLB with different fixed UV points on its faces refused because its material used mipmapped minification. The existing uniform-image and declared zero-scale proofs do not apply to the fixture. The candidate decodes the authored UV accessor and requires exactly equal UV corners on every triangle of the relevant material. With explicitly nearest magnification those triangles have one reachable base-level texel each. A one-corner change and explicit linear magnification remain refusal controls for this patch. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'fixed_face_uv or reported_at_export'`.

The cached SHA-pinned CC0 crab declares minFilter 9987 with omitted magnification and remains refused. Its genuinely varying face UVs also refuse in a temporary comparison with explicit nearest magnification.

## Coincident seams with different subdivisions on both sides

Base `a362c1c19639e9e32f4ebce4d95fd801e0b170ad` ([PR #100](https://github.com/Vkobblet/ColorSplit-3D/pull/100), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50686892295), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50686909666/artifacts/17390064282)). A synthetic block with splits at 1/4 and 1/2 on opposite sides of the same seam had four unmatched edges and refused the exact path. The new path matches every edge against unique continuous, oppositely wound collinear coverage and subdivides at existing interior vertices. On the same GLB through the CLI, sampled shape p95 falls from 0.425 mm with the base voxel fallback to 0 mm. Both archives independently reopen two colors with zero assembled overlap and the sampled score is 1. The 0.002 mm offset and older missing-face controls still refuse. Reproduce with `python -m pytest -q tests/test_engine.py -k 'coincident_seam or one_to_many'` (11 passed locally).

On the checksum-pinned CC0 penguin, normalize to 65 mm and run the weld, uniqueness, nondegeneracy and normal repair steps from _prepared. Minimum face IDs are 40 and 80 for the 20- and 52-face components. Sample nine equally spaced points on each of the nine incident rim segments with at least one endpoint more than 1 mm from the other rim. Two of the five segments on component 40 coincide at sampled points with component 106, an open two-triangle patch. Its partial contact with the other three reaches 4.441 mm separation. No other component had surface distance below 0.25 mm on the four sampled segments of component 80. Adding component 106 yields 36 boundary edges across the 74 faces and still refuses exact repair. This measurement is independent of the source texture refusal.

## Exact T-junctions on a shared coarse triangle

Base `bbdfeacbc26149bf228ff155569f40a21e834bd2` ([PR #99](https://github.com/Vkobblet/ColorSplit-3D/pull/99), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50680664795)). Before the change, synthetic colored blocks with two or three split sides on one triangle had six or nine unmatched boundary edges and both refused the exact repair. The candidate pairs each coarse edge with a complete, unique reverse collinear chain, splits the affected face in place, and validates one closed Manifold solid. Both blocks export with shape p95 0 mm, sampled color score 1, all source region witnesses verified after round-trip, and zero assembled overlap. A 0.002 mm offset, the earlier offset and missing-face controls still refuse the exact path. Local focused tests passed 9/9 on Debian with Python 3.12.14. Reproduce with `python -m pytest -q tests/test_engine.py -k 'coincident_seam or one_to_many'`.

The checksum-pinned CC0 penguin and the isolated 20/52-face torso still refuse this exact repair. At 65 mm scale, four rim vertices on the 20-face component are 4.0464 mm from the other rim and two on the 52-face component are 3.4388 mm away. The other rim vertices are within 0.000002 mm of the opposite rim. Investigate the remaining openings independently of the texture audit.

## Conforming coincident boundary cycles

Base `41669cafc1329fa123ccd69accd4a898536fec49` ([PR #98](https://github.com/Vkobblet/ColorSplit-3D/pull/98), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50674707627), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50674697382/artifacts/17385756435)). After the ordinary weld, a zero-gap boundary cycle can consist of a single coarse edge and a complete reversed collinear chain. Split the existing face at the chain vertices, with no movement, and require a single Manifold volume. The path refuses genuine holes and branches, and the existing sampled shape and color checks still gate export.

The two-color block passes the new repair with sampled p95 0 mm and zero assembled overlap. A 0.002 mm source offset and a missing face fail the exact check. The pinned CC0 penguin and isolated torso still refuse. Run `python -m pytest -q tests/test_engine.py -k 'coincident_seam or one_to_many'`.

## Conforming one-to-many numerical seams

Base `0a4be965aa9c87743091c75dcc269cbb2ade306b` ([PR #97](https://github.com/Vkobblet/ColorSplit-3D/pull/97), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50667413715)). An unmatched boundary vertex can split a unique interior point of an opposing edge within 0.01 mm. Only one side of a triangle is split. The complete conforming boundary must still pass unique opposite-winding pairing, watertightness and Manifold validation. The step adds no cap and keeps the original boundary-size limit.

The subdivided two-color block now reaches paired seam welding. The wide-gap and missing-face controls refuse. Both the pinned CC0 penguin and the isolated 20/52-face torso pair refuse exact seam welding. Run `python -m pytest -q tests/test_engine.py -k 'one_to_many or seam_weld or matching_numerical'`.

## Reproducible isolated-host repair benchmark

Base `5c97e4f0b5738dfa9fa823c1e363ee647a6be80b` ([PR #96](https://github.com/Vkobblet/ColorSplit-3D/pull/96), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50649669129), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50649657526/artifacts/17375558112)). The local benchmark takes source face anchors, reconstructs the remaining host and verifies each complete cap before joining. It reports both sampled p95 distances on identical seeds and fixed source witness distances. Diagnostics never export parts.

At 0.85 mm the CC0 penguin hybrid has forward/reverse p95 0.8055/3.9407 mm against 0.8109/3.9663 mm for the full voxel reconstruction. At 0.566667 mm it gives 0.5588/3.8050 mm against 0.5588/3.8141 mm. Both witness distances go to zero at either pitch, while global error remains above 1.5 mm. Synthetic controls verify one successful join and refuse a slot-exposed cap, an unavailable host and a wholly internal attachment. Run `python -m pytest -q tests/test_isolated_attachments.py`.

The remaining open torso borders contain three boundary vertices landing on the interior of opposite edges. See NEXT_STEPS.md for the verified candidate seam and the unmatched gaps.

## Buried caps inside validated concave hosts

Base `2e1955487ce3e70a62a828e2255bf43415344c42` ([PR #95](https://github.com/Vkobblet/ColorSplit-3D/pull/95), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50643220960), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50643209494/artifacts/17373301911)). Existing positive Manifold hosts with concavities can accept an attachment when the entire new cap has interior clearance. The proof subdivides only uncertain triangles at bounded depth. A cap spanning a slot is still refused even though its rim vertices are all inside the host. The existing convex supporting-plane and sweep checks still apply. Run `python -m pytest -q tests/test_engine.py -k 'concave_host_boundary or buried_interface'`.

The synthetic GLB moves from voxel fill at p95 0.6583 mm to exact union at p95 0.0000 mm and reopens with both colors and zero assembly overlap. For the CC0 penguin, none of the five original closed shells contains the two rims. Both full caps pass the clearance proof against a separately reconstructed host after removing the attachments. The diagnostic Boolean union preserves the two recorded witnesses at 0.0000 mm, with reverse p95 3.9407 mm. The hybrid path has not been added to the exporter. See NEXT_STEPS.md.

## One finer retry after a voxel shape refusal

Base `34531b295c288a2514033e29be7f3f463d27a6f0` ([PR #94](https://github.com/Vkobblet/ColorSplit-3D/pull/94), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50636461842), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50636449939/artifacts/17370661510)). A voxel candidate exceeding the shape limit now gets one attempt at two-thirds of the original pitch, with the existing 0.4 mm minimum and grid cap. The original source samples are reused, and the finer result replaces the first only if neither directed p95 worsens and one improves. The full geometry, color and assembly gates remain in force. Run `python -m pytest -q tests/test_engine.py -k 'voxel_shape_retry or shape_refusal'`.

A grooved two-color control changes from shape refusal to verified export at the same 0.65 mm test limit. On the nearest-only CC0 penguin at 65 mm, the retry improves reverse p95 from 3.9663 to 3.8141 mm and lowers the two recorded visible witness distances from 2.0534/1.7920 to 1.3570/1.3490 mm. The penguin still refuses the 1.5 mm full shape limit. Both 38-face source components have eight-edge planar rims, with all rim vertices inside the coarse reconstruction. Full cap containment by a verified host remains open.

## Preserve surface detail in voxel repair

Base `c284b5c18d3a0c4a9087e850c2f2b9f7797f46b8` ([PR #93](https://github.com/Vkobblet/ColorSplit-3D/pull/93), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50629654575), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50629642963/artifacts/17367532951)). In the opt-in voxel fallback, a raster that already encloses a region can yield a valid filled solid without morphological closing. Select it only when neither directed sampled p95 worsens and at least one improves in the 1,024-point screen. The normal shape, color, assembly and export checks still apply. Run `python -m pytest -q tests/test_engine.py -k 'voxel_fill_preserves_groove or raw_shell_leaks'`.

The synthetic 1.9 mm groove first hits at Z = 27.625 mm after repair, compared with Z = 31.875 mm on the close-and-fill baseline. Reverse p95 drops from 1.0071 to 0.7250 mm. The CLI round trip verifies both colored print parts and zero overlap. The leaking-raster control retains close-and-fill. At 0.85 mm the nearest-only CC0 penguin improves from 4.4324 to 3.9663 mm reverse p95 and from 369 to 307 samples above 1.5 mm. The two visible wing witnesses go from 1.5586 and 1.8981 mm to 0.9575 and 1.0605 mm. Two of the original 18 visible witnesses remain above the limit, on separate 38-face components. The penguin still refuses the full 1.5 mm geometry gate. The original mipmapped input still uses the existing sampler refusal.

## Separate clamp regions in one primitive

Base `5ba884f5c18130103b6f202170dd31335b62709c` ([PR #92](https://github.com/Vkobblet/ColorSplit-3D/pull/92), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50623660902), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50623649351/artifacts/17364904145)). A primitive can contain exterior edge regions and interior CLAMP_TO_EDGE regions on separate faces. Each triangle is verified against the two outer centers before applying the pointwise clamp to its corners. Shared vertices at a center agree exactly. A triangle crossing an outer center, a nonrepresentable replacement center or an unlike contributing color still refuses. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'clamp_separate_regions or shared_center_vertex'`.

The three accepted synthetic exports reopened two watertight STL parts, red and blue 3MF objects and zero overlap. A CC BY BoxTextured repaint with both clamped edges in one primitive also changes from refusal to verified export. Its print STLs match the inputs sliced for the A1 in PR #88 byte for byte.

The next geometry-only replay on the original CC0 penguin reproduces 4.4324 mm reverse p95 after voxel repair. Two closed flippers contribute 98 of 369 samples above 1.5 mm. Exterior visibility is still unverified. See NEXT_STEPS.md.

## Separate mirrored tiles in one primitive

Base `a64c47971de6ecdd11db37508885e4a9f718f92c` ([PR #91](https://github.com/Vkobblet/ColorSplit-3D/pull/91), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50618171964), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50618161219/artifacts/17362604266)). Each triangle independently maps its mirrored coordinates inside the outer centers of its one tile. Positive odd, negative odd and even secondary tiles no longer cause a primitive-wide refusal. A shared vertex has the same mapping in each passing incident triangle. Crossings and unlike contributing colors still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'separate_tiles or shared_vertex'`.

The three accepted synthetic exports reopened both colors, two watertight STL parts and zero assembled overlap. A CC BY BoxTextured repaint with two mirror tiles in a single primitive also changes from refusal to a verified red/blue export and retains byte-identical print STLs to the control sliced on the A1 in PR #88.

## Linear sampling on a single-texel axis

Base `8cb59b1bad0001430de262af33b7ff98baed5c00` ([PR #90](https://github.com/Vkobblet/ColorSplit-3D/pull/90), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50612456455), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50612446549/artifacts/17361030441)). Varying 1×8 and 8×1 atlases used to refuse under clamp or mirror when the singleton coordinate spanned tile boundaries. Every tap on that axis addresses the same texel, so the proof now maps it to 1/2. Four GLBs change from refusal to export with both colors, watertight STL parts and zero assembled overlap on independent re-import. Four controls where the other axis reaches an unlike texel still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k linear_wrap_on_single_texel_axis`.

The CC BY BoxTextured repaint with a varying 1×8 atlas and U spanning −3 to +3 also exports under both modes. Both 3MF colors and zero overlap reopen independently. Its print STL bytes match the files sliced on the A1 in PR #88.

## Clamp beyond the outer texel centers

Base `ef4e8bb00b07af1cb6bc15788097735127b2e657` ([PR #89](https://github.com/Vkobblet/ColorSplit-3D/pull/89), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50606353546), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50606339922/artifacts/17358301868)). Explicit non-mipmapped linear clamp now passes when every transformed triangle corner of a primitive lies on the same outer side of one texel center on the clamped axis. A representable canonical center keeps the opposite-edge weight exactly zero when reusing the repeat proof. A primitive crossing the center, a nonrepresentable center and an actually sampled unlike color still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k linear_clamp`.

The CC BY BoxTextured repaint with a varying 8×2 atlas exported after its UV transform put the two meshes on opposing clamped edges. Both 3MF colors and zero assembled overlap passed independent re-import. Its print STL bytes match the inputs sliced in Bambu Studio for PR #88.

## Mirror inside one signed tile

Base `08266106c42a2133335f9f9d75d0e6936545f296` ([PR #88](https://github.com/Vkobblet/ColorSplit-3D/pull/88), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50601100633), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50601087511/artifacts/17355497920)). Explicit non-mipmapped linear MIRRORED_REPEAT now passes the wrap gate when every transformed corner of the primitive lies between the outer texel centers of one signed tile on the mirrored axis. Odd tiles undergo affine reflection before the repeat-based audit. Seven synthetic cases change from refusal to export. A genuinely contributing texel after reflection and a tile crossing still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'linear_mirror or linear_clamp'`.

The independent ZIP audit reopened two watertight STL parts, red and blue 3MF objects and zero assembled overlap for each accepted control. The CC BY BoxTextured repaint also passed with its varying 8×2 atlas after a UV transform placed it in a mirrored odd tile. Its print STL bytes match the inputs sliced in Bambu Studio for PR #88.

## Clamp inside the outer texel centers

Base `9388e01e8789228133093189f36185e6851e92d9` ([PR #87](https://github.com/Vkobblet/ColorSplit-3D/pull/87), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50594876023), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50594868075/artifacts/17353611422)). The GLB wrap gate used to refuse varying atlases even where explicit non-mipmapped linear clamp and repeat address identical texels. The proof checks the actual transformed face corners per clamped axis, using the decoded image dimensions and exact endpoints. Seam footprints and offsets into them still refuse. The earlier RGBA footprint and export gates still apply. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k linear_clamp`.

The interior U, interior V and transform-into-interior controls reopened two watertight STL parts, both 3MF colors and zero overlap. Their print meshes match the STL bytes sliced for the PR #85 A1 control. The existing CC BY BoxTextured repaint with an 8×2 atlas now also exports after changing wrapS to clamp, with both colors and zero overlap on re-import. Changing the diagonal control to MIRRORED_REPEAT still reproduces an unsupported wrap. See NEXT_STEPS.md.

## Exact zero-weight bilinear contacts

Base `b6fd52da1222908890b1d4598b1a8a1a4b180cb5` ([PR #86](https://github.com/Vkobblet/ColorSplit-3D/pull/86), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50589659548), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50589647401/artifacts/17350509046)). Three CLI GLBs used to refuse on contact with closed support despite zero weight. Exact clipping in barycentric coordinates now checks for a point strictly inside the support, including when UVs collapse to a line or point. A shared limit of 4,096 exact checks keeps the proof bounded. Moving each case 2⁻¹² into positive weight still refuses. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'support_against_uv_triangle or exact_checks_share_budget'`.

The independent ZIP audit reopened both colors, two watertight print STLs and zero assembled overlap in all three accepted controls. Their print STLs matched the prior Bambu Studio A1 slice inputs byte for byte. A follow-up changes only wrapS to CLAMP_TO_EDGE on the interior diagonal control and reproduces the unsupported-wrap refusal. See NEXT_STEPS.md.

## Bilinear support across repeated UV tiles

Base `657810a0259b58a92459ae89f9827fca7620f787` ([PR #85](https://github.com/Vkobblet/ColorSplit-3D/pull/85), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50585311773), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50585302188/artifacts/17349771578)). The repeated 8×8 atlas control and its negative whole-tile offset previously refused. Rational clipping finds two blue support squares in the bounds of each red UV triangle and no intersection. Refinement checks every spatial copy within the shared budget. The shifted refusal control has one blue bilinear footprint of positive area and no blue nearest footprint. A large repeat range with a product exceeding int64 still refuses before expansion. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'diagonal_triangle or contributing_neighbor or bounds_expansion'`.

Independent ZIP re-import confirmed two closed STL parts, both 3MF colors and zero assembled overlap for each accepted repeat control. Both exported print STLs match the bytes sliced in Bambu Studio for the PR #85 diagonal control at 0.2 and 0.4 mm. A separate exact contact fixture reproduces the next refusal, with zero barycentric area at contact and positive area after a 2⁻¹² endpoint shift. See NEXT_STEPS.md.

## Bilinear support on diagonal UV triangles

Base `cffba88c91c2abaa087f65f17995d3b53989eaeb` ([PR #84](https://github.com/Vkobblet/ColorSplit-3D/pull/84), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50579831910), [portable ZIP](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50579830958/artifacts/17347566098)). A red triangle with maximum U+V of 0.90 used to refuse because its enclosing rectangle reaches a blue texel whose bilinear support starts at U+V = 1.125. The candidate checks for a separating axis between the triangle and the closed support square before dropping an unlike texel. The periodic-offset twin also exports. Moving the triangle to reach U+V = 1.20 still refuses because the blue texel contributes despite its nearest cell remaining outside the triangle. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'diagonal_triangle or contributing_neighbor'`.

The independent ZIP audit reopened two watertight STL parts and both 3MF colors in each accepted control. Assembled overlap and the STL to 3MF volume difference measured 0 mm³. In 7,200 seeded comparisons against rational barycentric clipping, the new calculation never excluded an intersecting square. The next repeat-copy fixture already reproduces the rectangle fallback: two periodic blue support squares overlap the bounds and neither intersects the triangle under exact clipping. See NEXT_STEPS.md.

## Uniform neighborhoods for non-mipmapped linear filtering

Base `4c5ba8b1fdb95a26e7905c8095d731c111831f49` ([PR #83](https://github.com/Vkobblet/ColorSplit-3D/pull/83), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50574216290)). A varying-UV two-color model with explicit linear minification and magnification previously refused even when all bilinear contributors within each face's UV bounds agreed. The candidate verifies those bounded neighborhoods before reusing the nearest audit. The color boundary, repeat seam and mipmap controls still refuse.

The CC BY BoxTextured repaint with nonconstant UVs passed strict CLI export and independent re-import with both intended colors, 32 audited footprints and zero assembly overlap. The original penguin's mipmapped filter remains unsupported.

## Exact texel-center magnification

Base `a3dd7cd684c82426ec3f84752db2755f9b595fa1` ([PR #82](https://github.com/Vkobblet/ColorSplit-3D/pull/82), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50569134239)). Zero-scale glTF UVs fixed at texel centers used to refuse linear or unspecified magnification on a varying atlas. Both magnification filters evaluate to the same texel at these exact centers. The new proof checks float32 representability and exact half-texel coordinates. Off-center and nonzero-scale controls still refuse. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k min_filter_on_constant`.

The linear-light 1 × 1 box mip of the red/blue synthetic atlas differs from either original swatch by 199.29 RGB units. The approved fixed UVs select magnification. The CC BY BoxTextured repaint yielded red and blue, zero assembly overlap and 20 checked footprints. The unchanged CC0 penguin still refuses its varying mipmapped atlas.

## Bounded exact scans for larger glTF swatches

Base `436fbaf7ef37cc6f6f531140cd9cbb24323bda8d` ([PR #81](https://github.com/Vkobblet/ColorSplit-3D/pull/81), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50563496452)). The former 4,096-pixel ceiling refused otherwise constant 512 × 512 mipmapped swatches. The exact RGBA proof now scans up to 262,144 single-frame pixels, with native extrema for opaque RGB and RGBA. Tests check a changed last texel, a 513 × 513 budget refusal and color-key alpha. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'constant_texture_sampling or transparent_key'`.

The checksum-pinned penguin has a genuinely varying 512 × 512 atlas, with minFilter 9987 and no explicit magnification filter. Its original GLB still refuses on texture sampling. Keep its separate nearest-only geometry refusal at p95 4.4324 mm independent of the original texture.

## Bounded sweeps into thin receiving solids

Base `b48e7df42f36dda3a4620590ba6ff66c8a64ee82` ([PR #80](https://github.com/Vkobblet/ColorSplit-3D/pull/80), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50558077233)). A full 1 mm sweep overshot a 0.2 mm receiver despite a feasible shorter sweep. The repair now intersects supporting-plane constraints along the existing sweep direction and checks full cap containment at the selected distance. Partial coverage and out-of-budget controls still skip extension. Run `python -m pytest -q tests/test_engine.py -k thin_interface`.

The thin-receiver GLB exported via the CLI and reopened in the independent audit with both colors, score 1.0, zero overlap and p95 shape deviation 0.3571 mm. On both remaining crab contours, 19/30 samples reached the nearby body within 1 mm, with farthest first hits at 3.06107 mm. The unrelated checksum-pinned CC0 penguin refused at `texture_sampling_unavailable` on its original atlas. Use that held-out case for the next inspection.

## Bounded attachment extension

Base `f29612fa4cf4aba2e156c5753eb238cc0e45911b` ([PR #79](https://github.com/Vkobblet/ColorSplit-3D/pull/79), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50552123969)). A separated synthetic attachment previously used voxel repair. The candidate opts into a bounded outward sweep when every cap vertex can enter one convex solid and the source component lies behind its rim plane. The shape limit still governs export. Reproduce with `python -m pytest -q tests/test_engine.py -k 'extends_complete or extension_requires or skips_rim'`.

The synthetic GLB exported through `bounded_interface_extension` with p95 zero, score 1, two reopened colors and zero assembly overlap. The production helper united the isolated 14- and 92-face crab components. The entire nearest-only crab still refused after voxel repair at p95 5.9861 mm.

## Concave caps at buried interfaces

Base `dc01615d4be7762e668fe4777abda6bbda31dce7` ([PR #78](https://github.com/Vkobblet/ColorSplit-3D/pull/78), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50546389209)). A buried six-edge concave attachment previously failed local cap creation. The repair now triangulates simple planar loops and retains strict convex-body containment of every new triangle. The regression rejects partial coverage and self-crossing contours.

The isolated crab experiment moved the 16-edge rim 1 mm along +Y. It produced 14 cap triangles with a minimum 0.087901 mm supporting-plane margin and 32 side triangles. Union with the 92-face neighbor gave one positive solid. At 4,000 prepared and 2,000 source samples the directional p95 values rounded to zero. Directional maxima were 0.1879 mm and 0.3203 mm. This rim movement exists only in the experiment. The remaining crab interfaces require separate verification.

## Direct union of overlapping closed shells

Base `fc52714a7075b76edd45d667e6111fc0fec3f6af` ([PR #77](https://github.com/Vkobblet/ColorSplit-3D/pull/77), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50540428221)). Opt-in repair can unite two closed shells if both contribute volume outside their overlap. Nested, touching and separated shells skip this path. Reproduce with `python -m pytest -q tests/test_engine.py -k 'overlapping_closed or closed_shell_union'`.

The synthetic GLB preparation produced 36 faces instead of the preceding voxel path's 20,496. Command-line export and independent re-import confirmed both colors, sampled p95 0.0000 mm and zero overlap. The nearest-only crab still refused after voxelization at p95 5.9861 mm.

The six remaining samples on the crab's 16-edge loop hit the neighboring closed surface along +Y at approximately 0.8616 mm. Translating the 16 vertices and 16 edge midpoints by 1 mm along +Y placed all 32 inside the 92-face body. This is perimeter evidence. Before introducing an attachment, verify the full cap and assess the swept exterior surfaces.

## Opt-in weld of paired numerical seams

Base `fd103a608bd69d62159f4c857c770c8f886aebf3` ([PR #76](https://github.com/Vkobblet/ColorSplit-3D/pull/76), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50533997160)). Open components with complete, uniquely matched and oppositely directed boundary edges can now be welded at a maximum separation of 0.01 mm. The weld moves paired vertices to midpoints and rejects collapsed or duplicated faces before Manifold validation. Run `python -m pytest -q tests/test_engine.py -k 'matching_numerical or complete_boundary'`.

The synthetic GLB now prepares 16 faces where voxel repair previously prepared 25,888. The command-line export reported p95 0.0000 mm and agreement 0.99775. The independent audit confirmed both colors, closed parts and zero assembly overlap. Larger gaps, incomplete boundaries and repair-disabled inputs retain their previous handling.

The closest oppositely directed edge between the crab's large open loops differs by 2.69178 mm in maximum endpoint distance. None match within 0.01 mm. The candidate continued through voxel repair and refused the same 5.9861 mm shape error. Further investigation can isolate the 16-edge loop against its nearby closed body without loosening the seam tolerance.

## Repair of buried attachment interfaces

Base `212be204ce5df28ea04f309bf21d961b47c991f4` ([PR #75](https://github.com/Vkobblet/ColorSplit-3D/pull/75), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50528878077)). Opt-in repair can now join a bounded number of components when each added closure triangle lies strictly inside one existing convex solid. Candidate repair keeps the normal Manifold and shape, color and assembly gates. Run `python -m pytest -q tests/test_engine.py -k buried_interface` for the positive buried attachment and negative gap, touching and partial-coverage controls.

The synthetic two-color open attachment went from 20,496 prepared faces via voxelization to 36 via local closure and union. Its command-line export and independent re-import passed with sampled p95 0.0000 mm, both colors and zero overlap. The nearest-only CC0 crab still refuses at p95 5.9861 mm. The four small loops on two pieces have their vertices inside closed bodies. None of the vertices of the remaining 15-, 15- and 16-edge loops lie inside any closed body. That observation establishes a limit of the current repair path and motivates checking for matching open interfaces.

## Local cap for small planar gaps

Base `add450ebc00385cbaea532073459eea9a66ace46` ([PR #74](https://github.com/Vkobblet/ColorSplit-3D/pull/74), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50522527985)). Opt-in repair now tests a local cap before voxelization. It considers up to 64 boundary edges and requires simple, convex triangles or quads with a diameter of at most twice the repair pitch and coplanar exterior neighbors. Manifold and the existing shape, color and assembly checks still gate export. Run `python -m pytest -q tests/test_engine.py -k 'small_planar or local_cap'`.

The synthetic two-color GLB with an open planar patch went from a 49,176-face voxel repair to a 24-face local cap at geometry preparation. Candidate p95 was 0.0000 mm, both colors reopened and assembled overlap was zero. The local cap skips the small noncoplanar recess and large flat loop controls. The nearest-only CC0 crab still refused at the shape threshold after voxelization with p95 5.9861 mm.

## Directional error in voxel repair

Base `26e099c295ecd62bfd25665824f8f9e57a84dbbd` ([PR #73](https://github.com/Vkobblet/ColorSplit-3D/pull/73), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50515723225)). The shape refusal formerly reported only the larger sampled p95 and the combined maximum. The report now includes separate metrics and counts above the shape limit for each direction. The 1.5 mm gate still uses the larger unrounded p95. Reproduce the missing direction control with `python -m pytest -q tests/test_engine.py -k shape_refusal`.

On the nearest-only CC0 crab at 0.85 mm voxel pitch, prepared-to-source p95 was 0.8516 mm with 0/4000 above threshold. Source-to-prepared p95 was 5.9861 mm with 631/2000 above threshold. All 631 were inside the repaired solid. Of these, 32 points on 18 faces were observable on the source with first-hit rays from its exterior. The sampled rays used the 26 axis/diagonal directions and both face normals. Their worst verified-visible deviation was 4.5218 mm. The remaining points had no first-hit witness in those directions. Finer pitches of 0.65 and 0.55 mm still refused at p95 5.7679 and 5.7023 mm. No candidate ZIP was produced.

The 676-face welded mesh has five open components when split with `repair=False`: two with 32 faces and two four-edge loops each, two with 27 faces and one 15-edge loop each, and one with 14 faces and a 16-edge loop. Trimesh's default component split repairs the two four-edge-loop components during the split and reports three open components. Use the unrepaired topology before evaluating any closure.

## Mipmap sampler with a fixed UV sample

Base `e4e2c7cecae293bdbcc5832bd56955a1aa64074a` ([PR #72](https://github.com/Vkobblet/ColorSplit-3D/pull/72), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50509467457)). A closed two-color solid with a varying shared atlas previously rejected minFilter 9987 even when both authored UV scale components were zero and magFilter was explicitly nearest. The candidate now verifies the fixed texel per surface, including minFilter 9729. Partial UV collapse, unsupported minification and unspecified or linear magnification remain refusal controls. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k min_filter_on_constant`.

A locally repainted CC BY BoxTextured with the same fixed-UV scheme round-tripped red and blue. The audit checked 20 footprints and measured zero overlap. The unchanged original crab uses varying UVs. Its nearest-only repair diagnostic still requires investigation of the 5.9861 mm sampled p95 shape error.

## glTF filtering with masked color channels

Base `ac27cd88828c6fb115508097c2ae0644e73e7246` ([PR #71](https://github.com/Vkobblet/ColorSplit-3D/pull/71), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50503365712)). A closed test solid used 4×4 swatches with variation only in green and a mipmapped sampler. The base refused even when the authored green factor was zero. The candidate can verify that the resulting material color is constant. It exports with clamp and repeat, and still refuses nonzero green factors of 0.00001 and 1. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k constant_texture_sampling`.

A locally repainted CC BY BoxTextured with mirror wrap and wide UVs reopened as red and blue, with 20 checked footprints and zero assembly overlap. The unchanged CC0 crab still refuses at `texture_sampling_unavailable`. Its nearest-only diagnostic copy still has a separate open-geometry failure.

## Independent audit of indexed print parts

Base `8fb5194970f6182823eb0fdac29088b30fc08610` ([PR #70](https://github.com/Vkobblet/ColorSplit-3D/pull/70), [CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50497395390)). The independent audit previously refused valid mixed and all-indexed print bundles with its two-STL check. The candidate reopens each indexed part and pairs it to the named assembly object. Automated controls cover STL, mixed and all-indexed inputs, an open indexed part and overlapping assembled parts. Reproduce with `python -m pytest -q tests/test_export_roundtrip.py -k independent`.

The independent CLI verified both the all-STL and mixed BoxTextured controls. Both retained red and blue assembly materials, with zero measured overlap and per-part volume differences below 0.007 mm³.

## Cross-slicer acceptance and indexed print jobs

Base `9f57e751e373b07f3828426bb678c96e8c3419fc` ([PR #69](https://github.com/Vkobblet/ColorSplit-3D/pull/69), [Windows artifact](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50492062653/artifacts/17311402027)). [OrcaSlicer and Bambu Studio](benchmarks/README.md#orcaslicer-comparison) produced the same layer counts at both nozzle sizes. OrcaSlicer generated upper STL supports under the supplied presets.

The benchmark previously counted only one part in a mixed STL/3MF bundle and rejected an all-3MF print bundle. Now it counts both formats under `print/` and submits each separate file with its own extension. The real Bambu CLI sliced both mixed BoxTextured jobs and the numerical indexed fallback. `python -m pytest -q tests/test_benchmark_bambu.py` covers mixed and all-indexed bundles and rejects an assembly-only archive. The independent post-export audit still assumes two STLs and is the next step.

## Licensed A1 digital acceptance, 19 December 2026

Base `b8400a848dc1a1cbcd7fa5d9bf5159e970dde7d5` ([PR #68](https://github.com/Vkobblet/ColorSplit-3D/pull/68), [Windows package CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/50474974485)). The repainted BoxTextured control round-tripped both colors and both closed solids, then passed separate Bambu Studio A1 STL slices at 0.2 and 0.4 mm. See the commands and evidence in [benchmarks/README.md](benchmarks/README.md#digital-a1-check-19-december-2026).

The benchmark counted success with a missing report, no plate, or an empty toolpath. A JSON `null` report crashed the sampler. The candidate requires explicit success from both the CLI and its report, one plate, and a nonempty toolpath. Four negative controls and a positive control run with `python -m pytest -q tests/test_benchmark_bambu.py`. The patched runner also accepted both actual 0.4 mm STL slices.

- Local alpha: `0.1.0a0` / `v0.1.0-alpha`. Main is the conservative uniform-axis solver. The independently tested adaptive seam solver stays on `experiment/adaptive-color-seams`; do not present branch results as main benchmark results.
- Main benchmark software at `04724220472d79d9a467f1c790915ca07454f485` (see also source.sha256 in the evidence ZIP). 33 models: 30 public assets, three synthetic controls, 65 mode runs. 0/30 public exported in either mode, 1/3 controls exported at 99.825% sampled color score. No claims about unseen models, actual fit or strength.
- Positive control: both print STLs and both fit-coupon STLs reopened as single positive volumes; both 3MF objects reopened, with zero measured assembled overlap. Actual Bambu Studio digital slices of the two print STLs passed with A1 PLA at 0.4 mm and 0.2 mm. No print jobs were sent. The application does not invoke Bambu itself.
- Verification: clean Python 3.12 environment on Linux, PySide6 Essentials offscreen GUI with acceptance and refusal, 23 automated tests; transient zero-volume mass-property warnings in the main intersection backend. Linux PyInstaller onedir smoke ran the CLI through positive fixture export. No build or interactive Windows 10/11 verification; the CI recipe is ready.
- Exact Deadlock assets were not used. Licensed analogs and immutable hashes are listed in the benchmark manifest, not included in the repository. No sign-in, model uploads, purchases, or changes to LiveDesk Engine.
- Publication: the GitHub connector can read the owner's profile but has no create-repository action. GitHub web creation reaches sign-in and CLI has no logged-in GitHub session. No public repo or release was created; preserve the local Git bundle including branch history and original MIT source.

## Next verified experiment

1. Diagnose reverse surface error on the known cat/orc/human inputs. Report both the existing bidirectional error and error for samples on demonstrably exposed surfaces; do not lower or remove a gate silently. Validate with controls with hidden internal surfaces and with genuinely removed thin parts.
2. Use the existing benchmark runner on untouched SHA-pinned holdout models; compare strict and opt-in results separately. Add pigment placement/sequence only after collision tests.
3. For shallow planar color regions, prototype independent straight-in inserts with common-plane envelope proof, bounded feature thickness, and peg/cavity overlap checks. Continue reporting exactly which regions and models are unsupported.
4. To resume, run `python -m pip install -e ".[test,gui]"`, `python -m pytest -q`, then use `benchmarks/run.py` with a separate output directory. Recover earlier results from the evidence archive, not from assumptions. Never send local G-code to hardware without separate authorization.

## Connected face colors and print-file geometry, 15 December

Base c98b490 and release v0.5.0-beta.1 (7f5e0d3) both wrote a two-color ZIP for the three-color stripe controls. At 65 mm, 0.4 mm nozzle, 0.25 mm gap and 4000 samples, 0.195 mm and 1.625 mm stripes were entirely missing at global scores 0.99675 and 0.98425. Commit cb0d578 refuses both, reporting #F9EB32 and affected surface areas 41.19 and 343.28 mm². The positive stack still exports with score 1.0. Reproduce with `python -m pytest -q tests/test_color_regions.py tests/test_engine.py`.

Same strict settings on licensed GLBs, source beta vs candidate. Fresh Kenney deer refused at single_volume_required (0.12/0.11 s, 107/107 MiB peak process RSS); Kenney orc likewise (0.05/0.04 s, 105/105 MiB); CesiumMan refused at color_threshold (0.65/0.49 s, 135/135 MiB, sampled shape p95 rounded to 0.0 mm). These single Linux runs include import and split; no regional output fidelity or minimum wall thickness exists for the refused exports. Sources and licenses are in benchmarks/inputs.csv.

A second regression moved a 3.2 mm socket 4 mm laterally while preserving bounds, volume and closure. The previous print-file verifier accepted the substitute. Print triangles are now checked after reload at the writer's precision. Reproduce with `python -m pytest -q tests/test_export_roundtrip.py -k move_socket`. Both this check and the captive-head insertion control are digital.

The beta and 455e273 both exported the marked and unmarked GLB atlas twins at global score 1.0. The seven-point GLB texture guard accepts the unmarked twin and reports source_texture_color_lost on the marked twin. This samples supported nearest/repeat UVs and does not bound smaller unsampled islands. Reproduce with `python -m pytest -q tests/test_color_regions.py -k off_center`. Independent hand-painted Microsoft Avocado (CC0, Khronos asset revision 6927e3f720516e33929f0361d564a2c075f4b3d2) refused single_volume_required in both beta and 455e273.

## Texel footprints

Starting point be3a8d3, draft PR #42. The single-texel GLB control catches a paint island between all seven former probes. Clip the complete nearest-repeat footprint in barycentric space and reject unsupported interpolation or a footprint exceeding the work budget. A separate triangle control finds the exact axial boundary at 5 mm and rejects a 4.9 mm cut. This only proposes planar separators for the existing two-piece solver.

Existing voxel repair gave sampled shape p95 of 2.1369 mm for Avocado and 3.4004 mm for the deer, exceeding the 1.5 mm limit. CesiumMan still failed the color threshold. Continue with a closed-solid export regression at a texture seam crossing face interiors.

## External glTF color images

Base 2fa71f4, PR #42. A closed two-color GLB with a missing external base-color PNG was accepted using the material fallback. Import now marks that color data as unchecked and the print solver refuses. A missing metallic/roughness image still permits the same color split. Reproduce both cases with `python -m pytest -q tests/test_color_regions.py -k missing_external`.

## Corrupt external GLB base-color image

Base 2cd0783 (#45) accepted the synthetic closed two-color model when its external PNG contained invalid bytes. After checking the declared base-color image with Pillow, the print solver returns texture_sampling_unavailable. The metallic/roughness-only control still exports parts. Run `python -m pytest -q tests/test_color_regions.py -k missing_external`.

## Closed solid with a texture seam crossing face interiors

Base d9f146b refused the GLB with color_threshold. Interpolate source UV at the sampled surface points used to rank cuts, then require the full texel-footprint check for textured faces and the connected-region area check for flat-colored faces. A default CLI run exported two verified STLs at Y=1.625 mm, sampled score 1.0, two reopened assembly witnesses, and 0 mm³ measured overlap in the assembled pose and across 26 insertion poses. Reproduce with `python -m pytest -q tests/test_color_regions.py -k closed_box_with`. No physical fit claim.

## Active material sampler selection

On 7dbb5c9 a clamp sampler used only by metallic/roughness prevented a valid CLI export. The candidate checks wrapping on the selected triangle materials' base-color textures. The same GLB exports with colors #3E66DC and #F83D48 when only roughness is clamped and refuses when base color is clamped. A mixed flat-cap/textured-shell control exports at the off-grid 1.625 mm cut and verifies assembly overlap. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k clamp` and `python -m pytest -q tests/test_color_regions.py -k closed_box_with`.

## Embedded GLB color data

On 09b0e74, corrupt PNG bytes referenced through an embedded GLB buffer view could leave material fallback colors exportable. Check and decode the image bytes used by active base-color materials. The new negative control expects texture_sampling_unavailable. The same corrupt bytes in a metallic/roughness slot still permit the color split. Run `python -m pytest -q tests/test_color_regions.py -k corrupt_embedded`.

## Base-color data URI and session handoff

The synthetic GLB on 02a6b9c accepted material fallback when its base-color data URI contained invalid PNG bytes. The fixed build checks the decoded payload. A valid PNG data URI retains both expected print colors in the reopened 3MF. Run `python -m pytest -q tests/test_color_regions.py -k corrupt_data_uri` and `python -m pytest -q tests/test_gltf_base_color_filter.py -k data_uri`.

## External glTF image buffer views

Base 1352092 (#50) accepted a closed two-color glTF when its base-color image view in model.bin contained undecodable bytes. Check the view against the declared buffer length and actual file bytes before attempting to decode. The valid external-buffer fixture exports and retains both expected colors in the reopened 3MF. The damaged metallic/roughness control still splits. Run `python -m pytest -q tests/test_color_regions.py -k corrupt_external_buffer` and `python -m pytest -q tests/test_gltf_base_color_filter.py -k external_image_buffer_view`.

## Per-material GLB UV transforms

On b093a89 (#51) the synthetic shell with separately transformed cap and side materials refused at color_threshold. Reuse the material-tag and UV accessor adapter from #35 at 6a28e83. Feed the transformed repeat UVs to face colors, sampled cut fitting and full texel coverage. The GLB now exports at 1.625 mm with red and blue in the reopened 3MF and zero measured assembly overlap. Changing just the cap offset produces a refusal. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k independent_uv`.

## Rotated alternate UV set

Base c5b119f (#52) refused a 90-degree TEXCOORD_1 shell at color_threshold when transformed V sat on a texel row boundary. The V-up conversion selected green instead of the intended red and blue row. Keep transformed UVs in glTF top-left space in preview, candidate sampling and the full footprint audit. The fixture now exports at 1.625 mm with both intended colors in 3MF and zero measured overlap. An incompatible cap offset still refuses. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k independent_uv`.

## Repeat boundary parity

Base 11b9418 (#53) selected the wrong row for plain glTF UVs at V=0.5 and V=0 while the identity-transform path selected the expected row. Restore top-left GLB coordinates before nearest quantization in the plain path. The synthetic control checks V=0.5, -1/256, 0 and +1/256 in face colors, fitting samples and complete texel footprints. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k repeat_rows`.

## Repeat seam precision

Base 16a17f8 (#54) refused a closed GLB as monochrome because the importer's V-axis flip rounded distinct float UVs near zero to the same value. Preserve the authored float accessor through a temporary custom attribute during import. Both small signed UV fixtures now export at Y=-1.625 mm with red and blue in the reopened 3MF and zero measured assembly overlap. The smaller fixture also exercises rounding of modulo to 1. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k repeat_seam_inside`.

## Tiny repeat-seam paint island

Base 5652dea (#55) exported a closed synthetic model at a sampled score of 1.0 while missing a green patch immediately across V=0. The clipped footprint was lost to an absolute barycentric area threshold. Use local fan determinants to distinguish nonzero footprints from degenerate polygons. The CLI now refuses with source_texture_color_lost and identifies the green color. The matching control keeps both expected colors in the reopened 3MF. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k tiny_island`.

## Oblique texel contact

On 4f5a43b (#56), clipping a triangle that was exactly tangent to a green texel corner produced a small nonzero floating-point area. For small nonzero numerical footprints, confirm the area with rational clipping of the original coordinates. The tangent fixture contributes no green and a paired offset of 2^-40 still reports green. The full CLI tiny-island control remains in the suite. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'oblique_texel or tiny_island'`.

## Closed oblique-contact shell

Base fc73fa7 (#57) exports the tangent GLB, but replacing the tangent with a tiny green overlap causes the solver to drop the exact red/blue separator and report blue as lost. Preserve texture-derived separators for represented colors so the full footprint audit diagnoses the actual green loss. The tangent exports at 1.625 mm and the reopened 3MF retains red and blue with zero measured overlap. The overlap control identifies green and creates no ZIP. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k print_export_with_oblique`.

## Dense texel audit profile

Base b149f98 (#58). Microsoft Avocado (CC0, Khronos glTF-Sample-Assets revision 6927e3f720516e33929f0361d564a2c075f4b3d2) has 682 faces. The benchmark forces nearest/repeat in a temporary copy and keeps the image and mesh. Reproduce with `python benchmarks/texel_audit.py /path/to/Avocado.glb` and add `--profile` to inspect clipping. Source SHA-256 is ccc9c3ce56423720b09399c2351537207cd5a65f859f9e6e2f30922762f3abd4.

The base profile performed 506,944 floating-point clips and zero exact-clipping fallbacks. It also accessed the mesh triangle cache once per output footprint and repeatedly converted RGB through the same material factor. Hoist triangle lookup and convert the 256 byte values per channel once per material span. Two consecutive alternating pairs took 14.31/8.11 s and 14.14/9.85 s (base/candidate). Both emitted 115,300 identical footprints before texel_budget, with matching SHA-256 518613e90cf3d89ed47e825fcc5c3b07dcd7330bd3fcc46fd28af0ec407eba8b. This times the bounded audit, not a complete split. The exact-contact regressions still cover the fallback.

## Skip outside texel rows

Base 8c9bd5e (#59) clipped every row in the face's bounding rectangle for every column. On the synthetic 32-texel diagonal, that cost 2,116 clip calls. Derive an inclusive row range per clipped column and retain one neighboring row at each end. The same 32 texels remain covered with fewer than 512 calls. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k diagonal_uv_strip`.

Two alternating Microsoft Avocado nearest-repeat benchmark pairs took 8.72/6.68 and 8.17/6.17 seconds (base/candidate). Both produced 115,300 identical footprint records before texel_budget. SHA-256 of the ordered records was 518613e90cf3d89ed47e825fcc5c3b07dcd7330bd3fcc46fd28af0ec407eba8b. Reproduce with `python benchmarks/texel_audit.py /path/to/Avocado.glb`. The global rectangle-based work budget and exact contact check remain in use.

The paired profile count fell from 506,944 to 250,390 clipping calls.

## Bounded footprint reuse

Base d81277b (#60) scanned the same closed GLB twice for cut candidates and the final color audit. Share up to 4,096 completed records for one split. If the scan is bigger or incomplete, final verification streams as before. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k print_export_with_oblique` to verify one scan for the normal case and two for a forced two-record limit, for both tangent acceptance and third-color refusal.

An isolated synthetic 40 × 25 × 65 mm box with UVs covering 0.1–0.9 across Z and X and a 32 × 32 red/blue atlas produced 1,612 identical audit records and the same cut at Z=0. Two alternating groups of three measurements gave 0.238–0.258 s before and 0.129–0.155 s after for the two texture passes. Python allocation peak measured by tracemalloc rose from 67,325 to 724,221 bytes. These numbers exclude mesh fitting, export and process RSS.

## Stream the final audit without rebuilding the cache

Base fb880c2 (#61) allocated a second temporary footprint cache during final verification after an oversized fitting scan. The paired CLI test checks the first polygon is released while final verification advances, and preserves both the tangent export and positive-area third-color refusal. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k print_export_with_oblique`.

For a bounded full-CLI comparison, use a 40 × 25 × 65 mm box with UV 0.125–0.875 across Z and X and a 32² or 96² atlas whose columns are split into pure red and blue. The controls produce 1,388 and 11,082 audited footprints. The latter exceeds the 4,096-record cache. Use the SHA-pinned CesiumMan in benchmarks/inputs.csv with nearest/repeat set in a temporary copy as the licensed refusal control.

Single sequential full-CLI pairs (wall seconds and peak RSS in KiB, base/candidate) were CesiumMan 12.503/11.008 and 139,008/138,636, 32² box 1.583/1.703 and 109,192/109,912, 96² box 3.428/3.607 and 110,244/110,300. CesiumMan refused at color_threshold on both. Both boxes exported with matching cuts and audited record counts. The isolated final verification for the 96² box used 1,992,773/66,977 bytes of peak traced Python allocation. Full-CLI RSS includes earlier stages and these measurements do not establish a whole-process improvement. Local suite passed all 151 tests.

## Licensed single-texel filter control

On f7e9397 (#62), known linear filters blocked print export even when each base-color image had one decoded texel and thus no interpolation variation. Accept valid filter enums for verified single-texel, single-frame images. Keep refusals for unknown enums and varying images. The licensed derivative of Cesium BoxTextured (CC BY 4.0) now exports at -2.600 mm with 20 audited footprints, two reopened verified STLs, both 3MF colors and zero measured overlap. Base refused at texture_sampling_unavailable. The native logo asset still refuses on the linear filter. Reproduction and attribution are in benchmarks/README.md. Synthetic controls are in `python -m pytest -q tests/test_gltf_base_color_filter.py -k single_texel`.

## Single-texel wrap controls

Base 5bf5a16 (#63) refused clamp and mirrored repeat even for verified single-texel base-color images. Accept these known modes for that case. The licensed BoxTextured repaint variants at UV (-1.25, 2.25) now export at -2.600 mm and reopen with the expected red and blue and zero measured overlap. The base refused both as texture_sampling_unavailable. Keep refusals for unknown enum values and unsupported wrap on a varying texture. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k 'single_texel or wrap_sampler'` and the benchmark with `--wrap clamp` or `--wrap mirror`.

## Single-texel coverage on wide UVs

On base 442ef57 (#64), the wide-UV BoxTextured repaint with repeat or mirror refused at texel_budget after 8,192 footprints. A single-frame 1×1 image has constant texel coverage across the whole face. Count one record per face against the existing budget. Neither vertex color interpolation nor the budget for varying images is bypassed. Both repaint variants now export at -2.600 mm, audit 20 records and reopen with red and blue and zero measured overlap. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k single_texel` or the licensed benchmark generator with `--wide-uv`.

## Uniform multi-texel GLB swatches

Base 009de85 (#65) refused a BoxTextured repaint with 4×4 uniform images, linear filters, clamp and wide UVs. The decoder now verifies exact RGBA equality in single-frame images up to 4,096 pixels and reuses one footprint per face. A varying texel still blocks unsupported sampling. The licensed repaint exports at -2.600 mm, audits 20 records and reopens with red and blue and zero measured overlap. Reproduce with the BoxTextured generator flags `--uniform-atlas --wrap clamp --wide-uv` and `python -m pytest -q tests/test_gltf_base_color_filter.py -k constant_texture_sampling`.

## Mixed sampler data buffers

Base 1a1f73e (#66) refused a closed two-color shell with a uniform linear/clamp cap in a data URI buffer and nearest/repeat walls in the binary chunk. The texture verifier lacked the cap image's decoded buffer bytes. Validate the image view against the decoded and declared lengths, then classify the actual image. The fixture exports and reopens with red and blue and zero measured overlap. Changing the walls to linear still refuses. The CC BY BoxTextured swatch benchmark also reopens with the expected two regions. Reproduce with `python -m pytest -q tests/test_gltf_base_color_filter.py -k mixed_samplers`.

## glTF image view ranges and indices

Base 78cca67 (#67) accepted negative image view and buffer indices as Python reverse indexing and created print ZIPs. Range faults based on the declared or decoded length already refused. Explicitly validate nonnegative integer view and buffer indices and integer byte ranges before resolving image bytes. The paired closed GLB exports and reopens with red and blue and zero measured overlap. The licensed BoxTextured swatch control also passes. Run `python -m pytest -q tests/test_gltf_base_color_filter.py -k mixed_samplers`.
