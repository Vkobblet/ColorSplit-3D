# PR #45 QA: exterior seam as stored in the assembly 3MF

The previous [GLB experiment](PR45_WHOLE_LINEAR_GLB.md) used the
reported split plane. This follow-up compares the source label boundary
with the actual assembly geometry, not with STL print positions. It checks
one generated 65 mm control in both clean and changed-texel versions. It
does not modify the beta or PR #45, or certify curved models or printing.

The audit reads the exact assembly 3MF out of the verified CLI ZIP, checks
the two named materials and uniform triangle assignments, and accepts only
the fixture's identity build items and millimeter coordinates. It projects
coplanar original and exported triangles on the four planes running along
the seam (two X walls and two Z walls). Triangle planes must be within
1e-5 mm of the original wall; strip half-widths are 1e-6, 0.001, 0.01 and
0.5 mm. Projected clipping, area, and intersections use rational arithmetic
over the observed coordinates. It verifies non-overlapping triangulation
within each projected part. This does not inspect hidden mating surfaces or
areas away from the selected wall planes.

- Original source UV-region seam: **Y = 4.874997881241096 mm**.
- Split report: **Y = 4.874997881241097 mm**, about one ULP away.
- Both exported edges on each of four walls: **Y = 4.874998092651367 mm**,
  roughly **2.114e-7 mm** away from the source seam. In particular, the
  previous ±1e-10 mm *reported-plane* band does not cover this export shift.
  The shift is much smaller than the deliberate 0.2 mm QA control and
  should not be presented as a visible printing defect.

In the 0.5 mm half-width strip, the exported assembly has 1.03e-5 to
1.20e-5 mm² of wrong-region material label per plane, 0 to 1.52e-6 mm²
uncovered, and zero coplanar overlap. The clean and marked source have the
same geometry and assembly materials and give identical numbers here.
This audit therefore **cannot** replace the prior texture-color test,
which independently detected the marked source's missing shade.

| Diagnostic control (in memory only) | Detection in each 0.5 mm half-width strip |
|---|---|
| Move both exported seam edges by +0.2 mm | 9.75–11.38 mm² wrong label; no overlap |
| Move the edges apart by 0.2 mm each | 19.50–22.75 mm² uncovered |
| Move the edges over each other by 0.2 mm each | 19.50–22.75 mm² ambiguous overlap |

No arbitrary mesh or slicer compatibility is implied. The next step is
to compare a fixed output-space uncertainty band against stepped and
oblique control seams, rather than raising the existing global color
tolerance or promoting the reported-plane band to production policy.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python benchmarks/audit_exported_linear_seam.py \
  --source-tree /path/to/clean-pr42-head --work /new/output/directory
```

Optionally add `--from-fixtures /path/to/previous/whole-glb/run` to reuse
existing original QA inputs and intermediate output bundles locally.

A fresh regeneration and a run on earlier exact fixture bundles gave
byte-identical JSON (SHA-256
`d36b5d94dae4e87014252330eb12f79acd36246b1dedd43b557688e71e7857b0`).
