"""Turn Mutant's coupled shuffle drive through a full camshaft revolution and measure what the one-joint-at-a-time
sweeps cannot see: `python3 robots/mutant/gait_check.py` (exit code 1 when anything touches).

Every pose moves cam, foot and gears together. All parts are extruded along x, so the check is exact in the (y, z) plane.
"""

from __future__ import annotations

import math
import sys

from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import make_spec as m

STEPS = 240
NEED = 0.15                   # least running clearance, mm


def section(shape):
    """(y, z) section of a shape whose features all run along x."""
    kind = shape["type"]
    if kind == "union":
        return unary_union([section(s) for s in shape["items"]])
    if kind == "subtract":
        return section(shape["base"]).difference(unary_union([section(s) for s in shape["cut"]]))
    assert kind == "place", kind
    q, (_, y, z) = shape["shape"], shape["at"]
    if q["type"] == "cylinder":
        return Point(y, z).buffer(q["radius"], 64)
    if q["type"] == "box":
        _, b, c = q["size"]
        return box(y - b / 2, z - c / 2, y + b / 2, z + c / 2)
    if q["type"] == "prism":
        return affinity.translate(Polygon(q["points"]), y, z)
    raise ValueError(q["type"])


def spun(poly, deg, centre):
    return affinity.translate(affinity.rotate(poly, deg, origin=(0, 0)), *centre)


def feet():
    foot = unary_union([section(m.foot_shape()), section(m.pad_shape(1)), section(m.pad_shape(-1))])
    rod = Point(m.AXLE_Y, m.GUIDE).buffer(m.ROD_R, 64)
    cam = Point(m.THROW, 0).buffer(m.CAM_R, 64)
    w0, w1 = m.AXLE_Y - m.FOOT_REACH, m.AXLE_Y + m.FOOT_REACH
    floor = [box(-m.LENGTH, m.BOTTOM, w0, m.FLOOR_IN), box(w1, m.BOTTOM, 0, m.FLOOR_IN)]
    lid = [box(-m.LENGTH, m.DECK, m.WIN_Y[0], m.TOP), box(m.WIN_Y[1], m.DECK, 0, m.TOP)]
    still = {"guide rod": rod, "floor window": unary_union(floor), "lid window": unary_union(lid)}
    gap = {k: math.inf for k in (*still, "cam journal")}
    sole = []
    for i in range(STEPS):
        ph = 360.0 * i / STEPS
        centre, tilt = m.foot_pose(ph)
        body = spun(foot, tilt, centre)
        for k, other in still.items():
            gap[k] = min(gap[k], body.distance(other) if not body.intersects(other) else -1.0)
        c = spun(cam, ph, (m.AXLE_Y, 0.0))
        gap["cam journal"] = min(gap["cam journal"], body.distance(c) if not body.intersects(c) else -1.0)
        low = min(body.exterior.coords, key=lambda p: p[1])
        sole.append((ph, low[1], tilt, centre[0] - m.FOOT_R * math.sin(math.radians(-tilt))))
    return gap, sole


def gears():
    mesh = math.degrees(math.atan2(m.MOTOR_Z, m.MOTOR_Y - m.AXLE_Y))
    wheel = Polygon(m.gear(m.Z_CAM, 1, m.d_bore(1, 1), mesh)["base"]["points"])
    pinion = Polygon(m.gear(m.Z_PINION, 1, m.d_bore(1, 1), mesh + 180 + 180 / m.Z_PINION)["base"]["points"])
    least = math.inf
    for i in range(STEPS):               # one wheel pitch covers every mesh position
        turn = 360.0 / m.Z_CAM * i / STEPS
        a = spun(wheel, turn, (m.AXLE_Y, 0.0))
        b = spun(pinion, -turn * m.Z_CAM / m.Z_PINION, (m.MOTOR_Y, m.MOTOR_Z))
        least = min(least, -math.sqrt(a.intersection(b).area) if a.intersects(b) else a.distance(b))
    return least


def main():
    gap, sole = feet()
    need = {k: NEED for k in gap}
    gap["gear teeth"], need["gear teeth"] = gears(), 0.02
    for k, v in gap.items():
        print(f"{'ok  ' if v >= need[k] else 'FAIL'} {k}: least gap {v:.2f} mm (need {need[k]:.2f})")
    third = STEPS // 3                    # the three feet are 120 degrees apart: the lowest one carries the robot
    ground = [min(sole[(i + k * third) % STEPS][1] for k in range(3)) for i in range(STEPS)]
    print(f"foot lift {max(s[1] for s in sole) - min(s[1] for s in sole):.2f} mm, foot tilt +-{max(abs(s[2]) for s in sole):.1f} deg")
    print(f"ride height changes by {max(ground) - min(ground):.2f} mm; body floor clears the ground by {m.BOTTOM - m.PLATE_T - m.SKIRT_T - max(ground):.1f} mm at least")
    return int(any(v < need[k] for k, v in gap.items()))


if __name__ == "__main__":
    sys.exit(main())
