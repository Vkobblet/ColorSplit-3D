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


def test_xy_arc_direction_changes_the_socket_hit():
    prefix = "G17\nG91.1\nG0 X-2 Z1\nM83\n;FEATURE: Support interface\n"
    clockwise = audit((prefix + "G2 X2 I2 J0 E.2").splitlines(),
                      x=0, y=2, radius=.1, low=0, high=2)
    counterclockwise = audit((prefix + "G3 X2 I2 J0 E.2").splitlines(),
                             x=0, y=2, radius=.1, low=0, high=2)
    assert clockwise["socket_arc_hits"] == 1
    assert counterclockwise["socket_arc_hits"] == 0
    assert clockwise["support_arc_moves"] == counterclockwise["support_arc_moves"] == 1


def test_arc_height_is_clipped_to_socket():
    trace = "G0 X-2 Z1\nM83\n;TYPE:Support\nG2 X2 Z5 I2 E.2"
    assert audit(trace.splitlines(), x=0, y=2, radius=.1, low=0, high=2)["socket_arc_hits"] == 0
    assert audit(trace.splitlines(), x=0, y=2, radius=.1, low=2.8, high=3.2)["socket_arc_hits"] == 1


def test_full_circle_and_unsupported_plane():
    trace = "G0 X-2 Z1\nM83\n;TYPE:Support\nG2 I2 E.2"
    assert audit(trace.splitlines(), x=2, y=0, radius=.1, low=0, high=2)["socket_arc_hits"] == 1
    result = audit(("G18\n" + trace).splitlines(), x=2, y=0, radius=.1, low=0, high=2)
    assert result["status"] == "incomplete" and result["unsupported_support_arcs"] == 1


def test_xy_margin_flags_linear_move_and_arc_without_counting_centerline_hits():
    trace = """G0 X-1 Y1.1 Z1
M83
;TYPE:Support
G1 X1 E.2
G0 X-1.1 Y0
G2 I1.1 E.2
G0 X-1 Y1.1 Z3
G1 X1 E.2
"""
    result = audit(trace.splitlines(), x=0, y=0, radius=1, low=0, high=2, xy_margin=.15)
    assert result["socket_linear_hits"] == result["socket_arc_hits"] == 0
    assert result["socket_margin_only_linear_hits"] == result["socket_margin_only_arc_hits"] == 1
    assert result["xy_margin_mm"] == .15


def test_role_free_gcode_does_not_imply_no_supports():
    result = audit(["G0 X-2 Z1", "M83", "G1 X2 E.2"], x=0, y=0, radius=1, low=0, high=2)
    assert result["status"] == "incomplete"
    assert not result["role_annotations_seen"]


def test_invalid_xy_margin_is_rejected():
    import pytest
    for margin in (-.1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            audit([], x=0, y=0, radius=1, low=0, high=2, xy_margin=margin)
