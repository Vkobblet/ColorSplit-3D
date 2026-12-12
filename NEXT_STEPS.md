# Next steps

1. [Issue #24](https://github.com/Vkobblet/ColorSplit-3D/issues/24): Codex claims a separate branch and works on increasing visible color coverage of bounded inlay combinations. It must preserve solid integrity, stock, clearance and the full checked insertion path. Capture improvements and refusal cases in unit tests.
2. Bro independently pins the before/after revisions, holds out non-tuning models, compares visible color and geometry, and checks runtime/RAM. Record refusals rather than dropping them. Review with [BENCHMARKS.md](BENCHMARKS.md).
3. Review the existing experimental PR dependency chain before integration. Do not equate its test counts with main or rewrite any branch. Keep artifacts and benchmark settings reproducible.
4. Run Bambu Studio, OrcaSlicer and Creality Print where available. Treat their output as slicing evidence only. Keep Windows 10, Windows 11 and physical printing separately unverified until documented.
