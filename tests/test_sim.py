import math

import pytest

from dockscope.cone import Dock, inside_cone
from dockscope.sim import simulate
from dockscope.vehicle import Controller, Follower, Limits


def test_straight_approach_on_axis_docks():
    dock = Dock()
    result = simulate(dock, Follower(-15, 0, 0))
    assert result.status == "docked"
    assert result.distance <= dock.capture_radius
    assert abs(result.lateral) < 1e-9
    assert abs(result.heading_error) < 1e-9


def test_offset_start_docks_inside_cone():
    dock = Dock()
    result = simulate(dock, Follower(-18, 5, math.radians(-10)))
    assert result.status == "docked"
    # Once inside the cone length the track should stay inside the cone.
    near = [r for r in result.track if 0 < r["along"] <= dock.length]
    assert near
    assert all(inside_cone(dock, r["x"], r["y"]) for r in near)


def test_rotated_dock_docks():
    dock = Dock(x=4, y=-3, heading=math.radians(200))
    # Start on the approach side, a bit off axis.
    sx, sy = dock.from_dock_frame(16, 3)
    result = simulate(dock, Follower(sx, sy, dock.heading + math.radians(30)))
    assert result.status == "docked"
    assert abs(result.heading_error) < math.radians(10)


def test_start_beside_dock_misses():
    dock = Dock()
    result = simulate(dock, Follower(0, 6, -math.pi / 2))
    assert result.status == "missed"


def test_slow_turn_from_wide_angle_misses():
    dock = Dock(half_angle=math.radians(10))
    limits = Limits(max_yaw_rate=math.radians(2))
    result = simulate(dock, Follower(-6, 5, math.radians(90)), limits=limits)
    assert result.status == "missed"


def test_timeout():
    result = simulate(Dock(), Follower(-50, 0, 0), max_time=5)
    assert result.status == "timeout"
    assert result.time == pytest.approx(5, abs=0.05)
    assert not result.docked


def test_limits_are_respected():
    limits = Limits(max_speed=0.8, max_accel=0.2, max_yaw_rate=math.radians(10))
    result = simulate(Dock(), Follower(-20, 6, math.radians(60)), limits=limits, dt=0.1)
    speeds = [r["speed"] for r in result.track]
    assert max(speeds) <= limits.max_speed + 1e-12
    for a, b in zip(speeds, speeds[1:]):
        assert abs(b - a) <= limits.max_accel * 0.1 + 1e-12
    headings = [r["heading"] for r in result.track]
    for a, b in zip(headings, headings[1:]):
        turn = math.atan2(math.sin(b - a), math.cos(b - a))
        assert abs(turn) <= limits.max_yaw_rate * 0.1 + 1e-12


def test_speed_drops_near_dock():
    result = simulate(Dock(), Follower(-15, 0, 0))
    assert result.status == "docked"
    cmds = [r["speed_cmd"] for r in result.track]
    assert cmds[-1] < cmds[0]


def test_caller_follower_not_modified():
    f = Follower(-15, 0, 0)
    simulate(Dock(), f)
    assert (f.x, f.y, f.speed) == (-15, 0, 0)


def test_controller_target_on_axis():
    dock = Dock(heading=math.radians(45))
    c = Controller(lookahead=4)
    x, y = dock.from_dock_frame(12, 3)
    tx, ty = c.target(dock, x, y)
    along, lateral = dock.to_dock_frame(tx, ty)
    assert along == pytest.approx(8)
    assert lateral == pytest.approx(0)
    x, y = dock.from_dock_frame(2, 1)
    tx, ty = c.target(dock, x, y)
    assert tx == pytest.approx(dock.x)
    assert ty == pytest.approx(dock.y)


def test_bad_parameters():
    with pytest.raises(ValueError):
        simulate(Dock(), Follower(-10, 0, 0), dt=0)
    with pytest.raises(ValueError):
        Limits(max_speed=0)
    with pytest.raises(ValueError):
        Controller(lookahead=-1)
