"""Tub, lid, wheels and arms in world coordinates."""
import math

import build123d as bd

from robot.cad.parts_lib import rect

from . import params as P
from .geo import both, cbox, closed, cyl_x, for_side, opened, plan, polygon, side_plate, soften
from .screws import drill


# ---- plan outlines
def outline(d=0.0):
    """Plan outline `d` inside the outer walls. Its front corners run on past the front edge; clip with `behind`."""
    y = P.FRONT[1] + 2 * P.OUTER
    tip = (P.corner_x(y), y)
    right = [tip, P.SIDE_F, P.SIDE_R, P.REAR]
    f = polygon(*right, *((-x, y) for x, y in reversed(right)))
    f = bd.offset(f, -d, kind=bd.Kind.INTERSECTION) if d else f
    if P.REAR_ROUND:               # one common centre per corner at every depth, so the wall keeps its thickness
        f = bd.fillet([v for v in f.vertices() if v.Y < P.WHEEL_Y], P.REAR_ROUND - d)
    return f


def twice(x0, x1, y0, y1):
    return rect(x0, x1, y0, y1) + rect(-x1, -x0, y0, y1)


def behind(y):
    return rect(-P.FAR, P.FAR, -P.FAR, y)


def well(d=0.0):
    """Plan of both wheel wells, grown by d."""
    return twice(P.WELL_X - d, P.FAR, P.WELL_Y[0] - d, P.WELL_Y[1] + d)


def deep(d=0.0):
    x, y = P.DEEP
    return rect(-x - d, x + d, y - d, P.POCKET_Y if d else P.FAR)


def pocket():
    """Plan of the weapon pocket, open to the front."""
    p = rect(-P.ARM_X0 + P.GAP, P.ARM_X0 - P.GAP, P.POCKET_Y, P.FAR)
    return opened(p + deep() if P.DEEP else p)


def lid_plan(d=0.0):
    """Lid outline, grown by d for the seat it drops into."""
    s = outline(P.RIM + P.FIT - d) & behind(P.FAR if d else P.FRONT[1] - P.LID_BACK)
    s -= opened(deep()) if P.DEEP else rect(-P.POCKET_X + d, P.POCKET_X - d, P.POCKET_Y, P.FAR)
    s -= well(-P.FIT - (d + P.UPRIGHT_R if d else 0))      # the seat also clears the rounded corners of the wells
    return s & rect(-P.LID_X - d, P.LID_X + d, -P.FAR, P.FAR)


# ---- tub: walls are cut in plan, level by level, so every upright corner is rounded in the sketch
def ribs():
    """Plan of the low locators at the ends of the battery and behind the receiver."""
    (x, y), (l, w, _), t = P.BAT["at"], P.BAT["size"], P.WALL
    a = l / 2 + P.FIT
    out = twice(x + a, x + a + t, y - P.RIB_L / 2, y + P.RIB_L / 2)
    (x, y), (l, w, _) = P.RX["at"], P.RX["size"]
    a = y - w / 2 - P.FIT
    return out + rect(x - P.RIB_L, x + P.RIB_L, a - t, a)


def cheeks():
    """Plan of the walls beside both gearmotors. They stand clear of the bulkhead, so the gearbox corners meet no fillet."""
    w, t = P.MOTOR_SIZE[1] / 2 + P.FIT, P.WALL
    x0, x1 = P.CRADLE_X, P.IN_X - P.APART
    x = (max(x0, P.DEEP[0] + P.WALL + P.APART) if P.DEEP else x0, x1)
    return twice(*x, P.WHEEL_Y + w, P.WHEEL_Y + w + t) + twice(x0, x1, P.WHEEL_Y - w - t, P.WHEEL_Y - w)


def sills():
    """Plan of the posts under both motor cans."""
    return twice(P.CRADLE_X, P.CRADLE_X + P.SILL_T, P.WHEEL_Y - P.SILL_W / 2, P.WHEEL_Y + P.SILL_W / 2)


