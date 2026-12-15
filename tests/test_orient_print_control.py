from pathlib import Path
import runpy

import pytest
import trimesh


def test_six_rigid_poses_preserve_volume(tmp_path):
    module = runpy.run_path(str(Path(__file__).resolve().parents[1]
                                / "benchmarks/orient_print_control.py"))
    path = tmp_path / "box.stl"
    original = trimesh.creation.box(extents=[12, 18, 30])
    original.export(path)
    report = module["generate"](path, tmp_path / "orientations")
    assert len(report) == 6
    for result in report:
        mesh = trimesh.load_mesh(tmp_path / "orientations" / f"box-{result['pose']}.stl")
        assert mesh.is_volume
        assert mesh.volume == pytest.approx(original.volume)
        assert sorted(mesh.extents) == pytest.approx(sorted(original.extents))
        assert mesh.bounds[0][2] == pytest.approx(0, abs=1e-6)
    with pytest.raises(FileExistsError):
        module["generate"](path, tmp_path / "orientations")
