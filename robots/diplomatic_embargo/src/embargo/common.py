"""Solids shared by both builds of Diplomatic Embargo. Every function takes the build's params module `P`."""
from __future__ import annotations

import math

import build123d as bd
from robot.cad.chassis import Chassis, Clamp, Cradle, Lid, MotorSeat, Plan, Rails, Shell, Stop
from robot.cad.parts_lib import both, rod_x, side_profile as slab_x, span as box  # noqa: F401
from robot.shapes import pair

BIG = 200.0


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


def one(shape):
    s = shape.solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}")
    return s[0]


def wells(P):
    """Both wheel wells of the right side, open above and below, the rear one open to the back."""
    web = P.PARTITION / 2
    front = pocket(P, P.WELL_IN, P.WELL_OUT, P.PARTITION_Y + web, P.WELL_YF, -BIG, BIG)
    rear = pocket(P, P.WELL_IN, P.WELL_OUT, -BIG, P.PARTITION_Y - web, -BIG, BIG)
    return front + rear


def lid_plan(P):
    """The lid's outline: plate plus a tab over each axle slot."""
    h = P.TAB_W / 2
    steps = [p for y in (P.WHEEL_YR, P.WHEEL_YF) for p in ((P.LID_X, y - h), (P.WELL_IN, y - h), (P.WELL_IN, y + h), (P.LID_X, y + h))]
    return Plan(tuple((x, y, 0.0) for x, y in ((P.LID_X, P.LID_YR), *steps, (P.LID_X, P.LID_YF))))


def _motor_seat(P, name, y):
    """Two saddles under an upright gearmotor, their ends just in the bay's end wall, and a post behind its solder tabs."""
    half, gap = P.RIB / 2, P.LID_GAP / 2
    ribs = tuple((P.MOTOR_X + dx - half, P.MOTOR_X + dx + half) for dx in P.MOTOR_RIB_X)
    stop = Stop(-1, P.MOTOR_HALF_Y + P.MOTOR_GAP, P.RIB, P.STOP_H - gap, P.MOT.tail + P.MOTOR_TAIL + P.LID_GAP)
    return MotorSeat(name, P.MOT, P.MOTOR_X, y, 0.0, ribs, P.SNUG, P.MOTOR_GAP, slip=P.LID_GAP, stop=stop,
                     slot_gap=P.AXLE_SLOT / 2 - P.MOT.collar_r, grip=-gap, under=gap, way=P.MOTOR_GAP)


def chassis(P, posts=()):
    """The middle bay and its lid: four motors, the pack in a walled pocket on two rails, the radio over it.
    The wheel pods, the nose and the rest of the outside are the build's own."""
    plan = Plan.rect(P.WELL_IN, P.BAY_YR - P.WALL, P.BAY_YF + P.WALL)
    floor = P.BOTTOM + P.SKIN
    battery = P.PACK.at(0, P.MID_Y, P.BAT_Z - P.BAT[2] / 2)
    rails = tuple((s * P.RAIL_X - P.RIB / 2, s * P.RAIL_X + P.RIB / 2) for s in (-1, 1))
    closed = 1 + P.RIB / P.BAT_WALL_Y              # the end walls run on past the corners, so that the pocket is one frame
    return Chassis(
        Shell(plan, P.WALL, P.BOTTOM, floor, P.TOP, tuple(posts), corner_r=0.0, notch_r=0.0),
        Lid(lid_plan(P), P.LID_Z, P.TOP, P.LID_GAP),
        motors=tuple(_motor_seat(P, name, y) for name, y in (("front motor", P.WHEEL_YF), ("rear motor", P.WHEEL_YR))),
        bays=(Rails("battery", battery, P.RIB, P.BAT_WALL_TOP - floor, P.SNUG, (closed, 1.0)),
              Cradle("battery", battery, rails, P.RIB / 2, -P.RAIL_GAP, P.SNUG, P.RAIL_GAP)),
        clamp=Clamp(0.0, P.RIB / 2, over=P.TONGUE_CLEAR),
        loose=(("radio", P.RADIO.at(0, P.MID_Y, P.ESC_Z - P.ESC_SIZE[2] / 2)), *P.PACK.leads("battery", battery)),
    )


def saddle_ends(P):
    """Cuts the saddles off flush with the motors on the side of the battery, away from the switch's screws."""
    inner = ((P.WHEEL_YF - P.MOTOR_HALF_Y, -1), (P.WHEEL_YR + P.MOTOR_HALF_Y, 1))
    return [half for y, s in inner for x in P.MOTOR_RIB_X
            for half in pair(box(P.MOTOR_X + x - P.RIB, P.MOTOR_X + x + P.RIB, min(y, y + s * P.RIB), max(y, y + s * P.RIB), P.BOTTOM + P.SKIN, -P.MOTOR_HALF_Z))]


def lead_gap(P):
    """Opening in the front wall of the battery pocket."""
    wall = P.MID_Y + P.BAT_WALL_Y
    return box(-P.PORT_GAP / 2, P.PORT_GAP / 2, wall - P.RIB, wall + P.RIB, P.RAIL_TOP, P.TOP)


def radio_ribs(P):
    """Ribs under the lid that box in the radio."""
    ribs = []
    root = P.LID_Z + P.SKIN / 2
    t = P.RIB
    ex, ey = P.ESC_SIZE[0] / 2 + P.SNUG, P.ESC_SIZE[1] / 2 + P.SNUG
    for sy in (-1, 1):
        ribs.append(box(-ex + 2 * t, ex - 2 * t, P.MID_Y + sy * ey, P.MID_Y + sy * (ey + t), P.ESC_Z, root))
    ribs.append(both(box(ex, ex + t, P.MID_Y - t, P.MID_Y + t, P.ESC_Z, root)))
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
