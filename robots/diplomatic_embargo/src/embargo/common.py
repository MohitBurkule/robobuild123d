"""Solids shared by both builds of Diplomatic Embargo. Every function takes the build's params module `P`."""
from __future__ import annotations

import math

import build123d as bd

BIG = 200.0


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def slab_x(points, x0, x1):
    """Outline in the side view (y, z) extruded from x0 to x1."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def pocket(P, x0, x1, y0, y1, z0, z1):
    """Box whose upright edges are rounded, to cut pockets without sharp corners."""
    b = box(x0, x1, y0, y1, z0, z1)
    return bd.fillet(b.edges().filter_by(bd.Axis.Z), P.ROUND)


def switch_mount(P, body):
    """Two flared pads for the switch ears, the lever slot between them and a finger recess round it."""
    top = P.BOTTOM + P.SKIN
    px, py, h = P.SW_PAD
    grow = 2 * h * math.tan(math.radians(P.SW_PAD_FLARE))
    for s in (-1, 1):
        pad = bd.extrude(bd.Rectangle(px + grow, py + grow), h, taper=P.SW_PAD_FLARE)
        body += bd.Pos(P.SW_X, P.MID_Y + s * P.SW_HOLE, top) * pad
    sy, sx = (v / 2 for v in P.SW_SLOT)
    body -= pocket(P, P.SW_X - sx, P.SW_X + sx, P.MID_Y - sy, P.MID_Y + sy, -BIG, top + h + P.SNUG)
    mx, my, deep = P.SW_RECESS
    mouth = bd.RectangleRounded(2 * (sx + mx), 2 * (sy + my), P.ROUND + mx)
    return body - bd.Pos(P.SW_X, P.MID_Y, P.BOTTOM) * bd.extrude(mouth, deep, taper=P.SW_PAD_FLARE)


def both(solid):
    return solid + bd.mirror(solid, about=bd.Plane.YZ)


def one(shape):
    s = shape.solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}")
    return s[0]


def axle_slot(P, y):
    """Slot the gearbox boss and axle drop into from above."""
    r = P.AXLE_SLOT / 2
    return box(P.BAY_X - 1, P.WELL_IN + 1, y - r, y + r, 0, P.TOP + 1) + rod_x(r, P.BAY_X - 1, P.WELL_IN + 1, y)


def wells(P):
    """Both wheel wells of the right side, open above and below, the rear one open to the back."""
    web = P.PARTITION / 2
    front = pocket(P, P.WELL_IN, P.WELL_OUT, P.PARTITION_Y + web, P.WELL_YF, -BIG, BIG)
    rear = pocket(P, P.WELL_IN, P.WELL_OUT, -BIG, P.PARTITION_Y - web, -BIG, BIG)
    return front + rear


def lid_seat(P, gap=0.0):
    """The lid's outline: plate plus a tab over each axle slot (gap < 0 gives the lid itself)."""
    s = box(-P.LID_X - gap, P.LID_X + gap, P.LID_YR - gap, P.LID_YF + gap, P.LID_Z, P.TOP)
    for y in (P.WHEEL_YF, P.WHEEL_YR):
        h = P.TAB_W / 2 + gap
        s += both(box(P.BAY_X, P.WELL_IN, max(y - h, P.LID_YR - gap), min(y + h, P.LID_YF + gap), P.LID_Z, P.TOP))
    return s


