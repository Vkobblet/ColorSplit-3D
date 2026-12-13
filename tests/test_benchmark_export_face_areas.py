from pathlib import Path

import numpy as np


def test_tetrahedron_export_probe_preserves_volume_and_varies_face_area(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "benchmarks"))
    from probe_export_face_areas import min_face_area, split_face

    for offset in (0., 4096.):
        exact = split_face(0., offset)
        tiny = split_face(2**-24, offset)
        assert exact.is_volume and tiny.is_volume
        np.testing.assert_array_equal(exact.bounds, tiny.bounds)
        assert exact.volume == tiny.volume == 10.
        assert min_face_area(exact) == 0.
        assert min_face_area(tiny) == 2**-23
