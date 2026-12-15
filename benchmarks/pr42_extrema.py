"""QA-only exact extrema for fully consumed nearest/repeat footprints."""

import numpy as np


class GroupLimit(Exception):
    pass


class Extrema:
    def __init__(self, limit):
        self.groups = {}
        self.count = 0
        self.limit = limit

    def append(self, item):
        face, polygon, color, texel = item
        key = face, tuple(map(int,color))
        low, high = polygon.min(axis=0), polygon.max(axis=0)
        witness = tuple(texel)
        rec = self.groups.get(key)
        if rec is None:
            if len(self.groups) >= self.limit:
                raise GroupLimit
            self.groups[key] = low, high, [witness]*3, [witness]*3
        else:
            lo,hi,wl,wh = rec
            for axis in range(3):
                if low[axis] < lo[axis]:
                    lo[axis],wl[axis] = low[axis],witness
                if high[axis] > hi[axis]:
                    hi[axis],wh[axis] = high[axis],witness
        self.count += 1

    def evaluate(self, source, axis, cut, colors):
        """Use original strict inequalities; witness may not be the first hit."""
        for (face,rgb), (lo,hi,wl,wh) in self.groups.items():
            if np.all(source.triangles[face,:,axis]==cut):
                occup = source.face_normals[face,axis]>0, source.face_normals[face,axis]<0
            else:
                occup = lo[axis]<cut-1e-10, hi[axis]>cut+1e-10
            rgb = np.asarray(rgb)
            for side,present in enumerate(occup):
                if present and np.linalg.norm(rgb-colors[side])>24:
                    return {"texel_cells":self.count,"face":face,"source_rgb":rgb.tolist(),
                            "output_rgb":colors[side].tolist(),
                            "texel":list((wl,wh)[side][axis])}
        return {"texel_cells":self.count}