def bosses():
    """Plan of the lid screw bosses that hang from the bulkheads."""
    out = bd.Sketch()
    for x, y, host in P.LID_SCREWS:
        if host == "body" and x < P.IN_X:
            out += twice(x - P.BOSS_R, P.IN_X + P.WALL / 2, y - P.BOSS_R, y + P.BOSS_R)
    return out


def boss_ramp():
    """What lies above a 40 degree slope under the hanging bosses: they print without support."""
    x0, x1 = min(x for x, _, _ in P.LID_SCREWS) - P.BOSS_R, P.WELL_X
    z = P.BODY_TOP - P.BOSS_L
    f = polygon((x0, P.BODY_TOP), (x0, z), (x1, z - (x1 - x0) * P.BOSS_SLOPE), (x1, P.BODY_TOP))
    return both(bd.extrude(bd.Plane.XZ * f, P.FAR, both=True))


def room():
    """Plan of the inside, with the slots for the arms' tongues open to the front."""
    front = rect(-P.ARM_X0 + P.GAP, P.ARM_X0 - P.GAP, P.POCKET_Y - P.WALL, P.POCKET_Y)
    r = outline(P.OUTER) - front - well(P.WALL)
    if P.DEEP:
        r -= deep(P.WALL)
    if any(host == "body" and x > P.IN_X for x, _, host in P.LID_SCREWS):       # solid rear corners carry these screws
        r -= twice(P.IN_X, P.FAR, -P.FAR, P.WELL_Y[0])
    return r


def smooth(sk):
    """Plan cutter whose upright corners leave neither sharp notches nor sharp wall ends."""
    return closed(opened(sk), P.WALL_END_R)


def on_rim(e):
    """Edge of the lid or its seat that runs beside the tub's outer wall."""
    c = e.center()
    return abs(c.X) > P.LID_X - P.WALL or c.Y < P.REAR[1] + P.OUTER or P.corner_x(c.Y, P.OUTER) < abs(c.X) and c.Y > P.WELL_Y[1] + 1 \
        or P.rear_x(c.Y, P.OUTER) < abs(c.X) and c.Y < P.WELL_Y[0] - 1


def bottom_rounded(solid, z, r, pick=lambda e: True):
    """The solid with the picked edges at height z rounded."""
    s = solid.solids()[0]
    flat = [e for e in s.edges() if abs(e.center().Z - z) < P.EPS and abs(e.bounding_box().size.Z) < P.EPS]
    return s.fillet(r, [e for e in flat if pick(e)])


