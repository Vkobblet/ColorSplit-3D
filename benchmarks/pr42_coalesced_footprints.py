"""QA-only nearest/repeat rectangle sweep for the pinned PR 42 implementation.

The experiment coalesces exact raw RGB, not similar colors. It is not a
production replacement: the differential audit and the CLI comparisons are
limited to the tested cases.
"""

import numpy as np


def rectangles(image, limit=2048):
    """Cover each pixel exactly once; return None for noisy atlases."""
    active = {}
    finished = []
    for y, row in enumerate(image[::-1]):
        boundaries = np.r_[0, np.flatnonzero(np.any(row[1:] != row[:-1], axis=1)) + 1, len(row)]
        if len(boundaries) - 1 + len(finished) > limit:
            return None
        current = {}
        for x0, x1 in zip(boundaries[:-1], boundaries[1:], strict=True):
            key = int(x0), int(x1), tuple(map(int, row[x0]))
            current[key] = active.pop(key, y)
        finished.extend((x0, x1, y0, y, rgb) for (x0, x1, rgb), y0 in active.items())
        active = current
        if len(finished) + len(active) > limit:
            return None
    finished.extend((x0, x1, y0, len(image), rgb) for (x0, x1, rgb), y0 in active.items())
    return finished


def _factor(rgb, factor):
    rgb = np.asarray(rgb, dtype=float) / 255
    linear = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055)**2.4)
    linear = np.clip(linear * factor, 0, 1)
    return np.rint(255*np.where(linear <= .0031308, 12.92*linear,
                                1.055*linear**(1/2.4)-.055)).astype(int)


def coalesced_adaptive(model, source):
    """Choose the smaller conservative work bound per face (QA only)."""
    return coalesced(model, source, adaptive=True)


def coalesced(model, source, *, adaptive=False):
    from colorsplit.texture_samples import TextureAuditUnavailable, _clip, _has_area

    if any(s.vertex_at_corners is not None for s in model.texture_spans):
        raise TextureAuditUnavailable("interpolated_vertex_color")
    budget = 250_000
    checked = 0
    cache = {}
    for span in model.texture_spans:
        key = id(span.image)
        if adaptive and key in cache:
            image, rects = cache[key]
        else:
            image = np.asarray(span.image.convert("RGB"))
            height, width = image.shape[:2]
            rects = rectangles(image) if height*width <= 262_144 else None
            if adaptive and height*width<=262_144 and len(cache)<4:
                cache[key] = (image, rects)
        height, width = image.shape[:2]
        if rects is not None:
            rects = [(a, b, c, d, _factor(rgb, span.factor)) for a, b, c, d, rgb in rects]
        for face, uv in enumerate(span.uv_at_corners, span.start):
            u, v = (uv * [width, height]).T
            x0, x1 = int(np.floor(u.min())), int(np.floor(u.max()))
            y0, y1 = int(np.floor(v.min())), int(np.floor(v.max()))
            tx0, tx1, ty0, ty1 = x0//width, x1//width, y0//height, y1//height
            cells = (x1-x0+1)*(y1-y0+1)
            rectangle_candidates = None if rects is None else len(rects)*(tx1-tx0+1)*(ty1-ty0+1)
            use_cells = rects is None or (adaptive and cells <= rectangle_candidates)
            candidates = cells if use_cells else rectangle_candidates
            if checked + candidates > budget:
                raise TextureAuditUnavailable("texel_budget")
            checked += candidates
            if use_cells:
                # Match original scan and shared work budget for high-entropy atlases.
                for x in range(x0, x1+1):
                    strip = _clip(_clip(np.eye(3), u, x), -u, -x-1)
                    for y in range(y0, y1+1):
                        poly = _clip(_clip(strip, v, y), -v, -y-1)
                        if _has_area(poly):
                            rgb = _factor(image[height-1-y % height, x % width], span.factor)
                            yield face, poly @ source.triangles[face], rgb, [x % width, y % height]
                continue
            for tx in range(tx0, tx1+1):
                for ty in range(ty0, ty1+1):
                    for left, right, bottom, top, rgb in rects:
                        a, b = tx*width+left, tx*width+right
                        c, d = ty*height+bottom, ty*height+top
                        # Restrict to half-open cells even for constant integer UVs.
                        if a > x1 or b <= x0 or c > y1 or d <= y0:
                            continue
                        poly = _clip(_clip(np.eye(3), u, a), -u, -b)
                        poly = _clip(_clip(poly, v, c), -v, -d)
                        if _has_area(poly):
                            center = poly.mean(axis=0)
                            x = min(b-1, max(a, int(np.floor(center @ u))))
                            y = min(d-1, max(c, int(np.floor(center @ v))))
                            yield face, poly @ source.triangles[face], rgb, [x % width, y % height]
