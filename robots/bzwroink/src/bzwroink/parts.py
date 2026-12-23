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
    # deck and ramp meet where the ramp plane reaches the deck's underside
    knee = P.RAMP_Y0 - w if gap else P.RAMP_Y0
    hull = slab_x([(P.REAR_Y + w, low), (P.REAR_Y + w, P.TOP - s), (knee, P.TOP - s), (knee, P.ramp_z(knee, depth)), (y1, P.ramp_z(y1, depth)),
                   (y1, low)], P.BODY_X - w)
    roll = [e for e in hull.edges().filter_by(bd.Axis.X) if e.center().Y < P.REAR_Y + w + P.RIB and e.center().Z > 0]
    hull = bd.fillet(roll, P.ROLL_R - w)
    return hull + slab_x(ramp_outline(P.JOG_Y + w, y1, low, depth), P.RAMP_X - w)


def body_ribs():
    """Everything that hangs from the deck and ramp: motor cells, hold-downs, radio fence, screw posts, switch block."""
    t, top = P.RIB, P.TOP
    out = []
    for sy in (-1, 1):
        y = sy * P.AXLE_Y
        for side in (-1, 1):
            face = y + side * (P.MOTOR_HALF_Y + P.SNUG)
            out.append(both(box(P.MOTOR_X - P.MOTOR_CAN + 1, P.BODY_X, face, face + side * t, P.RIB_LOW, top)))
        # stop between the two cans, above the terminals
        stop = P.MOTOR_X - P.MOTOR_CAN - P.SNUG
        out.append(box(-stop, stop, y - 2 * t, y + 2 * t, 2 * t, top))
    hold = P.BAT_Z + P.BAT[2] / 2 + P.SNUG
    for x in (-1, 1):
        out.append(box(x * P.BAT[0] / 4 - t / 2, x * P.BAT[0] / 4 + t / 2, -P.BAT[1] / 2, P.BAT[1] / 2, hold, top))
    out.append(both(box(P.BAT[0] / 2 + P.SNUG, P.BAT[0] / 2 + P.SNUG + t, P.BAT[1] / 2 - 3 * t, P.BAT[1] / 2 + 2 * t, P.RIB_LOW, hold + 2 * t)))
    # radio
    ex, ey, low = P.ESC_SIZE[0] / 2 + P.SNUG, P.ESC_SIZE[1] / 2 + P.SNUG, P.ESC_Z - P.ESC_SIZE[2] / 4
    over = P.ESC_Z + P.ESC_SIZE[2] / 2 + P.SNUG
    out.append(both(box(ex, ex + t, P.ESC_Y - ey / 2, P.ESC_Y + ey, low, top)))
    out.append(both(box(ex - 3 * t, ex + t, P.ESC_Y + ey, P.ESC_Y + ey + t, low, top)))
    out.append(both(box(ex - 3 * t, ex + t / 2, P.ESC_Y - t / 2, P.ESC_Y + t / 2, over, top)))
    for x, y in P.POSTS:
        out.append(bd.Pos(x, y, (P.BELLY_Z + top) / 2) * bd.Cylinder(P.POST_R, top - P.BELLY_Z))
    for x, y in P.PLATE_SCREWS:
        out.append(box(x - P.POST_R, x + P.POST_R, y - P.POST_R - t, y + P.POST_R, P.BELLY_Z, top) if y > P.JOG_Y else
                   box(x - P.POST_R, x + P.POST_R, y - P.POST_R - t, y + P.POST_R, P.RIB_LOW, top))
    sx, sy, h = P.SW_PAD
    out.append(box(P.SW_X - sx / 2, P.SW_X + sx / 2, -sy / 2, sy / 2, P.ROOF_Z - h, top))
    return out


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
    for r in body_ribs():
        solid += r & s
    solid += nose
    for (a, b), k in zip(body_knuckles(), knuckles(body_knuckles(), P.KNUCKLE_R)):
        solid += k + box(a, b, P.NOSE_Y1 - P.BITE, P.HINGE_Y, P.HINGE_Z - P.BITE / 2, P.HINGE_Z + P.KNUCKLE_R)
    for y in (-P.AXLE_Y, P.AXLE_Y):
        h = P.AXLE_SLOT / 2
        solid -= both(box(P.BAY_X - 1, P.BODY_X + 1, y - h, y + h, -BIG, 0) + rod_x(h, P.BAY_X - 1, P.BODY_X + 1, y))
    # hinge pin: free fit up to the pressed left end, blind there
    solid -= rod_x(P.PIN_BORE / 2, -P.PIN_X, 0, P.HINGE_Y, P.HINGE_Z) + rod_x(P.PIN_FREE / 2, body_knuckles()[1][0], BIG, P.HINGE_Y, P.HINGE_Z)
    # switch lever slot with a finger recess
    sx, sy = P.SW_SLOT
    mx, my, deep = P.SW_RECESS
    at = bd.Pos(P.SW_X, 0, P.TOP)
    solid -= at * bd.extrude(bd.RectangleRounded(sx, sy, P.ROUND), -P.SW_PAD[2] - 2 * P.SKIN)
    solid -= at * bd.extrude(bd.RectangleRounded(sx + 2 * mx, sy + 2 * my, P.ROUND + mx), -deep)
    return one(cut_holes(P, screws(), "body", solid))


# ---------------------------------------------------------------- belly plate
def belly():
    s = box(-P.BODY_X, P.BODY_X, P.REAR_Y, P.NOSE_Y0 - P.SNUG, P.BOTTOM, P.BELLY_Z)
    s += box(-P.RAMP_X, P.RAMP_X, P.JOG_Y, P.NOSE_Y0 - P.SNUG, P.BOTTOM, P.BELLY_Z)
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
    q = P.SHAFT_D / 2
    return one(s - (rod_x(q, -h - 1, h) & box(-BIG, BIG, -BIG, BIG, -BIG, q - P.SHAFT_FLAT)))


PARTS = {f.__name__: f for f in (body, belly, plate, lip, hinge_pin, tyre, hub)}


def build(part: str):
    return PARTS[part]()
