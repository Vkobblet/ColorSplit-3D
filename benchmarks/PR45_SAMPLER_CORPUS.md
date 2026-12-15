# PR #45: impact on public GLB assets and paired controls

Compared the exact parent of [PR #45](https://github.com/Vkobblet/ColorSplit-3D/pull/45),
`63455db`, against its proposed guard at `2cd0783`. Both ran the normal CLI
on the same input bytes, installation, and default 65 mm / 0.4 mm settings,
plus the two separate repair trials below. The [JSON data](pr45_sampler_corpus_results.json)
includes identities, warnings and first refusal reasons. No input models,
textures, or rendered assets are redistributed.

## Results

No public source created a ZIP in either revision: **0 of 9** on each. Five
first refusal reasons changed to unverified base-color filtering, not to
successful processing. Three got a nearest-assumption warning without a
change in outcome. RobotExpressive had no applicable base-color texture.
This corpus cannot establish that the guard never blocks an otherwise
printable real asset: all its real inputs were already refused.

| Public source | Before guard | After guard |
|---|---|---|
| Kenney Cube Pets Cat, Mini Dungeon Chest | Solid required | Explicit sampler unverified |
| RobotExpressive | Solid required | Same |
| Khronos BoxTextured | Below required color agreement | Explicit sampler unverified |
| Khronos AntiqueCamera and TextureCoordinateTest | Solid required | Same; nearest assumption disclosed |
| Khronos MultiUVTest | Below required color agreement | Same; nearest assumption disclosed |
| Khronos NormalTangentTest and MaterialsVariantsShoe | Solid required | Explicit sampler unverified |

With the stock `--repair` flag, the parent still refused the Cat at 3.9735 mm
shape P95 (above 1.5 mm), and BoxTextured still failed its color threshold.
The guard refused each for its explicit filter before repair/scoring. This
is an earlier cause, not a geometry fix or proof that printing is impossible.

Three generated controls (solid with no texture, explicit nearest GLB, and
missing-filter GLB) produced identical payloads in both revisions. Only the
two generated positive-export cases with explicit linear sampling were
blocked by the guard: binary GLB and a JSON glTF with the same embedded
buffer. Each had scored 1.0 at the parent; now it refuses without a score or
ZIP. The unknown-filter example still exports but carries the approximation
warning. See [the independent GLB color oracle](PR42_FILTER_SCOPE.md) for
why the linear case is a real mismatch, not just an arbitrary refusal.

[The PR matrix](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/49565111491)
passed on Windows and Ubuntu, with Python 3.11 and 3.12. The Windows 3.12
job reported 120 passed and one skipped optional Qt test; the package job
was skipped. This is not a Windows EXE launch or a physical test.

## Reproduction

The retained SHA-256 values identify the files exactly. Kenney and
RobotExpressive sources/credits are in [inputs.csv](inputs.csv). Structural
controls are from the [Khronos glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models):
Cesium (BoxTextured, CC BY 4.0, logo separate), UX3D/Maximillan Kamps
(AntiqueCamera, CC0), Hilo 3D (MultiUVTest, CC BY 4.0), Analytical Graphics/Ed
Mackey (TextureCoordinateTest and NormalTangentTest, CC0), and Shopify
(MaterialsVariantsShoe, CC BY 4.0).

```sh
python benchmarks/audit_pr45_sampler_corpus.py --base /path/to/63455db-tree \
  --guard /path/to/ec975d4-equivalent-source --work /tmp/pr45-corpus-NEW \
  --repair-asset /path/to/cube-pets__animal-cat.glb \
  --repair-asset /path/to/structure-holdout__BoxTextured.glb \
  /path/to/public-input-1.glb /path/to/public-input-2.glb
```

The work directory must not exist. See the JSON for the complete public
input list. The local guard commit and PR SHA have the same code tree.
No release or print-gate relaxation is part of this QA report.
