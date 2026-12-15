# Can existing closed shells avoid full-model repair?

This is a geometry triage test, not a reconstruction or a printability check.
It compares 20 SHA-pinned glTF samples from the materials, objects and
structure partitions of `inputs.csv`. The loader is draft importer commit
`6a28e83ec89e6ca75f8acf18ddcd440736495757` (tree
`aeaa68abac021e0ffba95cae1a132fc0fb8e03d1`); raw source assets are not
included. No app behavior changed.

Normalize to a longest dimension of 65 mm. Quantize positions to a
0.00001 mm grid to identify shared triangle edges, without changing face
indices or the raw vertices used for visibility. For each edge-connected
shell, check nondegenerate faces, watertightness, consistent winding and
positive volume. Bin first-hit raw triangle IDs from six orthographic
directions at 0.8 mm pitch with two sampling phases. This counts opaque
geometric hits, not a percentage of true surface area or retained colors.
In particular it deliberately ignores transparency, refracted views,
silhouette detail below sampling resolution and internal cavities.

[Results](visible_shells_results.csv):

* 8/20 sources had at least 95% of sampled hits on positive closed
  shells in both phases. Five reached 100% in both. Six had zero.
* A global score can hide a missing side. GlamVelvetSofa had 97.34–97.41%
  overall on its existing closed shell, but only 92.61–93.49% on the
  worst view. For Avocado the corresponding ranges were 89.16–89.43%
  and 79.15–79.20%. Keeping those closed shells alone would omit geometry.
* All sampled BarramundiFish hits were on positive closed shells. Two
  pairs overlap, up to 1.102 mm³, so keeping them as separate original
  print parts is not a valid conclusion. Across the 20 sources, 34
  AABB-overlapping visible positive pairs were sent to the Boolean
  check; five sources had at least one pair with positive intersection
  above 0.00001 mm³.
* MosquitoInAmber had 1,235 edge-connected shells, but only the exterior
  registered opaque first hits. Their 100% positive result is not
  permission to discard the visible-through-amber interior. MorphStressTest
  presented nine disjoint positive shells in the imported pose; that
  does not establish a meaningful physical assembly.

Use the output to choose a targeted repair experiment, not to drop
unseen or open geometry automatically. The audit never checks palette
agreement, self-intersections within every shell, assembly or slicing,
and it emits no printable files.

Reproduce with `PYTHONPATH=DRAFT/src python benchmarks/audit_visible_shells.py
--source-tree DRAFT --manifest benchmarks/inputs.csv --root STAGED_INPUT_DIRS
--partition materials-holdout objects-holdout structure-holdout --output
details.json --csv visible_shells_results.csv`.

### RobotExpressive: two cuts in the same host

[Numeric report](robot_shared_host_results.json), exact public beta source
tree, 65 mm normalization, CC0 asset pinned in `inputs.csv`. After the
earlier same-color fusion, the two largest positive intersections
(98.21933 and 98.21932 mm³) share one host. Subtracting both installed
inserts together removes 3.45024% of host volume and leaves one
connected host, reducing the overlap graph from eight edges to six.
Both previous foot trajectories still pass at both tested gaps. Across
four phases/configurations with 25,281–25,380 first hits each, the
six-view check at 0.4 mm pitch found no silhouette, depth (>0.00001 mm)
or same-depth part-ownership changes. It does not transfer RGB or UVs to
Boolean-created faces.

This is static mesh correction, not proof of assembly. For each insert
and gap (0.10 and 0.25 mm), six continuous axis-aligned withdrawal
envelopes were screened against all neighbors except the host. With the
other insert kept in its installed position, three directions per run
meet a known positive-volume blocker in the conservative cube envelope.
The other three encounter bounding boxes of unresolved shells.
No directions were certified, so no additional trajectory-dependent
host cuts were attempted. A box hit is inconclusive; next compare
unresolved triangles with the swept volume before considering new cuts.

From the benchmark checkout, run with `PYTHONPATH=BETA/src`:
```sh
python benchmarks/audit_robot_clearance.py --secondary-cut --overlap-graph \
  --fuse-uniform --shared-host --source-tree BETA --output robot-host.json \
  PATH_TO_PINNED_ROBOT_GLB
```
Only numeric evidence is committed. No exported parts, slicer results,
physical fit, or changes to the released app.

