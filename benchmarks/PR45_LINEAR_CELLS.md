# PR #45 QA: bounded base-color checks for explicit bilinear sampling

This prototype targets [issue #44](https://github.com/Vkobblet/ColorSplit-3D/issues/44).
It does not change the renderer, splitter, exporter, PR #45, or beta. Tests
are original generated fixtures, not a population-wide test or a slicing/print test.

## Method

The GLB harness accepts its single untransformed opaque mesh with explicit
LINEAR min/mag and REPEAT, a single 8-bit RGB base texture, no vertex tint,
no mipmaps, no texture transform or optional extensions. It reads embedded
UV, position, PNG and sampler bytes directly. It runs exact clean PR #42
head `2fa71f405bcfc213de0d4e01d859d5eb378e8852` and reads the plane from
its report and the named side RGBs from its 3MF.

The [glTF material specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials)
calls for base-color linearization before filtering for correct interpolation.
The prototype clips by the proposed print half-space and every intersected
bilinear cell (texel-center coordinates), in rational barycentric coordinates.
UV-rank-0/1 patches still have physical area. Per-channel linear bilinear
extrema over a rectangle occur at its corners. Rescaling by a fixed material
factor and sRGB encoding are monotone. The axis-aligned UV rectangle enclosing
a clipped patch therefore supplies an upper bound on the byte RGB distance
to that side's output (same distance threshold 24 as the current audit).
The transfer-function arithmetic uses floating point with a small rounding
margin; this is not a GPU oracle or a formal floating-point proof. A failed
upper bound is not a visible-loss diagnosis: either an interior sample
proves an over-threshold discrepancy, or the result stays unverified.

## Reproduced results

| Fixture | Independent result |
|---|---|
| GLB stripe near texture boundary | Concrete witness at U 0.50390625: RGB `204,79,151` instead of `248,61,72`, lower-bound distance 92.20; patch area 85.29 mm² |
| GLB stripe in flat texture interior, reported cut treated as exact | Tiny wrong-side patch due to a one-ULP difference between reported cut and source seam: 8.12e-31 mm² in the first witness. Not a visible defect finding |
| Same interior control, exact source seam | 340 patches bounded at RGB distance 0 |
| Same interior control, reported cut outside ±1e-10 mm seam band | 340 patches bounded at RGB distance 0, with the seam band explicitly not checked |
| Same exact-seam control, budget 1 | Unverified, no successful verdict |
| Rank-one UV with an interior blend; all vertices black | Interior RGB `178,178,178` proves discrepancy |
| Rank-one red/green anticorrelation | Upper bound 31.11; 10,001 dense comparisons reached only 22.02; correctly stays unverified |
| Repeat boundary plus physical cut through triangle | Concrete witness RGB `186,85,168`, lower-bound distance 135.53 |

PR #42 CLI accepted both stripe GLBs and reported score 1.0; a score does not
mean bilinear correctness. The positive result is for the assigned source
half-spaces only, not a fresh end-to-end equivalence check against 3MF geometry.
Unexpected coplanar faces are outside this harness. The sub-ULP seam example
shows why a proposed product policy must distinguish exact-patch proofs,
resolution tolerances and reported seam uncertainty. The PR #45 conservative
guard should remain unchanged until the audit can be bounded on real assets,
including output-mesh seam placement and positive controls on supported files.

Run with the repo's benchmark deps from its checkout:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python benchmarks/audit_linear_cells.py \
  --source-tree /path/to/clean-pr42-head --work /new/output/directory
```

Two separately generated runs produced byte-identical JSON
(SHA-256 `d0f9215f3e5a0e1a361458ef82af6bfad5582d9f5d51a02088f8245316935ce4`).
Next: subdivide only over-bound patches with strict caps; retain explicit
unverified verdict for unsupported inputs and unresolved patches.
