"""Audit nearest texels for the pinned Khronos TextureSettingsTest fixture."""
import argparse
import json

import numpy as np

from check_uv_transform_reference import accessor, glb, triangles_world, view_image
from colorsplit.io import load_model
from colorsplit.texture_samples import gather

SOURCE_SHA = "44013a0602cbbdcaf703905ed47cc6b6fb49f067d7de0e1a0a568a5bbfa9d769"


def pixel_indices(q, size, mode):
    """Fold discrete texel indices, independently of the importer UV math."""
    z = q * size
    i = np.floor(z).astype(np.int64)
    near = np.abs(z - np.rint(z)) < .001
    if mode == 10497:
        return i % size, near
    if mode == 33071:
        return np.clip(i, 0, size - 1), near & (z > 0) & (z < size)
    if mode != 33648:
        raise ValueError("unrecognized sampler mode")
    a = i % (2 * size)
    return np.minimum(a, 2 * size - a - 1), near


def check(path):
    doc, binary, digest = glb(path)
    if digest != SOURCE_SHA:
        raise ValueError("expected SHA-pinned TextureSettingsTest fixture")
    model = load_model(path, capture_uv=True)
    triangles = model.mesh.triangles
    [root_idx] = doc["scenes"][doc.get("scene", 0)]["nodes"]
    root = doc["nodes"][root_idx]
    rows = []
    for child in root["children"]:
        node = doc["nodes"][child]
        if set(node) != {"mesh"}:
            raise ValueError("expected flat submeshes in test fixture")
        mesh = doc["meshes"][node["mesh"]]
        for prim in mesh["primitives"]:
            pbr = doc["materials"][prim["material"]]["pbrMetallicRoughness"]
            if not (ref := pbr.get("baseColorTexture")):
                continue
            tex = doc["textures"][ref["index"]]
            s = doc["samplers"][tex["sampler"]]
            wrap = s["wrapS"], s["wrapT"]
            if wrap == (10497, 10497):
                continue
            if (ref.get("extensions") or ref.get("texCoord", 0) != 0
                    or pbr.get("baseColorFactor", [1, 1, 1, 1]) != [1, 1, 1, 1]):
                raise ValueError("reference expects unit factor and plain UV0")
            image = view_image(doc, binary, tex["source"])
            faces = accessor(doc, binary, prim["indices"], "SCALAR").reshape(-1, 3)
            uv = accessor(doc, binary, prim["attributes"]["TEXCOORD_0"], "VEC2")[faces]
            expected_world = triangles_world(doc, binary, root, prim, faces)
            matches = [i for i in range(len(triangles) - len(faces) + 1)
                       if np.allclose(triangles[i:i+len(faces)], expected_world, atol=2e-6, rtol=0)]
            if len(matches) != 1:
                raise ValueError(f"{mesh['name']}: no unique triangle range")
            start = matches[0]
            ids = np.arange(start, start + len(faces))
            can_project = any(span.start == start and span.end == start+len(faces)
                              for span in model.texture_spans)
            for name, weights in (("centroid", (1/3, 1/3, 1/3)),
                                  ("off-center-1", (.17, .29, .54)),
                                  ("off-center-2", (.29, .54, .17))):
                q = np.einsum("j,njk->nk", np.asarray(weights), uv)
                x, ex = pixel_indices(q[:, 0], image.shape[1], wrap[0])
                y, ey = pixel_indices(q[:, 1], image.shape[0], wrap[1])
                expected = image[y, x]
                if name == "centroid":
                    actual = model.face_rgb[ids]
                elif can_project:
                    actual = gather(model, ids, np.tile(weights, (len(ids), 1)), {})
                else:
                    actual = None
                ok = ~ (ex | ey)
                rows.append(dict(mesh=mesh["name"],wrap=wrap,probe=name, samples=len(ids),
                                 near_grid=int((~ok).sum()),
                                 exact_away_from_grid=None if actual is None else
                                 int(np.all(expected[ok] == actual[ok], axis=1).sum())))
    return {"source_sha256":digest,"rows":rows,
            "scope":"Nearest base-color samples, excluding texel grid ties; not GPU rendering."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    from pathlib import Path
    parser.add_argument("fixture", type=Path)
    print(json.dumps(check(parser.parse_args().fixture),indent=2))
