# Thin-feature holdout for subvoxel repair

This is a follow-up to [the isolevel comparison](VOXEL_ISOLEVEL.md), not a
change to the production repair or a recommendation to print unknown meshes.

## Isolating a thin feature

```sh
python benchmarks/measure_isolevel_rib.py --stl-dir /tmp/rib-stls
```

The synthetic fixture has a vertical rib connected to a broad body; the
mask is constructed directly, so this test isolates surface extraction
rather than testing voxelization or mesh repair. A section at X = 11.58 mm
measures the rib away from the connection. For a one-voxel rib at 0.60 mm
pitch, isolevel 0.50/0.80/0.90 yields 0.60/0.24/0.12 mm width. For a
two-voxel rib, it yields 1.20/0.84/0.72 mm. All combinations remain
positive single solids. Geometry checks alone do not catch this thinning.

## Digital slicing

OrcaSlicer 2.5.3, Bambu Lab A1 Generic PLA, Arachne, supports and arc
fitting off, 0.10 mm layers with 0.2 mm nozzle and 0.20 mm layers with
0.4 mm nozzle. The strict single-object CLI cases follow the settings
procedure in [INLAY_COMPARISON.md](INLAY_COMPARISON.md); use the synthetic
`r1-50.stl`, `r1-80.stl`, and `r1-90.stl` in place of the earlier tabs.
Audit the saved output and source STL with:

```sh
python benchmarks/audit_isolevel_rib_slice.py /path/to/slice /tmp/rib-stls/r1-90.stl --nozzle 0.4
```

All six slices completed without warnings and were single-filament. The
number of recognized wall or fill centerline moves touching the distal
0.8 mm-radius probe, between roughly 4 and 16 mm above the bed:

| Rib width in STL | 0.2 mm nozzle | 0.4 mm nozzle |
| --- | ---: | ---: |
| 0.60 mm | 360 | 60 |
| 0.24 mm | 120 | 60 |
| 0.12 mm | 120 | **0** |

The 0.4 mm body's control probe still sees 120 moves in each case.
Zero indicates no recognized model path in the sampled region, not global
absence at every height. Nonzero does not establish dimensional accuracy,
mechanical strength, or print success. Do not select the 0.90 repair level
on whole-model depth alone: it made this valid rib disappear from the
sampled 0.4 mm slice without a warning. No physical print was performed.
Hashes, version, settings, and counts: `voxel_rib_slicer_results.json`.

## Different real models, unchanged parameters

The three previously registered CC0 Kenney assets in the known-night trio
were not used to select the isolevels above. Run the same 65 mm models
through the benchmark with the unmodified parameters and 2,000 raw
nearest-surface probes per direction:

```sh
PYTHONPATH=/path/to/importer-checkout/src python benchmarks/audit_voxel_isolevel.py \
  --raw-probes 2000 /path/to/cube-pets__animal-cat.glb \
  /path/to/mini-dungeon__character-orc.glb /path/to/mini-characters__character-female-a.glb
```

All 12 candidates were single solid. At isolevel 0.90 the projected
within-0.5-mm fractions improved from 50.3/60.7/51.3% to
88.0/85.1/79.6% (cat/orc/female), but raw bidirectional P95 was still
3.46/3.90/3.15 mm. That diagnostic is not the solver's exact seeded
test; all three figures are well above the existing 1.5 mm limit by
this measurement. No real-model split or slice was run for this
experiment. The numeric results and input hashes are in
`kenney_voxel_isolevel_results.json`.

## Matched-width slicer follow-up

The same OrcaSlicer 2.5.3 binary and the six machine, filament, and
process JSON files were checked against the hashes above. All 12 width ×
occupancy STL combinations were sliced for both A1 nozzles: 18 new
slices and six earlier slices re-audited with matching G-code hashes.
Every plate passed strict single-filament verification, had no
warnings or support material, and retained model moves at the body
control point. Source STL and packed/loose G-code evidence were checked.
The [full matrix](voxel_rib_width_slicer_matrix.csv) records the inputs,
layer-probe counts and slicer estimates.

At .90 occupancy, the previous [0.10 mm raster comparison](REPAIR_PATCHES.md)
reported the *same* 14.87–19.07 mm² largest missing-silhouette range for
all three ribs. The actual generated distal paths differed:

| STL distal width | 0.2 mm nozzle | 0.4 mm nozzle |
| --- | ---: | ---: |
| 0.12 mm | 120 | **0** |
| 0.72 mm | 360 | 120 |
| 1.32 mm | 720 | 180 |

The 0.12 mm rib with the 0.4 mm nozzle was the only empty distal probe
among the 24 plates. The 0.24 mm rib, narrower than that nozzle, still
had recognized distal moves. Therefore neither the silhouette metric
nor a rule equating nominal nozzle diameter to minimum STL wall width
predicts these Arachne paths. Counts depend on profile, layer height
and segmentation: use them as presence evidence, not as measured
dimensions or strength. No physical printing was performed.

To reproduce, slice each STL from `measure_isolevel_rib.py` using the
same profiles and strict flags as above. Write the process status to
`exit.txt`; keep the G-code, statistics, result JSON, and
`a1.gcode.3mf` together in directories named `0.4-90` (original width-1
runs) or `n0.4-r2-90` (additional runs). Then use:

```sh
python benchmarks/audit_isolevel_rib_matrix.py /tmp/rib-stls /tmp/earlier-runs /tmp/new-runs
```
