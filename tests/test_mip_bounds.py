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


def test_node_selection_preserves_scene_scale_and_cut_coordinates(tmp_path):
    import pytest
    import trimesh as tr

    from benchmarks.mip_bounds import measure

    mesh = tr.creation.box()
    image = Image.new("RGB", (2, 2), (255, 0, 0))
    mesh.visual = tr.visual.texture.TextureVisuals(
        uv=np.full((len(mesh.vertices), 2), .25),
        material=tr.visual.material.PBRMaterial(baseColorTexture=image),
    )
    scene = tr.Scene()
    scene.add_geometry(mesh, node_name="near", geom_name="box")
    scene.graph.update(frame_to="far", matrix=tr.transformations.translation_matrix([5, 0, 0]),
                       geometry="box")

    def add_mipmap_sampler(header):
        header["samplers"] = [{"minFilter": 9987}]
        header["textures"][0]["sampler"] = 0

    path = tmp_path / "nodes.glb"
    path.write_bytes(tr.exchange.gltf.export_glb(scene, tree_postprocessor=add_mipmap_sampler))
    options = dict(palette=[[255, 0, 0], [0, 0, 255]], axis=0, cut=0.)
    whole = measure(path, 65, [.4], **options)
    near = measure(path, 65, [.4], node="near", **options)
    assert near["regions"] == [region for region in whole["regions"] if region["node"] == "near"]
    assert near["regions"][0]["footprints_mm"]["0.4"]["palette_area_fractions"]["certified"] == pytest.approx(1)
    far = measure(path, 65, [.4], node="far", show_failures=True, **options)["regions"][0]
    failures = far["footprints_mm"]["0.4"]["largest_rejected_faces"]
    assert sum(row["outside_tolerance_mm2"] for row in failures) == pytest.approx(far["surface_area_mm2"])
    assert all(row["center_mm"][0] > 0 for row in failures)
    inset = [[20, -6, -6], [34, 6, 6], [255, 0, 0]]
    corrected = measure(path, 65, [.4], node="far", inset=inset, **options)
    assert corrected["palette_cut"]["inset"]["bounds_mm"] == inset[:2]
    fractions = corrected["regions"][0]["footprints_mm"]["0.4"]["palette_area_fractions"]
    assert fractions["certified"] == pytest.approx(1)
    with pytest.raises(ValueError, match="positive extent"):
        measure(path, 65, [.4], node="far", inset=[inset[1], inset[0], inset[2]], **options)
    assigned = measure(path, 65, [.4], node="far", axis=None,
                       palette=[[255, 0, 0], [0, 0, 255]],
                       face_labels=[0] * 4 + [1] * 4 + [None] * 4)
    refined = measure(path, 65, [.4], node="far", axis=None,
                      palette=[[255, 0, 0], [0, 0, 255]],
                      face_labels=[[0, 1, None, [0, 1, 0, 1]]] * 12)
    refined_fractions = refined["regions"][0]["footprints_mm"]["0.4"]["palette_area_fractions"]
    assert list(refined_fractions.values()) == pytest.approx([.375, .375, .25])
    with pytest.raises(ValueError, match="subdivision"):
        measure(path, 65, [.4], node="far", axis=None, palette=[[255, 0, 0]], face_labels=[[0]] * 12)
    assert assigned["face_palette"]["assigned_faces"] == 8
    assigned_fractions = assigned["regions"][0]["footprints_mm"]["0.4"]["palette_area_fractions"]
    assert list(assigned_fractions.values()) == pytest.approx([1/3, 1/3, 1/3])
    with pytest.raises(ValueError, match="per original face"):
        measure(path, 65, [.4], node="far", axis=None, palette=[[255, 0, 0]],
                face_labels=[-1] * 12)
    with pytest.raises(ValueError, match="Unknown scene node"):
        measure(path, 65, [.4], node="missing", **options)
    with pytest.raises(ValueError, match="Face detail requires"):
        measure(path, 65, [.4], show_failures=True, **options)


def test_local_inset_accounts_for_area_on_both_sides_of_axial_cut():
    from benchmarks.mip_bounds import palette_areas

    levels = box_mipmaps(Image.new("RGB", (2, 2), (255, 0, 0)))
    uv = np.full((3, 2), .25)
    points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    palette = np.array([[255, 0, 0], [255, 0, 0]])
    inset = np.array([[.5, -1, 0], [2, 2, 1], [0, 0, 255]])

    areas, _ = palette_areas(uv, points[:, 1], .25, palette, levels, 0, 0, 100,
                             points=points, inset=inset)
    np.testing.assert_allclose(areas, [.75, .25, 0])

    coplanar, _ = palette_areas(uv, points[:, 2], 0, palette, levels, 0, 0, 100,
                                points=points, inset=inset)
    np.testing.assert_allclose(coplanar, [0, .25, .75])
