# Development checkpoint — 12 December 2026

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
