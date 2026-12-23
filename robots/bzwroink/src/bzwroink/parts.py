"""Solids of Bzwroink, every dimension from params."""
from __future__ import annotations

import build123d as bd

from . import params as P
from .fasteners import screws
from .screws import cut_holes

BIG = 200.0


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def slab_x(points, x):
    """Side outline (y, z) extruded over the half width x to both sides."""
    return bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x, both=True)


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def both(solid):
    return solid + bd.mirror(solid, about=bd.Plane.YZ)


def one(shape):
    s = shape.solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)}: {[round(x.volume, 2) for x in s]}")
    return s[0]


# ---------------------------------------------------------------- body
def ramp_outline(y0, y1, z0, depth):
    """Side view under the ramp plane between y0 and y1, down to z0."""
    return [(y0, z0), (y0, P.ramp_z(y0, depth)), (y1, P.ramp_z(y1, depth)), (y1, z0)]


def shell(gap=0.0):
    """Outside of the body (gap 0) or its cavity (gap 1): hull between the wheels plus the wide ramp ahead of them."""
    w, s = gap * P.WALL, gap * P.SKIN
    low = P.BELLY_Z - gap
    y1 = P.NOSE_Y0 if gap else P.NOSE_Y1
    depth = P.PLATE_T + s
    knee = P.RAMP_Y0 - (depth * P.STEP - s) / P.SLOPE      # where deck and ramp planes meet; the sheet's end stands proud there [photo]
    hull = slab_x([(P.REAR_Y + w, low), (P.REAR_Y + w, P.TOP - s), (knee, P.TOP - s), (y1, P.ramp_z(y1, depth)),
                   (y1, low)], P.BODY_X - w)
    roll = [e for e in hull.edges().filter_by(bd.Axis.X) if e.center().Y < P.REAR_Y + w + P.RIB and e.center().Z > 0]
    hull = bd.fillet(roll, P.ROLL_R - w)
    s = hull + slab_x(ramp_outline(P.JOG_Y + w, y1, low, depth), P.RAMP_X - w)
    upright = [e for e in s.edges().filter_by(bd.Axis.Z) if (abs(abs(e.center().X) - P.BODY_X + w) < P.SNUG and abs(e.center().Y - P.JOG_Y - w) < P.SNUG)
               or (gap and P.RAMP_X - abs(e.center().X) - w < P.SNUG)]
    return bd.fillet(upright, P.ROUND)


def motor_ribs():
    """Cell walls either side of every motor and the stops between the two cans of a pair."""
    out = []
    near, far = P.STOP_Y
    end = P.MOTOR_X - P.MOTOR_CAN
    for y in (-P.AXLE_Y, P.AXLE_Y):
        for side in (-1, 1):
            face = y + side * (P.CELL_Y1 - P.AXLE_Y)
            out.append(both(box(end + P.MOTOR_OPEN, P.BODY_X, face, face + side * P.RIB, P.RIB_LOW, P.TOP)))
            out.append(box(P.SNUG - end, end - P.SNUG, y + side * near, y + side * far, 0, P.TOP))
    return out


def battery_ribs():
    """Hold-down ribs over the pack; the block of the side screw closes its right end, the switch body its left one."""
    hy = P.BAT[1] / 2
    hold = P.BAT_Z + P.BAT[2] / 2 + P.SNUG
    return [box(P.BAT_X + x - P.RIB / 2, P.BAT_X + x + P.RIB / 2, -hy, hy, hold, P.TOP) for x in (-P.BAT_HOLD_X, P.BAT_HOLD_X)]


def radio_ribs():
    """Fence round the radio and two ribs that hold it down, all from the underside of the ramp."""
    hx, hy = P.ESC_SIZE[0] / 2 + P.SNUG, P.ESC_SIZE[1] / 2 + P.SNUG
    low, over = P.ESC_Z - P.ESC_LAP, P.ESC_Z + P.ESC_SIZE[2] / 2 + P.SNUG
    x0, x1, y1 = hx - P.ESC_HOLD_L, hx + P.RIB, P.ESC_Y + hy
    side = box(hx, x1, P.ESC_Y - P.ESC_OPEN, y1, low, P.TOP)
    front = box(x0, x1, y1, y1 + P.RIB, low, P.TOP)
    down = box(x0, x1, P.ESC_Y, P.ESC_Y + P.RIB, over, P.TOP)
    return [both(side), both(front), both(down)]


