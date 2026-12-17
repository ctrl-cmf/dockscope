# dockscope

Small 2-D simulation of a follower vehicle driving into a docking station
through a cone-shaped capture region. It has a simple steering controller,
records the track, and plots the approach from a few starting positions.

I wanted a quick way to see from where a vehicle can still line up with a
dock before it gets there, without setting up a full simulator.

## Install

```
pip install .            # add ".[plot]" for the --plot option
```

Needs Python 3.10+. The simulation itself has no dependencies.

## Quick example

With no arguments the follower starts at (-15, 3) heading along +x, toward a
dock at the origin:

```
$ dockscope
docked after 30.8 s, 0.50 m from the dock, lateral offset +0.02 m, heading error -2.1 deg
```

Three starts, with a plot:

```
$ dockscope --start -15 0 --start -18 5 --start -8 6 --heading 0 --heading -10 --heading -90 --plot examples/approach.png
start 1 (-15, 0): docked after 29.9 s, 0.50 m from the dock, lateral offset +0.00 m, heading error +0.0 deg
start 2 (-18, 5): docked after 37.2 s, 0.50 m from the dock, lateral offset +0.01 m, heading error -1.6 deg
start 3 (-8, 6): missed after 22.0 s, 0.50 m from the dock, lateral offset +0.22 m, heading error -25.9 deg
```

![Three approaches, one of them missed](examples/approach.png)

The third start is close to the dock and off to the side, so it reaches the
capture radius before it has turned onto the dock axis. It ends up 0.22 m off
the axis at 0.50 m from the dock, which is outside the 20 degree cone, so it
counts as missed.

The exit code is 0 if every run docked and 1 otherwise. `--csv track.csv`
writes the track (time, position, heading, speed, position in the dock frame
and the commands).

From Python:

```python
from dockscope import Dock, simulate
from dockscope.vehicle import Follower

dock = Dock(half_angle=0.35, length=10, capture_radius=0.5)
result = simulate(dock, Follower(-15, 3, 0))
print(result.status, result.time)
```

## How it works

**Dock and cone.** The dock heading is the direction the vehicle travels when
it goes straight in, so the cone opens on the side the vehicle comes from. A
point is inside the cone if it is on the approach side, no further out than
the cone length along the axis, and within the half angle. The defaults are a
20 degree half angle, 10 m length and a 0.5 m capture radius. They are
round numbers to start from, not measurements of a real dock.

**Follower.** A unicycle model: it moves along its heading and turns at a
limited yaw rate, with limits on speed and acceleration (1.0 m/s, 0.3 m/s^2
and 20 deg/s by default).

**Controller.** It aims at a point on the dock axis that is `--lookahead`
metres further out than the vehicle itself, or at the capture point once the
vehicle is closer than that. Far out this brings the vehicle onto the axis,
close in it drives straight at the dock. The heading command is proportional
to the heading error. Speed is the approach speed, reduced in proportion to
the distance once the vehicle is within 3 m of the dock.

**Outcome.** The run ends as

- `docked` when the vehicle is within the capture radius and inside the cone,
- `missed` when it gets within the capture radius outside the cone, or
  crosses the plane through the dock without being captured,
- `timeout` when neither happens before `--max-time`.

## Limitations

- 2-D and horizontal only. Depth is not simulated.
- The dock is fixed. A moving dock or leader vehicle is not supported.
- No currents, drag, added mass or thruster dynamics. The vehicle follows the
  speed and yaw rate commands within its limits.
- The vehicle is a point, so its size and the shape of a real funnel or latch
  are not modelled.
- The controller only uses the true position and heading. There is no sensor
  noise, and no check of the heading at capture beyond what the cone gives.
- Only tested in simulation.

## Tests

```
pip install -e ".[test]"
pytest
```

## License

MIT
