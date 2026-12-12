import numpy as np
import pytest
import trimesh

from colorsplit.piecewise_host import piecewise_body, validated_exterior


def box(extents, center=(0,0,0)):
    return trimesh.creation.box(extents=extents).apply_translation(center)


def gap_shell(extents,center=(0,0,0)):
    m=box(extents,center)
    m.invert()
    return m


def test_small_valid_nested_cavity_can_fill_without_changing_external_bounds():
    outer=box([10,10,10])
    source=trimesh.util.concatenate([outer,gap_shell([1,1,1])])
    result,r=validated_exterior(source)
    assert r["reason"]=="validated_piecewise_exterior"
    assert r["inward_shells"]==1 and r["cavity_volume_outside_mm3"]==0
    assert r["filled_cavity_fraction"]==pytest.approx(.001)
    assert result.volume==pytest.approx(1000)
    assert np.allclose(result.bounds,outer.bounds)


def test_refuse_large_intentionally_hollow_mesh():
    source=trimesh.util.concatenate([box([10,10,10]),gap_shell([5,5,5])])
    result,r=validated_exterior(source)
    assert result is None and r["reason"]=="cavity_fill_budget"


def test_refuse_nontrivial_separate_positive_solid():
    source=trimesh.util.concatenate([box([10,10,10]),box([.4,.4,.4],[7,0,0])])
    result,r=validated_exterior(source)
    assert result is None and r["reason"]=="multiple_or_missing_outer_shells"


def test_refuse_an_inward_shell_outside_parent():
    source=trimesh.util.concatenate([box([10,10,10]),gap_shell([1,1,1],[9,0,0])])
    result,r=validated_exterior(source)
    assert result is None and r["reason"]=="inward_shell_not_enclosed"


def test_piecewise_merge_keeps_global_normalization():
    a,b=box([8,6,6]),box([6,6,6],[5,0,0])
    source=trimesh.util.concatenate([a,b])
    exterior,info=piecewise_body(source,[a,b],12,.35)
    assert exterior is not None,info
    assert info["group_methods"]==["weld_manifold","weld_manifold"]
    assert np.allclose(exterior.bounds,[[-6,-3,0],[6,3,6]])


def test_exact_containment_checks_concavities_not_only_global_bounds():
    from colorsplit.engine import _bool
    lshape=_bool("union",box([10,4,8]),box([4,10,8],[3,3,0]))
    pocket=gap_shell([.5,.5,.5],[-3,5,0])
    assert np.all(pocket.bounds[0]>lshape.bounds[0])
    assert np.all(pocket.bounds[1]<lshape.bounds[1])
    result,r=validated_exterior(trimesh.util.concatenate([lshape,pocket]))
    assert result is None and r["reason"]=="inward_shell_not_enclosed"
    assert r["cavity_volume_outside_mm3"]==pytest.approx(.125)
