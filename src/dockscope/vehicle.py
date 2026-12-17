"""Planar follower model and the approach controller.

The follower is a unicycle: it moves along its heading and turns at a limited
yaw rate. There is no sway, so it cannot move sideways.
"""

import math
from dataclasses import dataclass

from .cone import wrap_angle


def clamp(value, low, high):
    return max(low, min(high, value))


@dataclass
class Follower:
    x: float
    y: float
    heading: float
    speed: float = 0.0

    def step(self, speed_cmd, yaw_rate_cmd, dt, limits):
        """Move forward by dt seconds with the speed and yaw rate commands."""
        yaw_rate = clamp(yaw_rate_cmd, -limits.max_yaw_rate, limits.max_yaw_rate)
        dv = clamp(speed_cmd - self.speed, -limits.max_accel * dt, limits.max_accel * dt)
        self.speed = clamp(self.speed + dv, 0.0, limits.max_speed)
        # Turn first by half the step so a constant turn follows the arc closely.
        mid = self.heading + 0.5 * yaw_rate * dt
        self.x += self.speed * math.cos(mid) * dt
        self.y += self.speed * math.sin(mid) * dt
        self.heading = wrap_angle(self.heading + yaw_rate * dt)


@dataclass
class Limits:
    max_speed: float = 1.0
    max_accel: float = 0.3
    max_yaw_rate: float = math.radians(20)

    def __post_init__(self):
        if self.max_speed <= 0 or self.max_accel <= 0 or self.max_yaw_rate <= 0:
            raise ValueError("speed, acceleration and yaw rate limits must be positive")


@dataclass
class Controller:
    """Steer toward a point on the dock axis and slow down near the dock.

    The target is on the dock axis, lookahead metres further out than the
    vehicle's own position along the axis, and never closer to the dock than
    the capture point. Far out this pulls the vehicle onto the axis; close in
    the target is the capture point itself.
    """

    lookahead: float = 4.0
    heading_gain: float = 1.5
    approach_speed: float = 0.6
    slow_distance: float = 3.0

    def __post_init__(self):
        if self.lookahead <= 0:
            raise ValueError("lookahead must be positive")
        if self.heading_gain <= 0:
            raise ValueError("heading_gain must be positive")
        if self.approach_speed <= 0 or self.slow_distance <= 0:
            raise ValueError("approach_speed and slow_distance must be positive")

    def target(self, dock, x, y):
        along, _ = dock.to_dock_frame(x, y)
        target_along = max(along - self.lookahead, 0.0)
        return dock.from_dock_frame(target_along, 0.0)

    def command(self, dock, follower):
        tx, ty = self.target(dock, follower.x, follower.y)
        dx = tx - follower.x
        dy = ty - follower.y
        distance = math.hypot(follower.x - dock.x, follower.y - dock.y)
        if math.hypot(dx, dy) < 1e-9:
            heading_error = 0.0
        else:
            heading_error = wrap_angle(math.atan2(dy, dx) - follower.heading)
        yaw_rate = self.heading_gain * heading_error
        speed = self.approach_speed * min(1.0, distance / self.slow_distance)
        return speed, yaw_rate
