# QA holdout: a socket-up orientation is not a universal fix

The previous [OrcaSlicer check](PR45_BEVELED_ORCA_CROSSCHECK.md) found
that opening sockets upward eliminated support centerlines in the mating
core on two nearly prismatic models. This holdout changes the shape
of the opposite end while keeping a shared, large socket-side face
and a 65 mm whole source. Three original closed two-color meshes
(broad cap, narrow offset cap, and pointed tip) use explicitly NEAREST
textures. Exact pinned PR #42 CLI exports two parts. Bed poses are
registered independently to the 3MF and the flip is checked by STL
round-trip for rigid identity before slicing.

| Upper part | Planar model footprint, original → socket-up | Uniform solid mass projection on the flipped footprint |
|---|---:|---|
| Broad cap | 1,351.73 → 1,101.40 mm² | Interior by 16.18 mm |
| Narrow offset cap | 1,351.73 → 13.60 mm² | Outside contact hull by 6.79 mm |
| Pointed tip | 1,351.73 → 0 mm² | No planar contact hull |

The planar contact test counts mesh triangles on the bed and looks at
the distance of the uniform solid's center-of-mass projection to their
convex hull. It is not a model of adhesion, infill, support, brim,
partially deposited material, or physical stability. A positive contact
heuristic yields only "candidate for slice review"; the 75% retained-area
threshold is an experimental warning, not a production safety guarantee.
None of these checks silently changes baseline STL files or the assembly.

Run locally, using original source and exact clean pinned branch:

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 PYTHONPATH=src \
  python benchmarks/audit_socket_up_contact.py \
    --bambu /path/to/BambuStudio/AppRun --presets /path/to/bambu/a1/presets \
    --orca /path/to/OrcaSlicer/AppRun --orca-presets /path/to/orca/a1/presets \
    --source-tree /path/to/clean-pr42-head --work /new/output/directory
```

All slices are local A1 0.4 mm one-color jobs with ordinary auto support
enabled. No printing or publishing generated toolpaths.

## Observed slicing

| Part flipped socket-up | Bambu Studio 02.09.02.65 | OrcaSlicer 2.5.3 |
|---|---|---|
| Broad cap | Clean, 0 supports in core | Clean, 0 supports in core |
| Narrow offset cap | Clean, 0 supports in core | Clean, 0 supports in core |
| Pointed tip | Refused; no sliced plate, CLI code 156 | Clean, 0 supports in core, **0.1696 g of supports elsewhere** |

In all three original poses both slicers reported clean jobs but placed
supports in the peg core (534 Bambu path segments/chords and 326 Orca
linear segments per job). The broad and narrow cap flips both eliminated
core support in both slicers. The narrow cap is the more important
negative control: neither slicer warns or generates support, and yet the
solid projection falls outside the tiny planar contact hull. The pointed
flip receives only a generic failure message from Bambu Studio; the
exact reason is not established by its output. OrcaSlicer generating
a plate or adding support does not establish a successful print.

Two Bambu executions agreed on all six classifications, input hashes,
geometry metrics, and support core path counts. The combined run's
per-job evidence is saved in JSON. This argues against an unconditional
flip, and for checking bed contact and preserving the baseline if a
user explicitly opts to inspect an alternative.
