"""PNG plot of an approach (needs matplotlib)."""

import math

from .cone import cone_outline


class PlotError(Exception):
    pass


def save(path, dock, runs):
    """Plot one or more approaches to the same dock.

    runs is a list of (label, Result). The top panel is the top view with the
    cone, the bottom panel the lateral offset from the dock axis against the
    distance still to go along the axis.
    """
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise PlotError("--plot needs matplotlib: pip install 'dockscope[plot]'") from exc

    fig, (top, offset) = plt.subplots(2, 1, figsize=(8, 9))

    outline = cone_outline(dock)
    top.fill([p[0] for p in outline], [p[1] for p in outline], color="tab:green", alpha=0.15,
             label="capture cone")
    top.plot(dock.x, dock.y, marker="s", color="black", label="dock")
    circle = [(dock.x + dock.capture_radius * math.cos(a / 20 * math.pi),
               dock.y + dock.capture_radius * math.sin(a / 20 * math.pi)) for a in range(41)]
    top.plot([p[0] for p in circle], [p[1] for p in circle], color="black", linewidth=0.8,
             linestyle=":")
    arrow = 0.3 * dock.length
    top.annotate("", xy=(dock.x + arrow * math.cos(dock.heading), dock.y + arrow * math.sin(dock.heading)),
                 xytext=(dock.x, dock.y), arrowprops={"arrowstyle": "->", "color": "black"})

    colours = [f"C{i}" for i in range(10)]
    for i, (label, result) in enumerate(runs):
        colour = colours[i % len(colours)]
        xs = [r["x"] for r in result.track]
        ys = [r["y"] for r in result.track]
        name = f"{label}: {result.status}" if label else result.status
        top.plot(xs, ys, color=colour, label=name)
        top.plot(xs[0], ys[0], marker="o", color=colour, markersize=4)
        offset.plot([r["along"] for r in result.track], [r["lateral"] for r in result.track],
                    color=colour, label=name)

    top.set_aspect("equal", adjustable="datalim")
    top.set_xlabel("x (m)")
    top.set_ylabel("y (m)")
    top.grid(alpha=0.3)
    top.legend(loc="best", fontsize="small")
    top.set_title("docking approach, top view")

    edge = [0.0, dock.length]
    width = [0.0, dock.length * math.tan(dock.half_angle)]
    offset.plot(edge, width, color="tab:green", linestyle="--", label="cone edge")
    offset.plot(edge, [-w for w in width], color="tab:green", linestyle="--")
    offset.axvline(0, color="black", linewidth=0.8)
    offset.invert_xaxis()
    offset.set_xlabel("distance to dock along axis (m)")
    offset.set_ylabel("lateral offset (m)")
    offset.grid(alpha=0.3)
    offset.legend(loc="best", fontsize="small")

    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
