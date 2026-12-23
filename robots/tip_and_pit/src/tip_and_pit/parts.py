"""Tip and Pit parts, one function per made part, in world coordinates at rest."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def both(shape):
    """A right-hand feature and its mirror image."""
    return shape + bd.mirror(shape, bd.Plane.YZ)


def one(shape):
    solids = shape.solids()
    assert len(solids) == 1, f"{len(solids)} solids"
    return solids[0]


# ------------------------------------------------------------------------------------------------ body
def body_section(inset, top, bottom):
    """Side view (y, z): square front between `bottom` and `top`, round back on the axle that stands above the lid."""
    r, front, step = P.BARREL_R - inset, P.FRONT_Y - inset, P.STEP_Y - inset
    far = 2 * P.BARREL_R

    def rect(y0, y1, z0, z1):
        return bd.Pos((y0 + y1) / 2, (z0 + z1) / 2) * bd.Rectangle(y1 - y0, z1 - z0)

    outline = bd.Circle(r) + rect(0, front, bottom, top)
    return bd.Plane.YZ * (outline - rect(step, front + far, top, top + far) - rect(-far, front + far, bottom - far, bottom))


def slab(section, half):
    return bd.Pos(-half, 0, 0) * bd.extrude(section, 2 * half, dir=(1, 0, 0))


def body():
    return slab(body_section(0, P.HALF_H, -P.HALF_H), P.HALF_W)


def core():
    """Middle of the walls: ribs are clipped to it, so they root in the shell and never show outside."""
    return slab(body_section(P.WALL / 2, P.HALF_H - P.WALL / 2, P.WALL / 2 - P.HALF_H), P.HALF_W - P.WALL / 2)


def cavity():
    return slab(body_section(P.WALL, P.LID_Z, P.IN_BOT), P.IN_X)


def lid_zone(gap=0.0):
    """Space the lid owns: the top plate and the back above the axle."""
    out = P.HALF_W + 1
    return span(-out, out, P.REAR_Y - 1, P.FRONT_Y + 1, P.LID_Z - gap, P.WHEEL_R) + \
        span(-out, out, P.REAR_Y - 1, P.SPLIT_Y + gap, -gap, P.WHEEL_R)


def screw_spots():
    return [(sx * P.SCREW_X, y) for sx in (1, -1) for y in (P.SCREW_YF, P.SCREW_YR)]


def bearing_plate():
    """Plate the right gearbox bears on, with the column of the rear lid screw between it and the end wall."""
    plate = span(P.PLATE_X, P.PLATE_X + P.PLATE_T, P.SPLIT_Y, P.MOTOR_HY + P.FIT + P.RIB, P.IN_BOT - P.EPS, P.LID_Z)
    column = span(P.PLATE_X, P.HALF_W - P.WALL / 2, P.SCREW_YR - P.BOSS_OD / 2, P.SCREW_YR + P.BOSS_OD / 2, 0, P.LID_Z)
    return plate + column


def motor_seat():
    """Saddles under the right motor, a rib along its front side and a stop behind the gear train."""
    x0, x1 = P.MOTOR_X - P.MOTOR_BACK, P.PLATE_X
    y = P.MOTOR_HY + P.FIT
    low = -P.MOTOR_HZ - P.SLIDE
    saddles = span(x0 + 2 * P.RIB, x0 + 3 * P.RIB, P.REAR_Y + P.WALL / 2, y + P.RIB, P.IN_BOT - P.EPS, low) + \
        span(x1 - 2 * P.RIB, x1 + P.PLATE_T / 2, P.REAR_Y + P.WALL / 2, y + P.RIB, P.IN_BOT - P.EPS, low)
    side = span(P.MOTOR_X, x1 + P.PLATE_T / 2, y, y + P.RIB, P.IN_BOT - P.EPS, P.MOTOR_HZ / 2)
    back = span(P.MOTOR_X, x1 + P.PLATE_T / 2, -y - P.RIB, -y, P.IN_BOT - P.WALL / 2, -P.EPS)
    # small stop against the rear corner of the can; the terminals and their wires pass in front of it
    stop = span(x0 - P.SLIDE - P.RIB, x0 - P.SLIDE, -P.MOTOR_HY, -P.MOTOR_HY / 2 + 1, P.IN_BOT - P.WALL / 2, -P.EPS)
    return (saddles + side + back + stop) & core()


def battery_seat():
    """Ribs at both ends of the pack; the receiver board lies on their tops."""
    x = P.BAT_L / 2 + P.FIT
    top = P.ESC_Z - P.ESC_T / 2
    ends = span(x, x + P.RIB, P.MOTOR_HY + P.FIT, P.IN_F + P.EPS, P.IN_BOT - P.EPS, top)
    # keeps the pack off the motors, open in the middle for its lead
    y = P.BAT_Y - P.BAT_W / 2 - P.FIT
    behind = span(x - 2 * P.RIB, x + P.RIB, y - P.RIB, y, P.IN_BOT - P.EPS, top)
    pad = span(x - 2 * P.RIB, x + P.RIB, P.BAT_Y + P.BAT_W / 2 + P.FIT, P.IN_F + P.EPS, P.IN_BOT - P.EPS, top)
    return ends + behind + pad


def board_posts():
    """End stops for the receiver board, clear of its solder pads."""
    x = P.ESC_L / 2 + P.FIT
    top = P.ESC_Z + P.ESC_T / 2
    x_in = P.BAT_L / 2 + P.FIT
    post = span(x, x + P.RIB, P.ESC_Y - P.RIB, P.ESC_Y + P.RIB, P.IN_BOT - P.EPS, top)
    foot = span(x_in, x + P.RIB, P.ESC_Y - P.RIB, P.ESC_Y + P.RIB, P.IN_BOT - P.EPS, P.ESC_Z - P.ESC_T / 2)
    rear = P.ESC_Y - P.ESC_W / 2 - P.FIT
    # stop at the board's rear edge, standing on the rib behind the pack
    heel = span(x_in - 2 * P.RIB, x_in + P.RIB, rear - P.RIB, rear, P.IN_BOT - P.EPS, top)
    return post + foot + heel


def switch_block():
    """Pocket that boxes the slide switch on the floor."""
    x, y = P.SW_W / 2 + P.SW_FIT, P.SW_L / 2 + P.SW_FIT
    top = P.SW_Z + P.SW_H / 2 - 1.0
    block = span(-x - P.RIB, x + P.RIB, P.SW_Y - y - P.RIB, P.SW_Y + y + P.RIB, P.IN_BOT - P.WALL / 2, top)
    return block & core()


def switch_cuts():
    x, y = P.SW_W / 2 + P.SW_FIT, P.SW_L / 2 + P.SW_FIT
    return span(-x, x, P.SW_Y - y, P.SW_Y + y, P.IN_BOT, P.LID_Z) + \
        span(-P.SW_SLOT_W / 2, P.SW_SLOT_W / 2, P.SW_Y - P.SW_SLOT_L / 2, P.SW_Y + P.SW_SLOT_L / 2, -P.HALF_H - 1, P.IN_BOT + P.EPS) + \
        span(-x, x, P.SW_Y + P.SW_L / 2 - P.SW_SLOT_END, P.SW_Y + y, -P.HALF_H - 1, P.IN_BOT + P.EPS) + \
        span(-P.SW_SLOT_W / 2, P.SW_SLOT_W / 2, P.SW_Y, P.SW_Y + y, -P.HALF_H - 1, P.IN_BOT + P.EPS)


def lug(x):
    """Hinge lug on the front wall: round nose on a wedge-shaped root."""
    nose = rod_x(P.LUG_R, x - P.LUG_W / 2, x + P.LUG_W / 2, P.HINGE_Y, P.HINGE_Z)
    root = span(x - P.LUG_W / 2, x + P.LUG_W / 2, P.FRONT_Y - P.EPS, P.HINGE_Y, P.HINGE_Z - P.LUG_R, P.HINGE_Z + P.LUG_R)
    return nose + root


def tub():
    shell = body() - cavity()
    front_boss = rod_z(P.BOSS_OD / 2, P.LID_Z - P.BOSS_H, P.LID_Z, P.SCREW_X, P.SCREW_YF) + \
        span(P.SCREW_X, P.IN_X + P.EPS, P.SCREW_YF - P.BOSS_OD / 2, P.IN_F + P.EPS, P.LID_Z - P.BOSS_H, P.LID_Z) + \
        span(P.SCREW_X - P.BOSS_OD / 2, P.IN_X + P.EPS, P.SCREW_YF, P.IN_F + P.EPS, P.LID_Z - P.BOSS_H, P.LID_Z)
    solid = shell + both(bearing_plate() + motor_seat() + battery_seat() + board_posts() + (front_boss & body())) + switch_block()
    solid -= lid_zone()
    solid -= switch_cuts()
    solid -= both(rod_x(P.SPIGOT_HOLE, P.PLATE_X + P.PLATE_T, P.HALF_W + 1) + rod_x(P.COLLAR_R, P.PLATE_X - 1, P.HALF_W + 1))
    for x, y in screw_spots():
        solid -= rod_z(P.INSERT_BORE_R, P.INSERT_Z - P.INSERT_L / 2 - P.FIT, P.LID_Z + 1, x, y)
    for x in P.LUG_XS:
        solid += lug(x)
    solid -= rod_x(P.PIN_R, -P.HALF_W, P.HALF_W, P.HINGE_Y, P.HINGE_Z)
    return one(solid)


def lid_ribs():
    """Ribs under the lid: locate it in the tub and press the motors, the board and the switch down."""
    top = P.LID_Z + P.EPS
    g = P.FIT
    # locating rib behind the front wall, between the screw bosses, over the board's front edge
    front = span(-P.SCREW_X + P.BOSS_OD, P.SCREW_X - P.BOSS_OD, P.IN_F - g - P.RIB, P.IN_F - g, P.ESC_Z + P.ESC_T / 2 + P.SLIDE, top)
    side = span(P.IN_X - g - P.RIB, P.IN_X - g, P.MOTOR_HY + 3 * P.RIB, P.SCREW_YF - P.BOSS_OD, P.LID_Z - P.LIP, top)
    hold = span(P.MOTOR_X, P.MOTOR_X + P.RIB, P.SPLIT_Y, P.MOTOR_HY / 2, P.MOTOR_HZ + P.SLIDE, top) + \
        span(P.PLATE_X - 2 * P.RIB, P.PLATE_X - P.RIB, P.SPLIT_Y, P.MOTOR_HY / 2, P.MOTOR_HZ + P.SLIDE, top)
    board = span(P.BAT_L / 2 - P.RIB, P.BAT_L / 2, P.ESC_Y - P.ESC_W / 4, P.ESC_Y + P.ESC_W / 4, P.ESC_Z + P.ESC_T / 2 + P.SLIDE, top)
    post = span(-P.RIB, P.RIB, P.SW_Y - P.RIB, P.SW_Y + P.RIB, P.SW_Z + P.SW_H / 2 + P.SLIDE, top)
    return front + both(side + hold + board) + post


def lid():
    shell = (body() - cavity()) & lid_zone()
    solid = shell + lid_ribs()
    for x, y in screw_spots():
        solid -= rod_z(P.M2_CLEAR / 2, P.LID_Z - 1, P.HALF_H + 1, x, y)
        r = P.CSK_DK / 2 + P.CSK_FIT   # 90 degree countersink, flush at the lid face
        solid -= bd.Pos(x, y, P.HALF_H - r / 2) * bd.Cone(0, r, r)
    return one(solid - ink_field(0) - letters(0))


# ------------------------------------------------------------------------------------------------ marker pattern
def ink_outline():
    """Black end of the lid (Pit: robot's left) with its saw-tooth edge."""
    y0, y1 = P.STEP_Y + P.INK_EDGE, P.FRONT_Y - P.INK_EDGE
    step = (y1 - y0) / P.INK_TEETH
    pts = [(-P.HALF_W + P.INK_EDGE, y0)]
    for k in range(P.INK_TEETH):
        pts += [(P.INK_TIP, y0 + k * step), (P.INK_ROOT, y0 + (k + 0.8) * step)]
    return [*pts, (P.INK_ROOT, y1), (-P.HALF_W + P.INK_EDGE, y1)]


def inlay(sketch, key):
    return bd.Pos(0, 0, P.HALF_H - P.INK_T - key) * bd.extrude(sketch, P.INK_T + key)


def ink_field(key=P.INK_KEY):
    field = inlay(bd.make_face(bd.Polyline(*ink_outline(), close=True)), key)
    for x, y in screw_spots():
        field -= rod_z(P.CSK_DK / 2 + P.INK_EDGE, 0, P.HALF_H + 1, x, y)
    return field.solids().sort_by(bd.SortBy.VOLUME)[-1]   # without the slivers behind the corner screws


def letters(key=P.INK_KEY):
    """P, I, T as drawn on the lid, read from the front."""
    size, stroke = 7.0, 1.8
    def bar(x0, x1, y0, y1):
        return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0))
    h, w, s = size / 2, size / 2, stroke
    p = bar(-w, -w + s, -h, h) + bar(-w, w, h - s, h) + bar(w - s, w, 0, h) + bar(-w, w, 0, s)
    i = bar(-s / 2, s / 2, -h, h)
    t = bar(-w, w, h - s, h) + bar(-s / 2, s / 2, -h, h)
    turn = 180.0           # the reader stands in front of the robot
    lean = {"p": -8.0, "i": -35.0, "t": -4.0}
    spot = {"p": (17.0, 5.6), "i": (26.0, 11.6), "t": (18.5, 19.6)}
    out = []
    for name, sk in (("p", p), ("i", i), ("t", t)):
        out.append(inlay(bd.Pos(*spot[name]) * bd.Rot(0, 0, turn + lean[name]) * sk, key))
    return out[0] + out[1] + out[2]


