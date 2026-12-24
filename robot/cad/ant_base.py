"""Printed parts that every N10-driven 150 g robot needs: wheel hub with a D bore, stops round a box, stands under a gearmotor."""
from dataclasses import dataclass

import build123d as bd

from robot.cad.parts_lib import one, rod_x, span
from robot.cad.rounding import soften

OVER, FAR = 1.0, 200.0                              # overrun of a cutter; beyond any robot


@dataclass(frozen=True)
class DHub:
    """Wheel hub round the X axis, centred on X = 0: rim, web at the -X end with round windows, boss with a D bore (flat up)."""

    radius: float
    width: float
    shaft_r: float                                  # radius of the bore
    flat_z: float                                   # height of the shaft's flat over its axis
    rim: float = 1.4
    boss_r: float = 3.4
    web: float = 2.0
    windows: int = 5
    spoke: float = 1.2                              # least material round a window
    blend: float = 0.8

    def build(self):
        half, inner = self.width / 2, self.radius - self.rim
        web_x = -half + self.web
        body = rod_x(self.radius, -half, half) - rod_x(inner, web_x, half + OVER) + rod_x(self.boss_r, -half, half)
        body = soften(one(body), self.blend)
        window = rod_x((inner - self.boss_r) / 2 - self.spoke, -half - OVER, web_x + OVER, (inner + self.boss_r) / 2, 0)
        for k in range(self.windows):
            body -= bd.Rot(360 * k / self.windows, 0, 0) * window
        bore = rod_x(self.shaft_r, -half - OVER, half + OVER) & span(-FAR, FAR, -FAR, FAR, -FAR, self.flat_z)
        return one(body - bore)


@dataclass(frozen=True)
class Tray:
    """Stops round a box that lies on a foam pad, two on every long side and one on every short side, and two bars under it.
    Everything starts at z = `root`, inside the floor."""

    gap: float                                      # box to stop
    wall: float
    run: float                                      # length of a stop
    bar: float                                      # width of the bars
    root: float = 0.0
    touch: float = 0.05                             # box to bar

    def at(self, x, y, size_x, size_y, box_z0, top):
        hx, hy, t, half = size_x / 2 + self.gap, size_y / 2 + self.gap, self.wall, self.run / 2
        ring = span(x - hx - t, x + hx + t, y - hy - t, y + hy + t, self.root, top) - span(x - hx, x + hx, y - hy, y + hy, self.root, FAR)
        keep, bars = span(x - FAR, x + FAR, y - half, y + half, self.root, top), None
        for cx in (x - hx / 2, x + hx / 2):
            keep += span(cx - half, cx + half, y - FAR, y + FAR, self.root, top)
            bar = span(cx - self.bar / 2, cx + self.bar / 2, y - hy / 2, y + hy / 2, self.root, box_z0 - self.touch)
            bars = bar if bars is None else bars + bar
        return (ring & keep) + bars


@dataclass(frozen=True)
class Stands:
    """Notched stands under a gearmotor that lies along X on the axis (y = 0, z = `axis_z`)."""

    width: float                                    # of the gearmotor, along Y
    height: float
    axis_z: float
    gap: float
    wall: float                                     # beside the gearmotor
    thick: float                                    # of a stand, along X
    lip: float                                      # how far the sides reach past the axis
    root: float = 0.0

    def at(self, xs, x0, x1):
        """Stands that start at every x of `xs`; the gearmotor's room reaches from x0 to x1."""
        hw, out = self.width / 2 + self.gap, None
        for x in xs:
            s = span(x, x + self.thick, -hw - self.wall, hw + self.wall, self.root, self.axis_z + self.lip)
            out = s if out is None else out + s
        return out - span(x0, x1, -hw, hw, self.axis_z - self.height / 2 - self.gap, FAR)
