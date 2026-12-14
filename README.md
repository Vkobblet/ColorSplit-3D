# ColorSplit 3D

**Local preflight for printing colored models without an AMS**

[По-русски](README.ru.md) · [Roadmap](ROADMAP.md) · [Algorithm](docs/ALGORITHM.md) · [Known issues](docs/KNOWN_ISSUES.md)

ColorSplit 3D makes separate printable solids **when a model’s color regions fit a conservative two-part planar cut**. It is not a slicer, an AI painter, or a general solver for decals, eyes and arbitrary islands of color. It does not send models to a server.

## Quick start

### Windows x64 portable beta

[Download v0.5.0-beta.1 ZIP](https://github.com/Vkobblet/ColorSplit-3D/releases/download/v0.5.0-beta.1/ColorSplit-3D-v0.5.0-beta.1-win-x64-portable.zip) · [Release notes and checksum](https://github.com/Vkobblet/ColorSplit-3D/releases/tag/v0.5.0-beta.1)

Extract the entire ZIP and run `ColorSplit-3D.exe` from the extracted folder. The beta is unsigned and has no installer. [Windows release CI](https://github.com/Vkobblet/ColorSplit-3D/actions/runs/48996674994) launched the packaged executable and verified export of a test model. Manual Windows 10/11 use, physical printing and fit are not yet verified.

### Run from source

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

### Input and output

- Import targets: GLB/glTF, OBJ with its MTL/textures, PLY, STL and basic 3MF. What can be preserved depends on the mesh and how the source stores colors. STL has no standard surface paint; do not assume that a normal STL can be split by color automatically. Vendor-specific painted projects and unusual material extensions are not guaranteed.
- The splitter searches for a straight, axis-aligned seam between two main color regions. It uses Manifold mesh booleans for both the solid cut and joining geometry. Cases that do not meet the supported topology or color conditions can be refused, which is an intended result.
- Successful bundles include separate print STLs, a standard assembled 3MF, a fit coupon, a JSON report, and SVG assembly instructions. STL files have no filament color metadata; use the assembly/report to map each part to its spool.

## Check the result before printing

1. Compare the assembled 3MF and SVG with the source. Identify the seam and any lost color regions in the JSON report.
2. In your slicer (for example, Bambu Studio with the A1 profile), open the print STLs and put one filament color on each plate. Check orientation, supports, small features and the sliced preview. The assembled 3MF is for inspection and material mapping, not a single-filament print job.
3. Print the supplied coupon in the actual material/profile and dry-fit before printing the model. A nominal clearance is not a guarantee of fit. Then print the parts and check the physical assembly before applying glue.

A passed geometry check does not verify physical printing, printer compatibility or fit. See [known issues](docs/KNOWN_ISSUES.md) for the current limits.

## Develop and package

```sh
python -m pip install -e ".[test]"
python -m pytest -q
```

The [CI workflow](.github/workflows/ci.yml) is configured to run tests on Linux and Windows. A manual run can optionally run the Qt test offscreen, build a portable Windows development artifact, and check that the packaged executable can export a synthetic control. A development artifact is separate from the published beta above.

Repository development notes: [AGENTS.md](AGENTS.md) · [Changelog](CHANGELOG.md).
