from pathlib import Path
import runpy

import numpy as np

from colorsplit.engine import Config, _normalize, _prepared
from colorsplit.io import load_model
from colorsplit.visible_color import analyze


def test_crown_control_keeps_uv_count_but_triggers_relief_screen(tmp_path):
    generator = Path(__file__).resolve().parents[1] / "benchmarks" / "texture_island_control.py"
    generate = runpy.run_path(str(generator))["generate"]
    stats = []
    for crown in (0, 8):
        path = tmp_path / f"crown-{crown}.glb"
        generate(path, crown_mm=crown)
        model = load_model(path, capture_uv=True)
        assert len(model.mesh.faces) == 3072
        np.testing.assert_allclose(model.mesh.extents, [48, 36, 8+crown], atol=1e-4)
        body, method = _prepared(_normalize(model.mesh, 48), Config())
        assert method == "weld_manifold" and body.is_volume
        report = analyze(model, size=48, pitch=.4, bins=2, nozzle=.4, sample_uv=True)
        stats.append(next(v for v in report["views"] if v["direction"] == "+Z"))
    flat, curved = stats
    assert flat["candidate_count"] == 2 and curved["candidate_count"] == 0
    assert flat["non_dominant_labels"] == curved["non_dominant_labels"]
    assert curved["rejected_by_first_reason"]["deep_surface_relief"] == 2
