"""Command line interface."""

import argparse
import csv
import math
import sys

from . import __version__
from .cone import Dock
from .sim import simulate
from .vehicle import Controller, Follower, Limits

TRACK_COLUMNS = ["time", "x", "y", "heading", "speed", "along", "lateral", "speed_cmd",
                 "yaw_rate_cmd"]


def _parser():
    p = argparse.ArgumentParser(
        prog="dockscope",
        description="Simulate a follower vehicle docking into a cone-shaped capture region.",
    )
    p.add_argument("--start", nargs=2, type=float, action="append", metavar=("X", "Y"),
                   help="follower start position in metres; repeat to plot several approaches")
    p.add_argument("--heading", type=float, action="append", metavar="DEG",
                   help="follower start heading in degrees, one per --start (default 0)")
    p.add_argument("--dock", nargs=2, type=float, default=[0.0, 0.0], metavar=("X", "Y"),
                   help="dock capture point (default 0 0)")
    p.add_argument("--dock-heading", type=float, default=0.0, metavar="DEG",
                   help="direction the vehicle travels when entering, degrees (default 0)")
    p.add_argument("--half-angle", type=float, default=20.0, metavar="DEG",
                   help="cone half angle in degrees (default 20)")
    p.add_argument("--cone-length", type=float, default=10.0, metavar="M",
                   help="cone length along its axis in metres (default 10)")
    p.add_argument("--capture-radius", type=float, default=0.5, metavar="M",
                   help="distance from the capture point that counts as docked (default 0.5)")
    p.add_argument("--approach-speed", type=float, default=0.6, metavar="MPS",
                   help="speed far from the dock in m/s (default 0.6)")
    p.add_argument("--lookahead", type=float, default=4.0, metavar="M",
                   help="how far ahead on the dock axis the controller aims (default 4)")
    p.add_argument("--max-speed", type=float, default=1.0, metavar="MPS")
    p.add_argument("--max-yaw-rate", type=float, default=20.0, metavar="DEG",
                   help="maximum turn rate in degrees per second (default 20)")
    p.add_argument("--dt", type=float, default=0.05, metavar="S", help="time step (default 0.05)")
    p.add_argument("--max-time", type=float, default=300.0, metavar="S",
                   help="give up after this many seconds (default 300)")
    p.add_argument("--plot", metavar="PNG", help="save a plot of the approach")
    p.add_argument("--csv", metavar="FILE",
                   help="save the track; with several starts a run column is added")
    p.add_argument("--version", action="version", version=f"dockscope {__version__}")
    return p


def _starts(args):
    starts = args.start or [[-15.0, 3.0]]
    headings = args.heading or []
    if headings and len(headings) != len(starts):
        raise ValueError("give one --heading per --start, or none")
    if not headings:
        headings = [0.0] * len(starts)
    return [(x, y, math.radians(h)) for (x, y), h in zip(starts, headings)]


def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        dock = Dock(
            x=args.dock[0],
            y=args.dock[1],
            heading=math.radians(args.dock_heading),
            half_angle=math.radians(args.half_angle),
            length=args.cone_length,
            capture_radius=args.capture_radius,
        )
        controller = Controller(lookahead=args.lookahead, approach_speed=args.approach_speed)
        limits = Limits(max_speed=args.max_speed, max_yaw_rate=math.radians(args.max_yaw_rate))
        starts = _starts(args)
    except ValueError as exc:
        print(f"dockscope: {exc}", file=sys.stderr)
        return 2

    runs = []
    for i, (x, y, heading) in enumerate(starts, 1):
        try:
            result = simulate(dock, Follower(x, y, heading), controller, limits,
                              dt=args.dt, max_time=args.max_time)
        except ValueError as exc:
            print(f"dockscope: {exc}", file=sys.stderr)
            return 2
        label = f"start {i} ({x:g}, {y:g})"
        runs.append((label, result))
        prefix = f"{label}: " if len(starts) > 1 else ""
        print(f"{prefix}{result.status} after {result.time:.1f} s, "
              f"{result.distance:.2f} m from the dock, "
              f"lateral offset {result.lateral:+.2f} m, "
              f"heading error {math.degrees(result.heading_error):+.1f} deg")

    if args.csv:
        try:
            with open(args.csv, "w", newline="") as f:
                w = csv.writer(f)
                multi = len(runs) > 1
                w.writerow((["run"] if multi else []) + TRACK_COLUMNS)
                for i, (_, result) in enumerate(runs, 1):
                    for row in result.track:
                        values = [f"{row[c]:.4f}" for c in TRACK_COLUMNS]
                        w.writerow(([i] if multi else []) + values)
        except OSError as exc:
            print(f"dockscope: {exc}", file=sys.stderr)
            return 2

    if args.plot:
        from .plot import PlotError, save

        try:
            save(args.plot, dock, runs)
        except (PlotError, OSError) as exc:
            print(f"dockscope: {exc}", file=sys.stderr)
            return 2

    return 0 if all(r.docked for _, r in runs) else 1
