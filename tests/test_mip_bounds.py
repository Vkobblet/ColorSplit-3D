import numpy as np
from PIL import Image

from benchmarks.mip_bounds import box_mipmaps, face_color_bounds


def test_mip_bounds_include_color_across_atlas_boundary():
    image = Image.fromarray(np.array([[[255, 0, 0]] * 4 + [[0, 0, 255]] * 4], dtype=np.uint8))
    levels = box_mipmaps(image)
    inside = np.array([[.18, .5], [.19, .5], [.20, .5]])
    crossing = np.array([[.43, .5], [.50, .5], [.55, .5]])

    local, _ = face_color_bounds(inside, levels, 0, 20)
    mixed, _ = face_color_bounds(crossing, levels, 0, 20)
    coarse, _ = face_color_bounds(inside, levels, 2.5, 20)
    np.testing.assert_allclose(local, [[255, 0, 0], [255, 0, 0]])
    np.testing.assert_allclose(mixed, [[0, 0, 0], [255, 0, 255]])
    # Level 2 can span both colors with repeat wrapping, while level 3
    # contributes half of its fixed 1x1 linear-light average.
    np.testing.assert_allclose(coarse[:, 2], [136.960176273, 224.610380378])