### RobotExpressive: refining unresolved shell bounds

Run the previous command with the optional `--open-shell-screen` flag and
a fresh output path; the [numeric subset](robot_open_shell_results.json)
is recorded separately. For the 12 insert/direction/gap combinations
where only unresolved bounds blocked certification, compare the cage
with each unresolved shell's convex hull padded by 0.01 mm, then sample
a triangular barycentric grid against the cage. A positive signed
distance above 0.00001 mm is a sample from the source surface inside the
conservative cage. It is not necessarily in the actual swept part:
the cage includes a cube gap and extends to a withdrawal plane.

Four of 32 shell/path comparisons were separate even from the padded
hull, two at each gap. All 28 others had source-triangle point evidence.
The strongest two shared unresolved shells, `2b6130dfcc86…` and
`a2f5dcecb5ad…`, appeared in all three uncertain directions at both
gaps for their respective inserts. Each companion shell on −Y was a
bounds-only alarm, leaving one sampled surface obstacle per insert for
that direction. No direction is cleared by this result. Next isolate
the installed pose with no inflation and with 0.10 mm clearance, to
distinguish a buried overlap from withdrawal-only proximity. No source
shell was removed, no repair was assumed, and no app behavior changed.

### RobotExpressive: the two unresolved surfaces already overlap at rest

The same `--open-shell-screen` run now records a separate
[installed-pose audit](robot_installed_pose_results.json). It samples each
of the two −Y surface witnesses and measures signed Euclidean distance
against the **unexpanded** closed insert. At zero displacement all
307/307 samples per shell are inside their respective insert, reaching
1.845 and 1.850 mm inward. At +4 mm travel along −Y there are still 205
and 84 penetrating samples. The 0.10 and 0.25 mm rows use the same
geometry and differ only in which outside points violate the gap.

Changing the withdrawal direction alone cannot eliminate the overlap
at the same installed pose. This is evidence about sampled source
surfaces, not the volume of those unresolved shells or permission to
delete them. Next test whether their full triangle surfaces are buried
and whether a constrained local repair can reassign material without
changing exterior appearance. No printable geometry was exported.

### RobotExpressive: whole open-surface containment

The existing `--open-shell-screen` run additionally checks each source
triangle with a subdivision lattice. Segmenting each edge into N equal
pieces makes each subtriangle's diameter at most longest edge divided by
N. Signed distance is 1-Lipschitz, so subtracting that diameter from the
smallest sample distance gives a conservative lower bound over the
complete triangle. Distances are numerical; certification requires a
positive margin above 0.00001 mm. The three bounded refinements are
N = 6, 12 and 24, only for uncertified faces. This checks open surfaces,
not any inferred solid or a closed repair hull.

To independently check appearance, omit each source shell, then both,
in a temporary copy of the original raw rendering scene. Use six
orthographic directions at 0.2 mm, two phases, and sample original
face colors/UVs rather than assigning new colors. The result cannot
establish appearance for every angle or under transparent materials.

[Results](robot_buried_source_results.json): all 32 faces (16 per shell)
met the inside bound at N = 6. The margins were at least 0.91849 mm
and 0.88920 mm, unchanged across the two previous foot-relief gaps.
Each independent omission and the combined omission changed zero
silhouette, depth (>0.00001 mm), or RGB hits across 101,317 and 101,377
hits per phase. This supports investigating ownership by the surrounding
insert instead of rebuilding these particular shells as separate parts.
No source was altered and no motion was re-certified.

### RobotExpressive: conditional shared-host withdrawal

The `--open-shell-screen` audit can now screen both −Y paths after
assigning each fully contained source surface to the corresponding closed
insert. The original source is preserved. An unresolved obstacle not
covered by an owned insert remains unknown unless the swept cage is
disjoint from its padded hull, which only addresses geometry constrained
to that hull. All closed neighbors other than the shared host are
checked with both inserts installed. Only then is a union of the two
continuous cutter envelopes subtracted from the host, with a 10% volume
budget and a connected-solid requirement. The cutters have an extra
0.015 mm numerical margin. The final host paths, feet, overlap graph
and first-hit geometry are kept separate from print readiness.