def bosses():
    """Blocks round the inserts. Each runs into the walls beside it, so no sharp inside corner sits near a screw."""
    m, low, top = P.BOSS_M, P.BELLY_Z, P.TOP
    (x0, y0), (x1, y1) = P.POST_REAR, P.POST_FRONT
    out = [both(box(x0 - m, P.BODY_X, P.REAR_Y, y0 + m, low, top)), both(box(x1 - m, P.RAMP_X, P.JOG_Y, y1 + m, low, top)),
           box(P.BAT_X + P.BAT[0] / 2 + P.SNUG, P.BODY_X, -P.CELL_Y, P.CELL_Y, low, top)]
    (x0, y0), (x1, y1) = P.PLATE_UPPER, P.PLATE_LOWER
    out.append(both(box(x0 - m, P.BODY_X, P.AXLE_Y, y0 + m, P.RIB_LOW, top)))
    out.append(both(box(x1 - m, x1 + m, y1 - P.BOSS_BACK, y1 + m, low, top)))
    y = P.CELL_Y
    out.append(box(-P.BODY_X, P.SW_X + m, -y, y, P.ROOF_Z - P.SW_PAD, top))
    return out


def motor_cells():
    """Room of the four motors, so no post or rib reaches into them."""
    g = P.SNUG
    cell = [box(P.MOTOR_X - P.MOTOR_CAN - g, P.BAY_X, s * P.CELL_Y, s * P.CELL_Y1, -BIG, P.ROOF_Z) for s in (-1, 1)]
    return both(cell[0] + cell[1])


def switch_room():
    """The switch goes in from below, past the cell walls that its flange reaches into."""
    y = P.CELL_Y
    return box(-P.BAY_X, P.SW_X + P.SW_ROOM, -y, y, P.BELLY_Z, P.SW_Z + P.SW_FACE)


def knuckles(ranges, r):
    return [rod_x(r, a, b, P.HINGE_Y, P.HINGE_Z) for a, b in ranges]


def body_knuckles():
    """The three stretches of the hinge that the lip leaves free."""
    (a, b), (c, d) = P.LIP_KNUCKLES
    g = P.HINGE_GAP
    return ((-P.RAMP_X, a - g), (b + g, c - g), (d + g, P.RAMP_X))


def body():
    s = shell()
    nose = slab_x(ramp_outline(P.NOSE_Y0, P.NOSE_Y1, P.BOTTOM, P.PLATE_T), P.RAMP_X)
    solid = s - shell(1.0)
    for r in (*motor_ribs(), *battery_ribs(), *radio_ribs(), *bosses()):
        solid += r & s
    solid = solid - motor_cells() - switch_room()
    # the switch screws end close to where their block meets the cell roof: round those two edges
    solid = bd.fillet([e for e in solid.edges().filter_by(bd.Axis.X) if abs(abs(e.center().Y) - P.CELL_Y) < P.SNUG and abs(e.center().Z - P.ROOF_Z) < P.SNUG
                       and e.center().X < 0], P.CELL_R)
    solid += nose
    for (a, b), k in zip(body_knuckles(), knuckles(body_knuckles(), P.KNUCKLE_R)):
        solid += k + box(a, b, P.NOSE_Y1 - P.BITE, P.HINGE_Y, P.HINGE_Z - P.BITE / 2, P.HINGE_Z + P.KNUCKLE_R)
    for y in (-P.AXLE_Y, P.AXLE_Y):
        h = P.AXLE_SLOT / 2
        solid -= both(box(P.BAY_X - 1, P.BODY_X + 1, y - h, y + h, -BIG, 0) + rod_x(h, P.BAY_X - 1, P.BODY_X + 1, y))
    # hinge pin: free fit up to the pressed left end, blind there
    solid -= rod_x(P.PIN_BORE / 2, -P.PIN_X, 0, P.HINGE_Y, P.HINGE_Z) + rod_x(P.PIN_FREE / 2, body_knuckles()[1][0], BIG, P.HINGE_Y, P.HINGE_Z)
    solid -= bd.Pos(P.SW_X, 0, P.TOP) * bd.extrude(bd.RectangleRounded(*P.SW_SLOT, P.ROUND), -P.SW_PAD - 2 * P.SKIN)
    return one(cut_holes(P, screws(), "body", solid))


