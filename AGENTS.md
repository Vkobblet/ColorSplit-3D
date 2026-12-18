# Working on ColorSplit 3D

## Resume work

- At the start of each session, inspect the working tree and read DEVELOPMENT_STATE.md, DEVELOPMENT_STATE.json and NEXT_STEPS.md. Check the latest PR and CI before picking a base. Preserve other people's changes.
- Execute the first applicable step in NEXT_STEPS.md. Record the base commit, reproduction, tests, PR and CI links, and the next executable step before handing off.
- Make routine engineering decisions independently. Ask before irreversible changes, significant spending, license changes, or operations that require additional authorization. Respect platform limits and continue improving the project after releases.

- Protect the alpha’s conservative scope: a supported two-color axial split is not general geometric color segmentation. A clear refusal is better than unusable files.
- Keep imports, color inference, geometry, packaging and user-facing checks separable. Prefer deterministic local computation. Do not send customer models or textures to third-party services without explicit permission.
- Test through `python -m colorsplit split` with synthetic fixtures or assets that allow redistribution. Preserve attribution and keep private or proprietary models out of fixtures and releases.
- Run `python -m pip install -e ".[test]"` and `python -m pytest -q`. State the exact test environment. Keep boolean/watertightness, paired-volume intersections, assembly paths, slicer results and physical fit as distinct evidence.
- Add a negative control for unsupported colors, open or invalid geometry, narrow seams and paint islands whenever changing acceptance or repair thresholds. Treat untrusted model archives as data, and avoid extracting unchecked member paths.
- Do not claim a printer, OS, installer, hardware fit, or full color fidelity passed based on a computational simulation alone. In particular, a valid 3MF container is not proof of correct import into Bambu Studio.
- Update ROADMAP, CHANGELOG and relevant docs after changes. Keep generated binaries and downloaded source assets out of version control. Do not merge to main, tag, or publish a public release unless the maintainer explicitly authorizes it.
