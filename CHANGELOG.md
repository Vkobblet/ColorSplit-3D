# Changelog

## Unreleased experiment

- Add opt-in flat top inlays for simple polygons, with constrained triangulation, solid-wall/backing checks, and independent vertical assembly paths.
- Document synthetic L/triangle geometry and Bambu Studio CLI slicing; physical fit remains untested.

## 0.1.0-alpha

- Initial offline workflow: model input, limited two-color axial segmentation, solid booleans with Manifold, and separate print parts.
- Export of an assembled standard 3MF, individual STLs, fit coupon, JSON diagnostics and SVG assembly instructions in a ZIP bundle.
- Optional PySide6 interface alongside the CLI.
- GitHub Actions test matrix and an opt-in Windows portable executable build scaffold. A published binary, installer and physical validation are not included in this alpha milestone.
