from pathlib import Path
import runpy

probe = runpy.run_path(str(Path(__file__).resolve().parents[1]
                           / "benchmarks/support_socket_probe.py"))
audit = probe["audit"]
enters = probe["enters_cylinder"]


def test_segment_enters_between_endpoints_but_not_above_socket():
    assert enters((-2, 0, 1), (2, 0, 1), 0, 0, 1, 0, 2)
    assert not enters((-2, 0, 3), (2, 0, 3), 0, 0, 1, 0, 2)
    assert not enters((-2, 0, 2), (2, 0, 5), 0, 0, 1, 0, 2)


def test_reports_positive_support_not_wall_travel_retract_or_prime():
    gcode = """G90
M83
G0 X-2 Z1
; TYPE:Support interface
G1 X2 E.2
G1 X-2
G1 X2 E-.1
G1 E.15
; FEATURE: Outer wall
G1 X-2 E.2
"""
    result = audit(gcode.splitlines(), x=0, y=0, radius=1, low=0, high=2)
    assert result["status"] == "centerline_probe"
    assert result["support_linear_moves"] == result["socket_linear_hits"] == 1


def test_unhandled_arc_or_reset_is_not_a_clear_socket():
    gcode = """M83
; FEATURE: Support
G2 X2 Y1 I1 J0 E.2
G92 X0
"""
    result = audit(gcode.splitlines(), x=0, y=0, radius=1, low=0, high=2)
    assert result["status"] == "incomplete"
    assert result["unsupported_support_arcs"] == 1
    assert result["unsupported_machine_mode"] == "coordinate reset"
