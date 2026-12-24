"""Small shape helpers shared by the Thwack Attack parts."""

from __future__ import annotations

import math
from functools import partial


from robot.shapes import one, slab_x, solid_box as span, solid_rod_x as rod_x, solid_rod_z as rod_z  # noqa: F401

solid = partial(one, clean="last")


PRESSURE_ANGLE = 20.0
ADDENDUM, DEDENDUM, BACKLASH = 0.8, 1.0, 0.18      # in modules; backlash in mm at the pitch circle
FAN_STEPS = 12
ROOT_BLEND = 1.2
PROBE_R = 0.05       # mm, two points this close are one


def gear_x(x0, x1, y, z, teeth, m, phase_deg, bore=0.0, sector=None, root_r=None, blank=None):
    """Straight-flank spur gear about a +x axis at (y, z). `phase_deg` is the direction of one tooth in the y-z plane;
    `sector` = (a0, a1) keeps only the teeth between those directions, on a disc of `root_r`; `blank` = (x0, x1) is where that
    sector also carries a toothless rim."""
    rp = m * teeth / 2
    ra, rf = rp + ADDENDUM * m, rp - DEDENDUM * m
    half = math.pi / (2 * teeth) - BACKLASH / (2 * rp)
    slope = math.tan(math.radians(PRESSURE_ANGLE))
    at = lambda r, a: (y + r * math.cos(a), z + r * math.sin(a))  # noqa: E731
    w = lambda r: (rp * half - (r - rp) * slope) / r  # half tooth angle at radius r  # noqa: E731
    pts = []
    for k in range(teeth):
        a = math.radians(phase_deg) + 2 * math.pi * k / teeth
        pts += [at(rf, a - w(rf)), at(ra, a - w(ra)), at(ra, a + w(ra)), at(rf, a + w(rf))]
    g = slab_x(pts, x0, x1)
    if sector:
        a0, a1 = (math.radians(v) for v in sector)
        fan = [(y, z)] + [at(2 * ra, a0 + (a1 - a0) * i / FAN_STEPS) for i in range(FAN_STEPS + 1)]
        g = g & slab_x(fan, x0, x1)
        # rim under the teeth and the disc it grows from, their two inside corners rounded in plan
        b0 = blank[0] if blank else x0
        rim = solid((rod_x(rf + PROBE_R * 2, b0, x1, y, z) & slab_x(fan, b0, x1)) + rod_x(root_r, b0, x1, y, z))
        ends = [at(root_r, a) for a in (a0, a1)]
        rim = rim.fillet(ROOT_BLEND, [e for e in rim.edges() if min(math.dist((e.center().Y, e.center().Z), q) for q in ends) < PROBE_R])
        g = g + rim
    if bore:
        g = g - rod_x(bore, x0 - 1, x1 + 1, y, z)
    return solid(g)




def floor_round(tool, radius):
    """An x-extruded cutter with its inner (+x) end rounded, so the pocket floor meets the walls in a blend."""
    end = tool.bounding_box().max.X
    edges = [e for e in tool.edges() if min(v.X for v in e.vertices()) > end - PROBE_R]
    try:
        return tool.fillet(radius, edges)
    except ValueError:
        return tool
