import math

import pytest

from dockscope.cone import Dock, cone_outline, inside_cone, wrap_angle


def test_wrap_angle():
    assert wrap_angle(0.0) == 0.0
    assert wrap_angle(3 * math.pi) == pytest.approx(math.pi)
    assert wrap_angle(-3 * math.pi / 2) == pytest.approx(math.pi / 2)
    assert wrap_angle(math.pi / 2 + 2 * math.pi) == pytest.approx(math.pi / 2)


def test_dock_frame_heading_zero():
    dock = Dock(x=0, y=0, heading=0)
    # Entry direction is +x, so the approach side is at negative x.
    along, lateral = dock.to_dock_frame(-5, 1)
    assert along == pytest.approx(5)
    assert lateral == pytest.approx(1)
    along, _ = dock.to_dock_frame(2, 0)
    assert along == pytest.approx(-2)


def test_dock_frame_round_trip():
    dock = Dock(x=3, y=-2, heading=math.radians(130))
    for x, y in [(0, 0), (10, 4), (-7, 2.5)]:
        along, lateral = dock.to_dock_frame(x, y)
        bx, by = dock.from_dock_frame(along, lateral)
        assert bx == pytest.approx(x)
        assert by == pytest.approx(y)


def test_inside_on_axis_and_outside_angle():
    dock = Dock(half_angle=math.radians(20), length=10, capture_radius=0.5)
    assert inside_cone(dock, -5, 0)
    # At 5 m out the cone is 5 * tan(20 deg) = 1.82 m wide on each side.
    assert inside_cone(dock, -5, 1.8)
    assert not inside_cone(dock, -5, 1.9)
    assert not inside_cone(dock, -5, -1.9)


def test_edge_counts_as_inside():
    dock = Dock(half_angle=math.radians(30))
    edge = 4 * math.tan(math.radians(30))
    assert inside_cone(dock, -4, edge)


def test_behind_dock_and_beyond_length():
    dock = Dock(length=10)
    assert not inside_cone(dock, 1, 0)
    assert not inside_cone(dock, 0, 0)
    assert inside_cone(dock, -9.9, 0)
    assert not inside_cone(dock, -10.1, 0)


def test_rotated_dock():
    # Entry direction north: the approach side is south of the dock.
    dock = Dock(x=1, y=1, heading=math.pi / 2, half_angle=math.radians(15))
    assert inside_cone(dock, 1, -4)
    assert not inside_cone(dock, 1, 6)
    assert not inside_cone(dock, 3, -4)


def test_outline_closes_and_lies_on_edges():
    dock = Dock(half_angle=math.radians(25), length=8)
    pts = cone_outline(dock)
    assert pts[0] == pts[-1] == (dock.x, dock.y)
    for x, y in pts[1:3]:
        along, lateral = dock.to_dock_frame(x, y)
        assert along == pytest.approx(dock.length)
        assert abs(lateral) == pytest.approx(along * math.tan(dock.half_angle))


def test_bad_parameters():
    with pytest.raises(ValueError):
        Dock(half_angle=0)
    with pytest.raises(ValueError):
        Dock(half_angle=math.pi / 2)
    with pytest.raises(ValueError):
        Dock(length=-1)
    with pytest.raises(ValueError):
        Dock(length=5, capture_radius=5)
