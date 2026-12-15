"""Generate a closed two-color fixture with a thin vertical side tab."""
import argparse
from pathlib import Path

import numpy as np
import trimesh

from rigid_orientation import write_glb

# Outward-facing corner cycles for each side of an occupied cell.
SIDES = {
    (-1, 0, 0): ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
    (1, 0, 0): ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
    (0, -1, 0): ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
    (0, 1, 0): ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
    (0, 0, -1): ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)),
    (0, 0, 1): ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
}


def fixture(width):
    if not 0 < width < 16:
        raise ValueError("tab must be narrower than the 16 mm body")
    coords = ((-8, 8, 17), (-8, -width / 2, width / 2, 8), (0, 24, 48))
    cells = {(0, y, z) for y in range(3) for z in range(2)} | {(1, 1, 0)}
    index = {}
    groups = ([], [])
    for cell in sorted(cells):
        for delta, corners in SIDES.items():
            neighbor = tuple(a + b for a, b in zip(cell, delta))
            if neighbor in cells:
                continue
            ids = []
            for corner in corners:
                key = tuple(a + b for a, b in zip(cell, corner))
                ids.append(index.setdefault(key, len(index)))
            a, b, c, d = ids
            groups[cell[2]].extend(((a, b, c), (a, c, d)))
    vertices = np.asarray([[coords[i][v] for i, v in enumerate(key)] for key in index])
    mesh = trimesh.Trimesh(vertices, groups[0] + groups[1], process=False)
    if not mesh.is_volume or not np.isclose(mesh.volume, 16 * 16 * 48 + 9 * 24 * width):
        raise ValueError("invalid thin-tab fixture")
    return vertices, groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=float, required=True)
    args = parser.parse_args()
    write_glb(args.output, *fixture(args.width))


if __name__ == "__main__":
    main()
