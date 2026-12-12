import json
import subprocess
import sys

import numpy as np
import pytest
import trimesh

from colorsplit.view_repair import _ray_fields, constrain, projection_geometry


def box(extents, at=(0,0,0)):
    return trimesh.creation.box(extents=extents).apply_translation(at)


def test_reflected_camera_rays_share_lattice_columns():
    source=box([4,3,2],[8,2,1])
    origin=np.array([5.,0.,-.5])
    rays=_ray_fields(source,origin,(13,10,7),.5)
    for i,ends in enumerate(source.bounds.T):
        pos,zpos=rays[i,"+"]
        neg,zneg=rays[i,"-"]
        assert pos.any() and np.array_equal(pos,neg)
        assert np.allclose(zpos[pos],ends[1])
        assert np.allclose(zneg[neg],-ends[0])


def test_trims_an_extra_silhouette_without_opening_a_solid():
    source=box([9,8,7],[1,2,3])
    too_wide=box([10.8,8,7],[1,2,3])
    base=projection_geometry(source,too_wide,.4)
    modified,details=constrain(source,too_wide,pitch=.3,margin=.3)
    assert modified is not None, details
    assert modified.is_volume
    new=projection_geometry(source,modified,.4)
    assert new["extra_fraction"]<base["extra_fraction"]
    assert new["missing_fraction"]<.03


def test_rejects_carve_that_would_remove_bulk_of_solid():
    _,details=constrain(box([4,4,4]),box([9,9,9]),pitch=.4,margin=.3)
    assert details["reason"]=="removal_budget"


def test_cli_shape_trial_never_writes_output(tmp_path):
    p=tmp_path/"neutral.stl"
    box([5,6,7]).export(p)
    r=subprocess.run([sys.executable,"-m","colorsplit","view-repair",str(p),"--size","7","--margin",".45"],
                     check=True,capture_output=True,text=True)
    rep=json.loads(r.stdout)
    assert "initial_projection" in rep and len(rep["trials"])==1
    assert not rep["print_files_exported"]
    assert list(tmp_path.iterdir())==[p]


def test_silhouette_only_mode_does_not_remove_more_than_depth_mode():
    source=box([9,8,7],[1,2,3])
    candidate=box([10.8,8,7],[1,2,3])
    _,ordinary=constrain(source,candidate,pitch=.3,margin=.3)
    result,outline=constrain(source,candidate,pitch=.3,margin=.3,silhouette_only=True)
    assert result is not None, outline
    assert outline["silhouette_only"]
    assert outline["removed_voxel_fraction"]<=ordinary["removed_voxel_fraction"]