# ---------------------------------------------------------------- belly plate
def belly():
    s = box(-P.BODY_X, P.BODY_X, P.REAR_Y, P.NOSE_Y0 - P.SNUG, P.BOTTOM, P.BELLY_Z)
    s += box(-P.RAMP_X, P.RAMP_X, P.JOG_Y, P.NOSE_Y0 - P.SNUG, P.BOTTOM, P.BELLY_Z)
    jog = [e for e in s.edges().filter_by(bd.Axis.Z) if abs(abs(e.center().X) - P.BODY_X) < P.SNUG and abs(e.center().Y - P.JOG_Y) < P.SNUG]
    s = bd.fillet(jog, P.ROUND)
    low, under = P.BELLY_Z - P.BITE, -P.MOTOR_HALF_Z - P.SNUG
    for y in (-P.AXLE_Y, P.AXLE_Y):
        h = P.AXLE_SLOT / 2 - P.SNUG
        s += both(box(P.BAY_X + P.SNUG, P.BODY_X, y - h, y + h, low, -P.AXLE_SLOT / 2 - P.SNUG))
        for dx in P.MOTOR_RIB_X:
            x = P.MOTOR_X + dx
            s += both(box(x - P.RIB / 2, x + P.RIB / 2, y - P.MOTOR_HALF_Y, y + P.MOTOR_HALF_Y, low, under))
    return one(cut_holes(P, screws(), "belly", s))


# ---------------------------------------------------------------- ramp sheet and lip
def plate():
    """T-shaped clear sheet lying on the ramp."""
    end = P.PLATE_Y1 - P.RAMP_Y0
    k = P.STEP
    x0, x1 = P.BODY_X, P.RAMP_X
    jog = (P.JOG_Y - P.RAMP_Y0) * k
    half = bd.Polyline((0, 0), (x0, 0), (x0, jog), (x1, jog), (x1, end * k), (0, end * k), close=True)
    face = bd.make_face(half)
    face = face + bd.mirror(face, about=bd.Plane.YZ)
    corner = [v for v in face.vertices() if abs(abs(v.X) - x0) < P.SNUG and v.Y > P.RIB]
    face = bd.fillet(corner, P.ROUND)
    sheet = bd.extrude(face, -P.PLATE_T)
    return one(cut_holes(P, screws(), "plate", bd.Pos(0, P.RAMP_Y0, P.TOP) * bd.Rot(-P.RAMP_A, 0, 0) * sheet))


def lip():
    """Clear lip at rest on the floor, with its two knuckles."""
    frame = bd.Pos(0, P.HINGE_Y, P.HINGE_Z) * bd.Rot(-P.LIP_A, 0, 0)
    reach = (P.LIP_Y - P.HINGE_Y) / bd.Vector(0, 1, 0).rotate(bd.Axis.X, -P.LIP_A).Y
    h, root = P.LIP_T / 2, P.KNUCKLE_R + P.HINGE_GAP
    s = frame * box(-P.LIP_X, P.LIP_X, root, reach, -h, h)
    for (a, b), k in zip(P.LIP_KNUCKLES, knuckles(P.LIP_KNUCKLES, P.KNUCKLE_R)):
        s += k + frame * box(a, b, 0, root + P.BITE, -h, h)
    return one(s - rod_x(P.PIN_FREE / 2, -BIG, BIG, P.HINGE_Y, P.HINGE_Z))


def hinge_pin():
    return one(rod_x(P.PIN_D / 2, -P.PIN_X, P.PIN_X))


# ---------------------------------------------------------------- wheels: axle along x, outside at +x
def tyre():
    h = P.WHEEL_W / 2
    return one(rod_x(P.WHEEL_R, -h, h) - rod_x(P.WHEEL_R - P.TREAD, -h - 1, h + 1))


def hub():
    h, r = P.WHEEL_W / 2, P.WHEEL_R - P.TREAD
    s = rod_x(r, -h, h) - rod_x(r - P.RIM, -h + P.WEB, h + 1)
    s += rod_x(P.BOSS_R, -h, P.MOTOR_X + P.SHAFT_END - P.WHEEL_X + P.RIB)
    q = (P.SHAFT_D - P.HUB_PRESS) / 2
    return one(s - (rod_x(q, -h - 1, h) & box(-BIG, BIG, -BIG, BIG, -BIG, q - P.SHAFT_FLAT)))


PARTS = {f.__name__: f for f in (body, belly, plate, lip, hinge_pin, tyre, hub)}


def build(part: str):
    return PARTS[part]()
