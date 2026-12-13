# glTF alpha coverage is not measured by the opaque split score

The [glTF material specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#alpha-coverage)
uses three behaviors: OPAQUE ignores alpha; MASK shows a fragment only
at or above the cutoff (default 0.5); BLEND composites its contribution
with the background. A base RGB color does not express these behaviors.

The original synthetic fixture is the format-parity tapered solid.
Its blue upper half never changes. The eight GLBs have bit-identical
geometry chunks and base RGB, varying only the red lower material's
alpha factor, mode, and cutoff. They contain no textures, vertex color,
transmission materials or extensions. The independent expectation in
the results applies to the red material's rendered contribution, not
physical mesh removal or a proposal to print a hollow shape.

```sh
python benchmarks/gltf_alpha_control.py /tmp/glb-alpha
python -m colorsplit split /tmp/glb-alpha/mask_below.glb \
  --size 48 --colors 2 --nozzle 0.4 -o /tmp/mask-below.zip
```

[Sixteen actual split attempts](gltf_alpha_results.csv) compared the
released beta tree and the draft UV-transform tree at a 48 mm target
with a 0.4 mm nozzle setting. Both accepted all eight cases with
48 input faces, 100% RGB agreement according to the program, and no
alpha-specific warning. Reopened ZIPs contained two single-material
STLs whose payload hashes were identical for all variants in both
trees. This result is appropriate for the five opaque controls but
misses coverage in three cases: discarded MASK (.25 with default
cutoff), discarded BLEND (zero), and background-dependent BLEND (.5).
Neither the zero shape distance nor 100% reported color is proof that
the visible contribution was matched.

A conservative follow-up should explicitly qualify or refuse cases
where the importer cannot verify opaque coverage. Keep the opaque
default, explicit opaque with zero alpha, MASK at the cutoff, and
MASK cutoff zero distinct; do not strip mesh faces or invent fill
geometry silently. Alpha texture samples, per-vertex alpha, and
transmissive PBR effects need their own controls. This change only
records QA evidence; it does not change the importer, export policy,
or slicer, and the fixtures were not physically printed.
