# PR #45 QA: adaptive bilinear bounds across a closed GLB test model

This extends the [cell experiment](PR45_ADAPTIVE_LINEAR.md) and
[issue #44 reproducer](https://github.com/Vkobblet/ColorSplit-3D/issues/44).
It runs entirely in benchmark code. PR #45 still conservatively refuses
explicit linear filtering; no release or application import policy changed.

For each of two generated textures on the same 20-face shape (one positive
closed volume after seam-vertex welding), export a NEAREST/NEAREST and a
LINEAR/LINEAR GLB with the same binary data. A blue-side UV line never
samples the neighboring marked column under nearest, but includes it at
37.5% weight under linear. The normalized model is 65 mm; the source
texture is 32×32. Run exact, clean PR #42 head and read the reported cut
and named assembly 3MF colors; compare ZIP payload hashes (excluding
report and container timestamps). Re-audit the source's patches against
those RGBs, including explicit aggregate arithmetic budget and an
independent 65,537-point linear-light V sweep for the clean texture.

All four PR #42 CLI attempts reported 1.0 and emitted the same nine
payloads, including the two print STLs and assembly 3MF XML. The current
prototype, unlike that CLI estimate, can tell the two textures apart:

| Whole-model control | Coarse audit | Adaptive audit |
|---|---|---|
| Clean correlated texture | Unverified: bound 30.41 across 340 patches | Bound 22.80 across 340 patches / 1,280 node visits, where tolerance is 24; independent sampled max 22.02 |
| Same model, one different texel in the adjacent column | Concrete mismatch | Same mismatch; output blue `62,102,220` vs source `133,96,202`; lower distance 73.49, witness 27.63 mm from the cut |
| Clean, node budget 0 / 1 / 1,279 / 1,280 | n/a | Unverified / unverified / unverified / bounded; at 1,279, 339 patches completed and one pending |
| Clean, outer cell limit of 1 | n/a | Unverified independently of the node limit |
| Clean, exact floating-point reported cut (no seam band) | n/a | Tiny wrong-side witness: one-ULP source seam discrepancy as in the previous audit |

The first two rows explicitly exclude ±1e-10 mm around the **reported**
planar cut, not any area around a measured 3MF surface. The robust
texel witness persists with or without the band. The tiny numerical
witness on the clean texture is not evidence of a visible printing
problem. This is not a guarantee about post-Boolean/export surfaces.
The global budget is a diagnostic resource ceiling, not a way to turn an
unverified result into a pass. Geometry, physical printing and slicer
appearance are separate. No source fixture, ZIP or private asset is
distributed.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python benchmarks/audit_whole_linear_glb.py \
  --source-tree /path/to/clean-pr42-head --work /new/output/directory
```

Next verify which output part actually covers the exterior near a
reported cut, using the exported 3MF geometry rather than plane coordinates
alone. Positive tests on richer source models are still needed before
enabling production support for this sampler mode.

Two clean runs produced the same JSON (SHA-256
`7f5b32b48b3c574d2ea22f335adf05e7bb502faf5198d1f84f884410387abf38`).
The previous non-adaptive benchmark JSON also reproduced byte-for-byte.