def tub_ribs(P):
    """Ribs on the belly: motor cradles and end stops, battery walls and rails, screw posts."""
    base = P.BOTTOM + P.SKIN / 2
    t = P.RIB
    under = -P.MOTOR_HALF_Z - P.LID_GAP / 2
    ribs = []
    for y, y0, y1 in ((P.WHEEL_YF, P.WHEEL_YF - P.MOTOR_HALF_Y, P.BAY_YF + t), (P.WHEEL_YR, P.BAY_YR - t, P.WHEEL_YR + P.MOTOR_HALF_Y)):
        for dx in P.MOTOR_RIB_X:
            x = P.MOTOR_X + dx
            ribs.append(both(box(x - t / 2, x + t / 2, y0, y1, base, under)))
        x = P.MOTOR_X - P.MOTOR_TAIL - P.LID_GAP
        ribs.append(both(box(x - t, x, y0, y1, base, under + P.STOP_H)))
    # where the bay is wider than the motors: walls that close their pockets along y
    for y0, y1 in getattr(P, "MOTOR_WALLS", ()):
        ribs.append(both(box(P.MOTOR_X - P.MOTOR_TAIL - P.LID_GAP - t, P.BAY_X + t / 2, y0, y1, base, P.BAT_WALL_TOP)))
    # battery: walls on four sides, two rails under it
    wx, wy = P.BAT_WALL_X, P.BAT_WALL_Y
    frame = box(-wx - t, wx + t, P.MID_Y - wy - t, P.MID_Y + wy + t, base, P.BAT_WALL_TOP)
    frame -= box(-wx, wx, P.MID_Y - wy, P.MID_Y + wy, base - 1, P.BAT_WALL_TOP + 1)
    frame -= box(-P.PORT_GAP / 2, P.PORT_GAP / 2, P.MID_Y, P.MID_Y + BIG, P.RAIL_TOP, BIG)
    ribs.append(frame)
    ribs.append(both(box(P.RAIL_X - t / 2, P.RAIL_X + t / 2, P.MID_Y - wy - t / 2, P.MID_Y + wy + t / 2, base, P.RAIL_TOP)))
    for x, y in P.POSTS:
        h = P.LID_Z - base
        ribs.append(bd.Pos(x, y, base + h / 2) * bd.Cylinder(P.POST_R, h))
    return ribs


def lid_ribs(P):
    """Under the lid: tongues that close the axle slots, ribs that hold the motors and the radio down."""
    ribs = []
    root = P.LID_Z + P.SKIN / 2
    t = P.RIB
    down = P.MOTOR_HALF_Z + P.LID_GAP / 2
    for y in (P.WHEEL_YF, P.WHEEL_YR):
        w = P.AXLE_SLOT / 2 - P.LID_GAP
        ribs.append(both(box(P.BAY_X + P.LID_GAP, P.WELL_IN, y - w, y + w, P.BOSS_D / 2 + P.TONGUE_CLEAR, root)))
        for dx in P.MOTOR_RIB_X:
            x, h = P.MOTOR_X + dx, P.MOTOR_HALF_Y - P.LID_GAP
            ribs.append(both(box(x - t / 2, x + t / 2, y - h, y + h, down, root)))
    ex, ey = P.ESC_SIZE[0] / 2 + P.SNUG, P.ESC_SIZE[1] / 2 + P.SNUG
    low = P.ESC_Z
    for sy in (-1, 1):
        ribs.append(box(-ex + 2 * t, ex - 2 * t, P.MID_Y + sy * ey, P.MID_Y + sy * (ey + t), low, root))
    ribs.append(both(box(ex, ex + t, P.MID_Y - t, P.MID_Y + t, low, root)))
    return ribs


# wheels: axle along x, centred
def tyre(P):
    h = P.WHEEL_W / 2
    ring = rod_x(P.WHEEL_R, -h, h) - rod_x(P.HUB_R, -h - 1, h + 1)
    return one(bd.fillet([e for e in ring.edges().filter_by(bd.GeomType.CIRCLE) if e.radius > P.HUB_R + 1], P.EDGE_R / 2))


def wheel_hub(P):
    h = P.WHEEL_W / 2
    r = P.SHAFT_D / 2
    bore = rod_x(r, -h - 1, h + 1) & box(-BIG, BIG, -BIG, BIG, -BIG, r - P.SHAFT_FLAT)
    return one(rod_x(P.HUB_R, -h, h) - bore)
