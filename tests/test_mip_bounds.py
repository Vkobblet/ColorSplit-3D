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


def test_palette_subdivision_keeps_a_real_atlas_crossing():
    from benchmarks.mip_bounds import palette_areas

    image = Image.fromarray(np.array([[[255, 0, 0]] * 4 + [[0, 0, 255]] * 4], dtype=np.uint8))
    levels = box_mipmaps(image)
    uv = np.array([[.20, .5], [.80, .5], [.20, .75]])
    positions = np.array([-.3, .3, -.3])
    palette = np.array([[255, 0, 0], [0, 0, 255]])

    coarse, _ = palette_areas(uv, positions, 0, palette, levels, 0, 0, 1000)
    refined, _ = palette_areas(uv, positions, 0, palette, levels, 0, 4, 10000)
    assert refined[0] > coarse[0]
    assert refined[1] > 0
    assert refined[0] < 1
    np.testing.assert_allclose(refined.sum(), 1)


def test_tight_bounds_allow_omitted_nearest_magnification():
    image = Image.fromarray(np.array([[[255, 0, 0], [0, 0, 255]]], dtype=np.uint8))
    levels = box_mipmaps(image)
    uv = np.array([[.48, .5], [.49, .5], [.49, .6]])
    linear, _ = face_color_bounds(uv, levels, 0, 50, tight=True)
    omitted, _ = face_color_bounds(uv, levels, 0, 50, tight=True, nearest_mag=True)
    assert linear[1, 0] < 255 and linear[0, 2] > 0
    np.testing.assert_allclose(omitted[[1, 0], [0, 2]], [255, 0])


def test_palette_only_separates_cut_loss_from_missing_colors():
    from benchmarks.mip_bounds import palette_areas

    image = Image.fromarray(np.array([[[255, 0, 0]] * 4 + [[0, 0, 255]] * 4], dtype=np.uint8))
    levels = box_mipmaps(image)
    # Both colored stripes span the same range along the proposed cut axis.
    positions = np.array([-1., 1., 1.])
    palette = np.array([[255, 0, 0], [0, 0, 255]])
    stripes = [np.full((3, 2), u) for u in (.2, .8)]

    axial = [palette_areas(uv, positions, 0, palette, levels, 0, 2, 100)[0] for uv in stripes]
    free = [palette_areas(uv, None, 0, palette, levels, 0, 2, 100)[0] for uv in stripes]
    np.testing.assert_allclose(np.mean(axial, axis=0), [.5, .5, 0])
    np.testing.assert_allclose(free, [[1, 0, 0], [1, 0, 0]])
    absent, _ = palette_areas(stripes[1], None, 0, palette[:1], levels, 0, 2, 100)
    np.testing.assert_allclose(absent, [0, 1, 0])