[Results](robot_owned_motion_results.json): both paths pass the
conditional neighbor screens and the modified host check at 0.10 and
0.25 mm. Host volume loss is 3.99432% and 4.66999%; both foot paths
remain clear, and six unrelated overlap edges remain. Both cuts fail
appearance: at 0.2 mm pitch and two phases, the first-hit depth
changes at 329/330 samples for 0.10 mm and 643/644 for 0.25 mm. No
silhouette cell was lost, which shows why silhouette alone is
insufficient. RGB/UVs were not reassigned to Boolean-created faces.
Neither case is accepted as printable and no export was produced.

### RobotExpressive: cube vs round withdrawal clearance

Run the same pinned `--open-shell-screen` report. The alternative uses
the circumscribed icosphere polytope to enclose the requested Euclidean
clearance ball; it is not an inscribed approximation or smaller tolerance.
The cutter encloses the same radius plus 0.015 mm. Closed-body, owner,
unresolved-shell, host budget and foot checks are unchanged. Compare the
absolute depth displacement at common first-hit pixels, with counts above
0.10 and 0.25 mm, worst displacement and P95 among changed pixels only.

[Results](robot_round_motion_results.json): at 0.10 mm, the round
cutter reduces host loss from 3.99432% to 3.84973%; changed depth
samples at 0.2 mm pitch fall from 329/330 to 268/272 of about 101,300
hits per phase. It still displaces some first hits up to 3.414 mm,
with a P95 near 2.5 mm among changed hits. At 0.25 mm, changed counts
fall from 643/644 to 490/489, but worst displacement is still about
4.149 mm. Known path checks and both feet remain clear conditional on
the same shell assumptions; six unrelated overlaps remain.
Both round cuts fail the external shape check. A cube-only corner can
matter, as demonstrated by the box obstacle regression, but the
problem here is not solved by rounding the clearance envelope.

### RobotExpressive: oblique withdrawal screen

At the 0.10 mm round clearance only, the same pinned report screens
eight fixed alternatives: opposite ±10°/±20° lateral tilts, and paired
same-sign ±10°/±20° vertical tilts from −Y. Every frame is orthonormal
and right-handed. A direction must pass the same conditional neighbor
screen and full continuous host check, with both inserts installed.
No clearance, volume, connectivity, or foot constraints are relaxed.
Valid geometry is ranked by silhouette changes, number of first-hit
displacements greater than 0.25 mm, worst first-hit displacement and
host loss at 0.4 mm pitch. Only the best oblique candidate is measured
again at 0.2 mm. This is a fixed finite search, not proof about arbitrary
paths or rotations.

[Results](robot_oblique_motion_results.json): five tilt pairs passed
the conditional path checks but failed external shape, two failed
before the host cut, and one failed the final host clearance check.
Opposite outward lateral 20° tilts performed best. Compared to the
axial round cut, the host loss falls from 3.84973% to 3.79461% and
changed 0.2 mm first-hit counts fall from 268/272 to 170/174.
Worst displacement drops from 3.414 to 2.248 mm, still well beyond
the clearance gap. There is no accepted geometry or export. Candidate
angles were selected by geometric audit, not by inspecting printed parts.

The follow-up extends only the better outward lateral branch to
25°, 30°, 35° and 40° from −Y. It reuses the same round gap, early
neighbor checks, host budget and appearance ranking. Original eight
cases remain in the scan for a matched baseline. No greater angles
or rotations are inferred from this fixed budget.

[Follow-up results](robot_outward_limit_results.json): all four new
pairs still fail appearance. The best 40° pair reduces changed hits at
0.2 mm from 170/174 to 145/153 versus 20°, and hits displaced over
0.25 mm from 79/73 to 51/48. But the maximum error only falls from
2.2475 to 2.2426 mm. Six unrelated overlaps remain and both foot
paths retain their previous digital checks. A wider angle scan is
not the next priority: the worst visible defect persists. No geometry
exported, and no printed fit was tested.
