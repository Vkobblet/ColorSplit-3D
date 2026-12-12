import numpy as np
import pytest
import trimesh

from colorsplit.auto_inlays import Candidate,choose_two
from colorsplit.local_inlays import Patch


def big_host():
    return trimesh.creation.box(extents=[16,12,4])


def loc(x, *, area=8., name="", label=1, z=2.):
    return Candidate(name,Patch("+Z",np.ones((7,7),dtype=bool),np.full((7,7),z),
                                np.array([x,-1.2]),.4),label,area)


def test_largest_failed_location_does_not_prevent_alternative_layout():
    choices=[loc(-5,name="left"),loc(2,name="right",label=2),loc(0,area=40.,name="not-on-host",z=12.)]
    r,p,colors=choose_two(big_host(),choices,nonconvex=True)
    assert r["passed"] and len(p)==3
    assert set(r["selected_patches"])=={"left","right"}
    assert set(colors)=={1,2}
    assert r["screened_candidates"][0]["trials"][0]["reason"]=="host_surface_not_close"
    assert not r["physical_print_verified"]


def test_lone_candidate_does_not_become_a_successful_assembly():
    r,p,colors=choose_two(big_host(),[loc(-5,name="left")])
    assert not p and not colors and not r["passed"]
    assert r["paired_attempts"]==[]


def test_refuse_unbounded_depth_and_location_sets():
    with pytest.raises(ValueError,match="cut depths"):
        choose_two(big_host(),[],depths=[.5,.7,.9])
    with pytest.raises(ValueError,match="candidate locations"):
        choose_two(big_host(),[loc(0)]*37)


def test_auto_cli_and_body_pitch_work_together(tmp_path):
    import json
    import subprocess
    import sys
    from test_projected_uv import fixture
    p=fixture(tmp_path,solid=True)
    r=subprocess.run([sys.executable,"-m","colorsplit","color-patches",str(p),
                      "--size","10","--auto-inlays","--body-pitch",".45","--sample-uv"],
                     check=True,capture_output=True,text=True)
    result=json.loads(r.stdout)
    assert not result["physical_inserts_created"]
    assert result["inlay_trial"]["reason"]=="no_joint_candidate_passed"
    assert result["inlay_trial"]["paired_attempts"]==[]
