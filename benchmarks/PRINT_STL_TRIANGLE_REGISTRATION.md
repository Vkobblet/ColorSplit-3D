# QA: verify a print STL's triangles before comparing orientations

Nearest-vertex agreement and an equal triangle count do not prove that the
STL is the same solid surface. For example, changing a quad's triangulation
preserves the vertex set and can change connectivity without changing volume.
Before experimenting with print orientation, the stricter checker registers a
known proper rotation and bed-normalized translation, requires a one-to-one
vertex mapping within 0.00001 mm, and then compares every oriented triangle.
Cyclic triangle order and facet ordering do not matter; mixed winding,
changed connectivity, duplicate faces and ambiguous matches are refused.
Only binary STL is accepted, with exact-position welding of encoded float32
vertices and a 250,000-facet size bound.

Run the regressions with:

```sh
python -m pytest -q tests/test_print_stl_pose.py
```

The previous [socket-up holdout](PR45_SOCKET_UP_CONTACT_HOLDOUT.md) now uses
this stricter check for its upper part and for the rotation of the alternative.
On the three existing original fixture bundles, both original print STLs per
bundle registered against their respective assembly meshes (6/6). All three
already-produced experimental rotations matched every oriented triangle
(3/3), and substituting the lower STL for the upper was rejected (3/3).
Worst vertex residual in the nine accepted registrations: 0.000001431 mm.

Registration verifies identity, not bed adhesion, cavity fit, printability,
continuous assembly, or robustness of the original mesh. The registration
module accepts a reference mesh and STL bytes; it does not accept an unchecked
ZIP, infer the type of connection, or write new print assets. In particular,
triangle identity does not override the narrow/pointed-contact findings.
No default print orientation or production export was changed.
