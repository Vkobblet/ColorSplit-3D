# Explicit GLB filtering is not covered by the nearest-only audit

## Reproduction

Two generated, closed 20-triangle solids have the same geometry, UV bytes,
32 × 32 embedded texture and material factor. The sole difference between
the primary pair is the base-color sampler: **NEAREST** (9728/9728) versus
**LINEAR** (9729/9729). Repeat wrapping is explicit in both. The texture's
color changes between its two middle columns. Each face has constant U,
0.125 texel from that edge. The rows are identical, so V does not change
this result. A third, linear control locates the UVs 0.75 texel inside each
color, where there is nothing for linear filtering to blend across the seam.

The independent checker reads actual accessors and PNG bytes from the GLB.
It uses the usual texel-center bilinear footprint and the
[glTF base-color transfer-function guidance](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials).
Conceptually, correct linear filtering contributes 37.5% of the opposing
color before converting back to sRGB. This checks base color, not lighting,
mip-level selection, or the real-time output of every glTF viewer.

| U | Nearest RGB, also emitted in 3MF | Linear-light-filtered RGB | RGB distance to closest emitted color |
|---|---|---|---:|
| 0.49609375 | (62, 102, 220) | (166, 89, 183) | 111.15 |
| 0.50390625 | (248, 61, 72) | (204, 79, 151) | 92.20 |

Both errors are well beyond the audit's distance-24 comparison. A byte-space
interpolation sensitivity check still differs from the nearest colors by
90.89, so the gap does not depend on the transfer-function detail. The
interior control has zero RGB difference under both interpretations.

The released beta's pinned **source tree**, earlier PR #42 seven-sample
candidate, and current PR #42 footprint candidate each accepted the explicit
linear and nearest edge fixtures with score 1.0, the same printable geometry
and material payloads per revision, and no sampler-specific CLI or bundle
warning. They did retain a general UV-centroid warning. The current PR also
accepted the mipmapped and omitted-metadata variants; these establish the
scope of the current guard, not a particular mip-level or default-renderer
color. No Windows binary was executed here.

## Candidate policy, tested without changing production

A QA-only import hook sets the existing unchecked-texture flag for explicitly
non-nearest **base-color** filters, resulting in a conspicuous refusal and no
ZIP. The nearest control still exports matching files. The extra linear
metallic/roughness sampler does not block the base-color-nearest asset.
For missing filter metadata, the hook emits a clear nearest-assumption warning
rather than inventing a renderer default. This is a conservative prototype:
it refuses the valid linear interior too. Supporting general linear or
mipmapped textures would need modeling, not merely a different warning. A
maintainer should decide whether the normal path should refuse or clearly
offer an opt-in nearest approximation; do not silently claim exact fidelity.

## Run

Use clean worktrees matching the exact commits/trees in JSON:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python benchmarks/audit_pr42_filter_scope.py \
  --new /path/to/2fa71f4-worktree --old /path/to/be3a8d3-worktree \
  --beta-tree /path/to/1761176-pinned-beta-tree --work /tmp/pr42-filter-NEW
```

The beta tree must equal the released source tree (see JSON; no claim about
a separately executed Windows binary). The work directory must not exist.
[Results and exact hashes](pr42_filter_scope_results.json).
No proprietary assets, new release, or physical print.
