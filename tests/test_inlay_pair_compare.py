import json
from pathlib import Path
import runpy
from subprocess import CompletedProcess

import pytest

runner = runpy.run_path(str(Path(__file__).resolve().parents[1]
                             / "benchmarks/inlay_pair_compare.py"))
summarize = runner["summarize"]


def report():
    return {
        "status": "diagnostic_only",
        "views": [{"visible_pixels": 20} for _ in range(6)],
        "inlay_trial": {"passed": True, "reason": "digital_only", "selected_patches": ["-Z:1", "+X:2"]},
        "projected_color_fidelity": {"totals": {"source": 120, "result_depth_and_color": 63}},
    }


def process(data, exit_code=0, stderr='notice\n{"peak_rss_kib": 123}'):
    return CompletedProcess([], exit_code, json.dumps(data), stderr)


def test_benchmark_distinguishes_pair_refusal_and_process_failure():
    d = report()
    good = summarize(process(d), .5)
    assert (good["outcome"], good["source_pixels"], good["depth_color_matches"]) == (
        "verified_pair", 120, 63)
    assert summarize(process(d, 1, stderr="/local/path"), .5)["outcome"] == "process_error"
    d["inlay_trial"] = {"passed": False, "reason": "no_joint_candidate_passed"}
    d.pop("projected_color_fidelity")
    refused = summarize(process(d), .5)
    assert refused["outcome"] == "refused" and refused["depth_color_matches"] is None


@pytest.mark.parametrize("bad_count", [True, -3, 121, "63"])
def test_benchmark_does_not_count_an_inconsistent_candidate(bad_count):
    d = report()
    d["projected_color_fidelity"]["totals"]["result_depth_and_color"] = bad_count
    assert summarize(process(d), .5)["outcome"] == "invalid_report"


def test_invalid_telemetry_does_not_overwrite_child_result():
    d = report()
    result = summarize(process(d, stderr='{"outcome":"refused","exit_code":99}'), .5)
    assert result["outcome"] == "verified_pair" and result["exit_code"] == 0
    assert "peak_rss_kib" not in result

def test_repeated_pairs_alternate_host_order_but_keep_their_side_identity():
    assert list(runner["planned_runs"](3)) == [
        (1, 1, 0), (1, 2, 1), (2, 1, 1), (2, 2, 0), (3, 1, 0), (3, 2, 1)
    ]
    with pytest.raises(ValueError, match="Repetitions"):
        list(runner["planned_runs"](6))