def letter(k):
    return lambda: letters().solids().sort_by(bd.Axis.Y)[k]


# ------------------------------------------------------------------------------------------------ flap
def flap_section():
    """Sheet flat on +Y, folded down and back under itself round the pin; hinge axis at the origin."""
    o = bd.Vector(0, 0)
    outer = bd.CenterArc(o, P.EYE_RO, 90, P.CURL)
    inner = bd.CenterArc(o, P.EYE_RI, 90, P.CURL)
    tip = bd.Polyline(inner @ 0, (P.FLAP_LEN, P.EYE_RI), (P.FLAP_LEN, P.EYE_RO), outer @ 0)
    back = (outer % 1) * P.HEM
    hem = bd.Polyline(outer @ 1, outer @ 1 + back, inner @ 1 + back, inner @ 1)
    return bd.make_face([outer, hem, inner, tip])


def flap():
    sheet = bd.Pos(-P.FLAP_HW, 0, 0) * bd.extrude(bd.Plane.YZ * flap_section(), 2 * P.FLAP_HW)
    gap = P.LUG_W / 2 + P.LUG_GAP
    deep = P.LUG_R + P.HEM
    for x in P.LUG_XS:
        x1 = P.FLAP_HW + 1 if x == max(P.LUG_XS) else x + gap
        x0 = -P.FLAP_HW - 1 if x == min(P.LUG_XS) else x - gap
        sheet -= span(x0, x1, -deep, deep, -deep, deep)
    return one(bd.Pos(0, P.HINGE_Y, P.HINGE_Z) * bd.Rot(-P.FLAP_TILT, 0, 0) * sheet)


