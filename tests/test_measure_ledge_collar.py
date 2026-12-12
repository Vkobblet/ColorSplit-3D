from pathlib import Path
import runpy
from zipfile import ZipFile

import pytest
import trimesh

from colorsplit.engine import Part
from colorsplit.export import assembly_3mf

measure = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "benchmarks/measure_ledge_collar.py")
)["measure"]


@pytest.mark.parametrize("cut, expected_adjacent", [(30.2, 12), (30.7, 0)])
def test_collars_can_be_separate_from_color_bleed(tmp_path, cut, expected_adjacent):
    # Keep the collar narrow so probes lie on the exposed surface.
    body = trimesh.creation.box(extents=[32, 22, 30])
    body.apply_translation([0, 0, 15])
    collar = trimesh.creation.box(extents=[24, 18, cut - 30])
    collar.apply_translation([0, 0, (30 + cut) / 2])
    lower = trimesh.boolean.union([body, collar], engine="manifold")
    upper = trimesh.creation.box(extents=[24, 18, 48 - cut])
    upper.apply_translation([0, 0, (48 + cut) / 2])
    zip_path = tmp_path / "output.zip"
    with ZipFile(zip_path, "w") as archive:
        archive.writestr("assembly.3mf", assembly_3mf([
            Part(lower, (255, 0, 0), "wide"),
            Part(upper, (0, 0, 255), "narrow"),
        ]))
    observed = measure(zip_path, .2, False)
    assert observed["collar"] == {"matches": 12, "samples": 12, "ambiguous": 0}
    assert observed["adjacent"] == {
        "matches": expected_adjacent, "samples": 12, "ambiguous": 0,
    }
