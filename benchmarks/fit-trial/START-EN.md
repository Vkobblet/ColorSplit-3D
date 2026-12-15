# ColorSplit 3D: Bambu Lab A1 pin-fit trial

These are digitally sliced test models, **not a verified physical fit** and not a new ColorSplit release. This archive contains three millimeter-scale STLs, slicing records and a blank observation sheet. No machine G-code or printer presets are included.

- `pin.stl`: common 4.70 mm diameter pin.
- `socket-flat-0.25.stl`: blind socket with a flat roof.
- `socket-cone45-0.25.stl`: blind socket with a conical roof. The 0.25 mm value is clearance per side, not across the whole diameter.

**Run the comparison.** Extract the archive. Start with the A1's 0.4 mm nozzle, 0.20 mm layer setting and a PLA profile. Import one STL per plate. Keep scale at 100% and the supplied orientation: the sockets open toward the plate and the pin points upward. Select one spool, disable supports and slice again in Bambu Studio or OrcaSlicer. Check each preview before printing. A combined plate was not tested.

Once cool, try the pin in the cone socket first, then in the flat one. Push it straight by hand without force or tools. Stop if it does not enter. Compare full seating, play and visible roof sag. Record settings and observations in `observations.csv`. For repeats, change one setting at a time and do not rescale the models.

Under the tested settings, ordinary supports entered the flat socket but not the cone in either slicer. Both roofs still had bridge paths with supports off. No physical print or measurement has been made.