def hinge_pin():
    end = max(P.LUG_XS) + P.LUG_W / 2
    return one(rod_x(P.PIN_R, -end, end, P.HINGE_Y, P.HINGE_Z))


# ------------------------------------------------------------------------------------------------ wheels
def hub_r():
    """Printed hub: rim, three spokes and a long boss that reaches the gearbox through the end wall."""
    x0, x1 = P.WHEEL_IN, P.WHEEL_IN + P.WHEEL_W
    out = x1 - P.HUB_RECESS
    body_ = rod_x(P.HUB_R, x0, x1) - rod_x(P.HUB_R - P.RIM_T, x0 - 1, x1 + 1)
    body_ += rod_x(P.BOSS_R, x0, out) + rod_x(P.SPIGOT_R, P.SPIGOT_IN, x0 + P.EPS)
    spoke = span(x0, out, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, P.HUB_R - P.RIM_T / 2)
    for k in range(P.SPOKES):
        body_ += bd.Rot(360 * k / P.SPOKES, 0, 0) * spoke
    r = P.SHAFT_R + P.BORE_FIT
    end = P.PLATE_X + P.MOTOR_SHAFT + P.FIT
    bore = rod_x(r, P.SPIGOT_IN - 1, end) & span(P.SPIGOT_IN - 1, end, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(body_ - bore)


def tyre_r():
    x0, x1 = P.WHEEL_IN, P.WHEEL_IN + P.WHEEL_W
    return one(rod_x(P.WHEEL_R, x0, x1) - rod_x(P.HUB_R - P.TYRE_FIT, x0 - 1, x1 + 1))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {
    "tub": tub, "lid": lid, "ink_field": ink_field, "ink_p": letter(0), "ink_i": letter(1), "ink_t": letter(2),
    "flap": flap, "hinge_pin": hinge_pin,
    "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre_r": tyre_r, "tyre_l": mirrored(tyre_r),
}
