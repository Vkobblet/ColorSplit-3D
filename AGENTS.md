# Working on ColorSplit 3D

- Protect the alpha’s conservative scope: a supported two-color axial split is not general geometric color segmentation. A clear refusal is better than unusable files.
- Keep imports, color inference, geometry, packaging and user-facing checks separable. Prefer deterministic local computation. Do not send customer models or textures to third-party services without explicit permission.
- Test through `python -m colorsplit split` with synthetic fixtures or assets that allow redistribution. Preserve attribution and keep private or proprietary models out of fixtures and releases.
- Run `python -m pip install -e ".[test]"` and `python -m pytest -q`. State the exact test environment. Keep boolean/watertightness, paired-volume intersections, assembly paths, slicer results and physical fit as distinct evidence.
- Add a negative control for unsupported colors, open or invalid geometry, narrow seams and paint islands whenever changing acceptance or repair thresholds. Treat untrusted model archives as data, and avoid extracting unchecked member paths.
- Do not claim a printer, OS, installer, hardware fit, or full color fidelity passed based on a computational simulation alone. In particular, a valid 3MF container is not proof of correct import into Bambu Studio.
- Update ROADMAP, CHANGELOG and relevant docs after changes. Keep generated binaries and downloaded source assets out of version control. Do not merge to main, tag, or publish a public release unless the maintainer explicitly authorizes it.

## Working in parallel with Codex

- Start from the current remote main, open PRs and [handoff queue](https://github.com/Vkobblet/ColorSplit-3D/issues/24). Claim a task with its branch and file scope before coding. Missing visibility into another session does not prove it is idle.
- Codex owns implementation within its claimed scope. Bro owns independent checks, fixed benchmark inputs and regression triage. If a fix touches an active scope, hand the finding back or transfer ownership explicitly.
- Use isolated branches, no force-pushes, no rewriting another author's changes. Review and test exact commit SHAs before integration. Keep [state](DEVELOPMENT_STATE.json), [next steps](NEXT_STEPS.md), [benchmark evidence](BENCHMARKS.md), ROADMAP, README and CHANGELOG synchronized.
- For AMS/CFS-free output, distinguish successful export, solid and insertion checks, slicer results and physical assembly. Record failures and denominators as well as successes.
