"""Docking station geometry and the cone-shaped capture region.

The dock is a point with a heading. The heading is the direction a vehicle
travels when it goes straight into the dock, so the capture cone opens on the
side the vehicle approaches from, opposite the dock heading.
"""

import math
from dataclasses import dataclass


def wrap_angle(a):
    """Wrap an angle in radians to (-pi, pi]."""
    a = math.fmod(a + math.pi, 2 * math.pi)
    if a <= 0:
        a += 2 * math.pi
    return a - math.pi


@dataclass
class Dock:
    """A docking station.

    x, y is the capture point in metres, heading the entry direction in
    radians. half_angle is the cone half angle in radians, length is how far the
    cone reaches out along its axis from the capture point, and capture_radius how close the
    vehicle has to get to the capture point to count as docked.
    """

    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0
    half_angle: float = math.radians(20)
    length: float = 10.0
    capture_radius: float = 0.5

    def __post_init__(self):
        if not 0 < self.half_angle < math.pi / 2:
            raise ValueError("half_angle must be between 0 and 90 degrees")
        if self.length <= 0:
            raise ValueError("length must be positive")
        if not 0 < self.capture_radius < self.length:
            raise ValueError("capture_radius must be positive and less than length")

    def to_dock_frame(self, x, y):
        """Position relative to the dock, in the dock frame.

        Returns (along, lateral). along is positive on the approach side and
        negative once the vehicle has gone past the capture point. lateral is
        positive to the left of the entry direction.
        """
        dx = x - self.x
        dy = y - self.y
        c = math.cos(self.heading)
        s = math.sin(self.heading)
        along = -(dx * c + dy * s)
        lateral = -dx * s + dy * c
        return along, lateral

    def from_dock_frame(self, along, lateral):
        """Inverse of to_dock_frame."""
        c = math.cos(self.heading)
        s = math.sin(self.heading)
        x = self.x - along * c - lateral * s
        y = self.y - along * s + lateral * c
        return x, y


def inside_cone(dock, x, y):
    """True if (x, y) is inside the dock's capture cone, edges included."""
    along, lateral = dock.to_dock_frame(x, y)
    if along <= 0:
        return False
    if along > dock.length:
        return False
    return abs(lateral) <= along * math.tan(dock.half_angle)


def cone_outline(dock):
    """Corners of the cone as a list of (x, y), for plotting."""
    half_width = dock.length * math.tan(dock.half_angle)
    return [
        (dock.x, dock.y),
        dock.from_dock_frame(dock.length, half_width),
        dock.from_dock_frame(dock.length, -half_width),
        (dock.x, dock.y),
    ]
