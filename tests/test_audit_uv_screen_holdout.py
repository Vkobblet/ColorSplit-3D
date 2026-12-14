from pathlib import Path
import runpy

import pytest


def test_holdout_summary_distinguishes_unmeasured_from_zero_candidates(monkeypatch):
    folder = Path(__file__).resolve().parents[1] / "benchmarks"
    monkeypatch.syspath_prepend(str(folder))
    summarize = runpy.run_path(str(folder / "audit_uv_screen_holdout.py"))["summarize"]
    error = summarize({"status": "error", "reason": "unsupported texture"})
    assert error == {"status": "cli_error", "reason": "unsupported texture"}
    measured = {
        "status": "diagnostic_only", "physical_inserts_created": False,
        "views": [{"visible_pixels": 100, "candidate_count": 0,
                   "rejected_by_first_reason": {"touches_silhouette": 2}}],
        "inlay_trial": {"passed": False, "reason": "single_volume_required"},
    }
    summary = summarize(measured)
    assert summary["candidate_count"] == 0 and summary["visible_pixels"] == 100
    assert summary["touches_silhouette"] == 2 and not summary["digital_pair"]
    with pytest.raises(ValueError, match="in-memory"):
        summarize(dict(measured, physical_inserts_created=True))
