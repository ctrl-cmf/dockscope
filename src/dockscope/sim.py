"""Run one docking approach and record what happened."""

import math
from dataclasses import dataclass, field

from .cone import inside_cone, wrap_angle
from .vehicle import Controller, Follower, Limits


@dataclass
class Result:
    """Outcome of an approach.

    status is one of:
      docked   inside the cone and within the capture radius
      missed   crossed the dock plane or came within the capture radius
               outside the cone
      timeout  neither happened before max_time
    """

    status: str
    time: float
    distance: float
    lateral: float
    heading_error: float
    track: list = field(default_factory=list)

    @property
    def docked(self):
        return self.status == "docked"


def simulate(dock, follower, controller=None, limits=None, dt=0.05, max_time=300.0):
    """Simulate the follower approaching the dock.

    follower is copied, so the caller's object is not changed. Each track row
    is a dict with time, x, y, heading, speed, along, lateral, speed_cmd and
    yaw_rate_cmd.
    """
    if dt <= 0 or max_time <= 0:
        raise ValueError("dt and max_time must be positive")
    controller = controller or Controller()
    limits = limits or Limits()
    f = Follower(follower.x, follower.y, follower.heading, follower.speed)
    track = []
    t = 0.0
    prev_along = None
    status = "timeout"

    while True:
        along, lateral = dock.to_dock_frame(f.x, f.y)
        distance = math.hypot(along, lateral)
        speed_cmd, yaw_cmd = controller.command(dock, f)
        track.append({
            "time": t,
            "x": f.x,
            "y": f.y,
            "heading": f.heading,
            "speed": f.speed,
            "along": along,
            "lateral": lateral,
            "speed_cmd": speed_cmd,
            "yaw_rate_cmd": yaw_cmd,
        })

        in_cone = inside_cone(dock, f.x, f.y)
        if distance <= dock.capture_radius:
            status = "docked" if in_cone else "missed"
            break
        if along <= 0 and (prev_along is None or prev_along > 0):
            # On or past the plane through the dock, and not captured.
            status = "missed"
            break
        if t >= max_time:
            break

        prev_along = along
        f.step(speed_cmd, yaw_cmd, dt, limits)
        t += dt


    along, lateral = dock.to_dock_frame(f.x, f.y)
    return Result(
        status=status,
        time=t,
        distance=math.hypot(along, lateral),
        lateral=lateral,
        heading_error=wrap_angle(f.heading - dock.heading),
        track=track,
    )