def body():
    z0, top = P.FLOOR_Z, P.BODY_TOP
    x0 = P.corner_x(P.FRONT[1], P.OUTER) + P.TIP_BLUNT       # blunts the front tips of the corner walls
    full = outline() & behind(P.FRONT[1])
    b = plan(full, z0, P.TOP)
    b -= plan(twice(0, x0, P.FRONT[1] - P.OUTER, P.FAR) - outline(P.OUTER), P.IN_Z, P.FAR)
    b -= plan(pocket(), 0, P.FAR)
    b -= plan(rect(-P.ARM_X0 + P.GAP, P.ARM_X0 - P.GAP, P.POCKET_Y, P.FAR), P.IN_Z, P.FAR)
    b -= plan(opened(well() & outline(P.OUTER)), 0, P.FAR)
    r, (rib, cheek, sill) = room(), (ribs(), cheeks(), sills())
    h = P.MOTOR_SIZE[2] / 2 + P.GAP
    levels = [(P.IN_Z, r - rib - cheek - sill), (P.IN_Z + P.RIB, r - cheek - sill), (P.WHEEL_R - h, r - cheek), (P.WHEEL_R + h, r)]
    for (z, sk), z1 in zip(levels, [z for z, _ in levels[1:]] + [P.FAR]):
        for f in smooth(sk).faces():
            c = plan(f, z, z1)
            b -= bottom_rounded(c, z, P.CORNER_R) if z == P.IN_Z else c
    if bosses():
        held = smooth(r) - smooth(r - bosses())
        b += plan(held, P.IN_Z, top) & boss_ramp()
    for f in opened(lid_plan(P.FIT)).faces():
        b -= bottom_rounded(plan(f, top, P.FAR), top, P.CORNER_R - P.GAP, on_rim)
    if P.DEEP:                     # the walls beside the narrow pocket carry the lid on their flat tops
        b -= plan(deep(2 * P.WALL) & behind(P.POCKET_Y), top, P.FAR)
    for s in (1, -1):              # open slot: gearmotor and wheel drop in together
        x = (s * (P.IN_X - P.WALL), s * (P.WELL_X + P.WALL))
        b -= cyl_x(P.BUSH_R, *x, P.WHEEL_Y, P.WHEEL_R)
        b -= cbox(*x, P.WHEEL_Y - P.BUSH_R, P.WHEEL_Y + P.BUSH_R, P.WHEEL_R, P.FAR)
        w = P.BUSH_R + P.CORNER_R + P.FIT      # flare for the rounded roots of the lid's tabs
        b -= side_plate(polygon((P.WHEEL_Y - w, top), (P.WHEEL_Y + w, top), (P.WHEEL_Y, top - w)), *x)
    for x, y, host in P.LID_SCREWS:
        if host == "body":             # the insert's bore runs right through the corner or the boss
            z = 0 if x > P.IN_X else P.IN_Z + P.CORNER_R
            b -= both(bd.Pos(x, y, z) * bd.Cylinder(P.INSERT_R, top - z, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
    return drill(b, "body")


def lid():
    z = P.BODY_TOP + P.GAP
    l = bottom_rounded(plan(lid_plan(), z, P.TOP), z, P.CORNER_R, on_rim)
    w = P.BUSH_R - P.FIT
    a = P.MOTOR_X - P.MOTOR_SIZE[0] / 2 - P.FIT
    for s in (1, -1):              # tabs close the motor slots and stop the motors from backing off their shafts
        l += cbox(s * P.IN_X, s * (P.WELL_X + P.FIT), P.WHEEL_Y - w, P.WHEEL_Y + w, P.SHUTTER_Z, P.TOP)
        l += plan(bd.Pos(s * (a - P.WALL / 2), P.WHEEL_Y) * bd.RectangleRounded(P.WALL, P.STOP_W, P.WALL / 2 - P.GAP), P.WHEEL_R, P.TOP)
    if P.WINDOW:
        x, y, a, b = P.WINDOW
        l -= plan(bd.Pos(x, y) * bd.RectangleRounded(a, b, P.CORNER_R), 0, P.FAR)
    x, y = P.SWITCH_AT
    a, b = (v + 2 * p for v, p in zip(P.SWITCH["size"], P.SWITCH["play"]))
    l = soften(l)
    l -= plan(bd.Pos(x, y) * bd.RectangleRounded(a, b, P.CORNER_R), 0, P.FAR)
    return drill(l, "lid")


# ---- arms
def tongue():
    """Plan of the right tongue: a band along the inside of the slanted corner wall, its end cut square to the wall."""
    nx, ny = P.corner_normal()
    d0, d1, y0 = P.OUTER + P.GAP, P.OUTER + P.TONGUE_T, P.FRONT[1] + P.WALL

    def at(run, depth):        # run along the wall from its front end, depth below its outer face
        return P.FRONT[0] - ny * run + nx * depth, P.FRONT[1] + nx * run + ny * depth

    slope = (P.SIDE_F[1] - P.FRONT[1]) / (P.SIDE_F[0] - P.FRONT[0])
    (xa, ya) = at(P.TONGUE_L, d1)
    return polygon((P.ARM_X0, y0), (P.corner_x(y0, d0), y0), at(P.TONGUE_L, d0), (xa, ya), (P.ARM_X0, ya + (P.ARM_X0 - xa) * slope))


def arm(s, pid):
    """Upright plate, printed flat so the layers lie square to the axle; its tongue fills the tub's front corner."""
    r, y0 = P.ARM_R, P.FRONT[1] + P.GAP
    c = (P.ARM_Z0 + P.ARM_Z1) / 2
    f = bd.Pos(y0 + r, c) * bd.SlotOverall(P.ARM_Z1 - P.ARM_Z0, 2 * r, rotation=90)
    z0 = P.IN_Z + P.TONGUE_LIFT
    lead = 0.7 * r                 # the root runs into the round end without a notch
    f += polygon((y0, z0), (y0 + lead, P.ARM_Z0 + r - r * math.sqrt(1 - 0.3 ** 2)), (y0 + lead, P.BODY_TOP), (y0, P.BODY_TOP))
    a = side_plate(f, P.ARM_X0, P.ARM_X1)
    a += plan(tongue(), z0, P.BODY_TOP)
    a = soften(a)
    y, z = P.AXIS_Y, P.AXIS_Z
    if s == P.MOTOR_SIDE:
        c = cyl_x(P.SINK_R, 0, P.ARM_X0 + P.MOTOR_SINK, y, z)
        c += cbox(0, P.ARM_X0 + P.MOTOR_SINK, y, P.FAR, z - P.SINK_R, z + P.SINK_R)      # open to the front, no thin horns
        c = c.solids()[0]
        a -= c.fillet(P.CORNER_R, [e for e in c.edges() if e.center().X > P.ARM_X0 and e.center().Y < P.AXIS_Y + 2 * P.SINK_R and e.bounding_box().size.X < P.EPS])
        ch = plan(bd.Pos(0, (P.LEAD_Y0 - P.FAR + P.LEAD_Y1) / 2) * bd.Rectangle(2 * P.LEAD_X, P.LEAD_Y1 - P.LEAD_Y0 + P.FAR), z - P.LEAD_H / 2, z + P.LEAD_H / 2)
        ch = ch.solids()[0]
        a -= ch.fillet(P.CORNER_R, [e for e in ch.edges() if abs(e.center().X) > P.LEAD_X - P.EPS or e.center().Y > P.LEAD_Y1 - P.EPS])
    else:
        a -= cyl_x(P.BEARING_LIP_R, 0, P.FAR, y, z)
        a -= cyl_x(P.BEARING["od"] / 2, P.ARM_X1 - P.BEARING["w"], P.FAR, y, z)
    nx, ny = P.corner_normal()
    for ys, z in P.ARM_SCREWS:        # insert bores run through the tongue
        at = bd.Plane(origin=(P.corner_x(ys), ys, z), z_dir=(nx, ny, 0))
        a -= at * bd.Cylinder(P.INSERT_R, 2 * P.TONGUE_T, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    return drill(for_side(s, a), pid)


# ---- wheels
def hub():
    """Right hub: closed black disc with a rim, boss on the motor's D-shaft."""
    x0, x1, y, z = P.WHEEL_X0, P.WHEEL_X1, P.WHEEL_Y, P.WHEEL_R
    r, mid = P.WHEEL_R - P.TYRE_T, (x0 + x1) / 2
    h = cyl_x(r, x0, x1, y, z) - cyl_x(r - P.HUB_RIM_T, x0 - 1, mid - P.HUB_WEB_T / 2, y, z) \
        - cyl_x(r - P.HUB_RIM_T, mid + P.HUB_WEB_T / 2, x1 + 1, y, z)
    h += cyl_x(P.HUB_BOSS_R, x0, x1, y, z)
    bore = cyl_x(P.SHAFT_R, x0 - 1, x1 + 1, y, z) - cbox(x0 - 1, x1 + 1, y - P.SHAFT_R, y + P.SHAFT_R, z + P.SHAFT_FLAT, z + P.WHEEL_R)
    return h - bore


def tyre():
    x0, x1, y, z = P.WHEEL_X0, P.WHEEL_X1, P.WHEEL_Y, P.WHEEL_R
    t = cyl_x(P.WHEEL_R, x0, x1, y, z)
    if P.TYRE_ROUND:
        t = bd.fillet(t.edges().filter_by(bd.GeomType.CIRCLE), P.TYRE_ROUND)
    return t - cyl_x(P.WHEEL_R - P.TYRE_T, x0 - 1, x1 + 1, y, z)
