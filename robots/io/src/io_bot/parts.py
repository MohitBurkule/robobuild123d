"""IO parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def side(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan(points, z0, z1):
    """Extrude an (x, y) outline along Z."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def both(part):
    """The part and its mirror image left / right."""
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def upright(part, r, pick=lambda e: True):
    """Round the vertical edges that `pick` accepts."""
    return part.fillet(r, [e for e in part.edges().filter_by(bd.Axis.Z) if pick(e)])


def plate_frame(back=0.0, up=0.0, x=0.0):
    """Plane on the flipper plate: x = robot right, y = back from the lip, z = out of the plate."""
    y, z = P.on_plate(back, up)
    a = math.radians(P.TILT)
    return bd.Plane(origin=(x, y, z), x_dir=(-1, 0, 0), z_dir=(0, math.sin(a), math.cos(a)))


def plate_screws():
    outer, centre = P.SCREW_BACK
    return [(P.SCREW_OUT, outer), (-P.SCREW_OUT, outer), (0.0, centre)]


def boss_bore(x, y, z0, up=1):
    """Blind heat-set bore from z0 with a rounded bottom."""
    z1 = z0 + up * (P.INSERT_L + P.CHIP)
    rod = rod_z(P.INSERT_R, z0 - up * P.EPS, z1, x, y).solids()[0]
    end = [e for e in rod.edges().filter_by(bd.GeomType.CIRCLE) if abs(e.center().Z - z1) < P.FIT]
    return rod.fillet(P.BLEND, end)


# ------------------------------------------------------------------------------------------------ tub with the yellow bumper
def bumper():
    """U-shaped bumper: two side bars and a front bar whose top follows the flipper plate."""
    x_in = P.HALF_W - P.SIDE_T
    ring = span(-P.HALF_W, P.HALF_W, P.REAR_Y, P.FRONT_Y, P.BELLY_Z, P.BUMP_Z)
    ring -= span(-x_in, x_in, P.REAR_Y - P.EPS, P.BAR_Y, 0, P.BUMP_Z + P.EPS)
    ring = ring.solids()[0]
    corners = [e for e in ring.edges().filter_by(bd.Axis.Z) if abs(e.center().X) > x_in + P.FIT and e.center().Y > P.BAR_Y]
    ring = ring.fillet(P.SIDE_T, corners)
    ring = ring.fillet(P.BLEND_UP, [e for e in ring.edges().filter_by(bd.Axis.Z) if abs(e.center().Y - P.BAR_Y) < P.FIT])
    outer = [e for e in ring.edges() if e.center().Z > P.BUMP_Z - P.FIT and
             (abs(e.center().X) > P.HALF_W - P.SIDE_T / 2 or e.center().Y > P.BAR_Y + P.FIT)]
    ring = ring.fillet(P.BUMP_R, outer).solids()[0]
    ends = [e for e in ring.edges().filter_by(bd.Axis.Z) if e.center().Y < P.REAR_Y + P.FIT and abs(e.center().X) > x_in + P.SIDE_T / 2]
    ring = ring.fillet(P.BUMP_R, ends)
    return ring - flipper_room()


def flipper_room():
    """Everything above the plate and its folded ends at rest, with a gap below them."""
    a = math.radians(P.TILT)
    big = 2 * P.HALF_W
    flat = plate_frame(-big / 2, -P.GAP) * bd.Pos(0, big / 2, big / 2) * bd.Box(big * 2, big, big)
    # each fold keeps its own slope clear: a half space hinged on the fold line
    fold = bd.Pos(P.PLATE_HW - P.BEND_R, 0, -P.GAP) * bd.Rot(0, P.WING_FOLD, 0) * bd.Pos(big / 2, 0, big / 2) * bd.Box(big, 2 * big, big)
    frame = bd.Plane(origin=(0, P.LIP_Y, P.LIP_Z), x_dir=(1, 0, 0), z_dir=(0, math.sin(a), math.cos(a)))
    return (flat + both(frame * fold)) & span(-big, big, P.BAR_Y - P.EPS, big, -big, big)


def floor():
    x_in = P.HALF_W - P.SIDE_T + P.EPS
    gear = P.GEAR_X + P.PLATE_WALL
    rear = P.AXLE_R - P.MOTOR_L / 2
    out = span(-x_in, x_in, P.BAY_Y0 - P.BAY_T, P.BAY_Y1 + P.BAY_T, P.BELLY_Z, P.DECK_Z)
    return out + span(-gear, gear, rear, P.BAR_Y + P.EPS, P.BELLY_Z, P.DECK_Z)


def motor_bed(y, front):
    """Right-hand cradle: gearbox plate, pads, end stop, and the rib beside the motor."""
    half = P.MOTOR_L / 2 + P.FIT
    z0, low = P.DECK_Z - P.EPS, P.AXLE_Z - P.MOTOR_H / 2
    rib_z = P.AXLE_Z + P.RUN
    gx = P.GEAR_X + P.FIT / 2
    y_in, y_out = (y - half, y + half) if front else (y + half, y - half)
    out = span(gx, P.GEAR_X + P.PLATE_WALL, min(y_in, y - P.MOTOR_L / 2), max(y_in, y_out if front else y_in), z0, P.MOTOR_TOP - P.FIT)
    if not front:
        out = span(gx, P.GEAR_X + P.PLATE_WALL, y - P.MOTOR_L / 2, y_in, z0, P.MOTOR_TOP - P.FIT)
    for x in (P.GEAR_X - P.RIB * 3, P.MOTOR_BACK + P.RIB * 3):
        out += span(x - P.RIB, x + P.RIB, y - P.MOTOR_L / 4, y + P.MOTOR_L / 4, z0, low - P.FIT / 2)
    s = -1 if front else 1
    out += span(P.GEAR_X - P.MOTOR_H / 2, gx + P.EPS, y_in, y_in + s * P.RIB, z0, rib_z)
    if front:
        out += span(P.MOTOR_BACK, gx + P.EPS, y_out, y_out + P.RIB, z0, rib_z)
    x1 = P.MOTOR_X - 11.55 - P.FIT
    return out + span(x1 - P.RIB, x1, y, y + P.MOTOR_L / 4, z0, P.AXLE_Z)


def servo_seat():
    """Four posts that hold the servo ears; the case stands on the thin floor."""
    x_ear = P.SERVO_X - P.SERVO_EAR
    e0, e1 = x_ear - P.SERVO_EAR_T / 2 - P.FIT, x_ear + P.SERVO_EAR_T / 2 + P.FIT
    top, w = P.SERVO_Z + P.SERVO_W / 4, 2.2
    out = bd.Part()
    for s in (1, -1):
        y0, y1 = P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.POCKET), P.SERVO_Y + s * (P.SERVO_L / 2 + P.FIT)
        out += span(e0 - w, e0, y0, y1, P.BELLY_Z, top) + span(e1, e1 + w, y0, y1, P.BELLY_Z, top)
        out += span(e1 + w, P.SERVO_X + P.SERVO_H / 3, P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.FIT),
                    P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.FIT + P.RIB), P.BELLY_Z, P.SERVO_Z)
    out += span(P.SERVO_X + P.SERVO_H / 2 + P.FIT, P.SERVO_X + P.SERVO_H / 2 + P.FIT + P.RIB, P.SERVO_Y - P.SERVO_W / 3,
                P.SERVO_Y + P.SERVO_W / 3, P.BELLY_Z, P.SERVO_Z)
    return out


def servo_well():
    """The floor is thinner under the servo."""
    hx, hy = P.SERVO_H / 2 + P.FIT, P.SERVO_L / 2 + P.FIT
    return span(P.SERVO_X - hx, P.SERVO_X + hx, P.SERVO_Y - hy, P.SERVO_Y + hy, P.BELLY_Z + P.SERVO_FLOOR, P.DECK_Z + P.EPS)


def fence(x, y, lx, ly, h, skip=()):
    """Corner posts round a box-shaped part standing on the floor, but for the corners in `skip`."""
    out = bd.Part()
    hx, hy, leg = lx / 2 + P.FIT, ly / 2 + P.FIT, 3.0
    for sx in (1, -1):
        for sy in (1, -1):
            if (sx, sy) in skip:
                continue
            cx, cy = x + sx * hx, y + sy * hy
            out += span(cx, cx + sx * P.RIB, cy + sy * P.RIB, cy - sy * leg, P.DECK_Z - P.EPS, P.DECK_Z + h)
            out += span(cx + sx * P.RIB, cx - sx * leg, cy, cy + sy * P.RIB, P.DECK_Z - P.EPS, P.DECK_Z + h)
    return out


def switch_block():
    hx, hy = P.SW_L / 2 + P.FIT + P.RIB, P.SW_W / 2 + P.POCKET + P.RIB
    return span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, P.BELLY_Z, P.SW_DECK)


def switch_cut():
    hy = P.SW_W / 2 + P.POCKET
    below = span(P.SW_X - P.SW_L / 2 - P.POCKET, P.SW_X + P.SW_L / 2 + P.POCKET, P.SW_Y - hy, P.SW_Y + hy, 0, P.SW_SEAT)
    case = span(P.SW_X - P.SW_BODY_L / 2 - P.POCKET, P.SW_X + P.SW_BODY_L / 2 + P.POCKET, P.SW_Y - hy, P.SW_Y + hy, 0, P.SW_DECK + P.EPS)
    out = upright(below, P.BLEND_UP) + upright(case, P.BLEND_UP)
    for s in (1, -1):
        out += rod_z(P.M2_TAP / 2, P.SW_SEAT - P.EPS, P.SW_DECK + P.EPS, P.SW_X + s * P.SW_HOLE, P.SW_Y)
    return out


def tub():
    x_in = P.HALF_W - P.SIDE_T
    body = bumper() + floor()
    body -= span(-P.ARM_WIDE - P.RUN, P.ARM_WIDE + P.RUN, P.BAR_Y - P.EPS, P.FRONT_Y - P.WALL, P.DECK_Z, P.BUMP_Z + P.EPS)
    gear = P.GEAR_X + P.PLATE_WALL
    walls = span(gear - P.RIB, x_in + P.EPS, P.BAY_Y0 - P.BAY_T, P.BAY_Y0, P.BELLY_Z, P.LID_Z0 - P.FIT)
    walls += span(gear - P.RIB, x_in + P.EPS, P.BAY_Y1, P.BAY_Y1 + P.BAY_T, P.BELLY_Z, P.LID_Z0 - P.FIT)
    walls += span(x_in, x_in + P.EPS * 3, P.BAY_Y0 - P.BAY_T, P.BAY_Y1 + P.BAY_T, P.BELLY_Z, P.LID_Z0 - P.FIT)
    walls += motor_bed(P.AXLE_F, True) + motor_bed(P.AXLE_R, False)
    for x, y in P.LID_SCREWS:
        walls += rod_z(P.POST_R, P.BELLY_Z, P.LID_Z0, x, y)
    body += both(walls)
    for x, y in P.CAP_SCREWS + P.FCAP_SCREWS:
        body += rod_z(P.BOSS_R, P.BELLY_Z, P.CAP_BOSS_Z, x, y)
    body += fence(P.BAT_X, P.BAT_Y, P.BAT_L, P.BAT_W, 4.0, skip=[(-1, 1)]) + fence(P.ESC_X, P.ESC_Y, P.ESC_L, P.ESC_W, 3.0, skip=[(1, 1)])
    body -= servo_well()
    body += servo_seat() + switch_block()
    # cuts
    body -= switch_cut()
    for x, y in P.CAP_SCREWS + P.FCAP_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, 0, P.CAP_BOSS_Z + P.EPS, x, y) + rod_z(P.HEAD2_R, 0, P.BELLY_Z + P.HEAD2_H + P.FIT, x, y)
    slots = bd.Part()
    for y in (P.AXLE_F, P.AXLE_R):
        r = P.SHAFT_R + P.POCKET
        slots += rod_x(r, P.GEAR_X - P.EPS, P.WHEEL_IN, y, P.AXLE_Z) + span(P.GEAR_X - P.EPS, P.WHEEL_IN, y - r, y + r, P.AXLE_Z, P.MOTOR_TOP + P.EPS)
    for x, y in P.LID_SCREWS:
        slots += rod_z(P.M3_TAP / 2, P.LID_TOP - P.M3_LEN - P.CHIP, P.LID_Z0 + P.EPS, x, y)
    # motors, tyres and lids keep their room
    for y in (P.AXLE_F, P.AXLE_R):
        slots += rod_x(P.WHEEL_D / 2 + P.RUN, P.GEAR_X + P.PLATE_WALL, x_in, y, P.AXLE_Z)
    return one(body - both(slots))


# ------------------------------------------------------------------------------------------------ lids
def lid_r():
    """White side lid: rectangle with a tab that runs back to the beam beside the tyre."""
    tab_x, tab_y = P.LID_TAB
    pts = [(P.LID_IN, tab_y), (tab_x, tab_y), (tab_x, P.LID_Y0), (P.LID_OUT, P.LID_Y0), (P.LID_OUT, P.LID_Y1), (P.LID_IN, P.LID_Y1)]
    return upright(plan(pts, P.LID_Z0, P.LID_TOP), P.BLEND_UP)


def lid_holes(lid):
    for x, y in P.LID_SCREWS:
        lid -= rod_z(P.M3_CLEAR / 2, P.LID_Z0 - P.EPS, P.LID_TOP + P.EPS, x, y)
    return lid


def pads(x, y, top, dx):
    """Two hold-down ribs under a lid, just above a component."""
    out = bd.Part()
    for s in (1, -1):
        out += span(x + s * dx - P.RIB / 2, x + s * dx + P.RIB / 2, y - 4, y + 4, top + P.FIT / 2, P.LID_Z0 + P.EPS / 2)
    return out


def lid_right():
    return one(lid_holes(lid_r() + pads(P.BAT_X, P.BAT_Y, P.BAT_Z + P.BAT_H / 2, P.BAT_L / 4)))


def lid_left():
    body = lid_r() + pads(-P.ESC_X, P.ESC_Y, P.ESC_Z + P.ESC_H / 2, P.ESC_L / 4)
    return one(bd.mirror(lid_holes(body), bd.Plane.YZ))


# ------------------------------------------------------------------------------------------------ caps over the motors
def cap_boss(x, y, z1):
    return rod_z(P.BOSS_R, P.CAP_BOSS_Z, z1, x, y)


def rear_cap():
    """White beam across the back: roof and rear wall over the rear motors, straps over the rear servo ear, hinge lug."""
    hw, y0, y1, top = P.BEAM_HW, P.BEAM_Y0, P.BEAM_Y1, P.BEAM_TOP
    rear = P.AXLE_R - P.MOTOR_L / 2 - P.FIT
    body = span(-hw, hw, y0, y1, top - P.CAP_T, top) + span(-hw, hw, y0, rear, P.BELLY_Z + P.FIT, top)
    for x in (P.MOTOR_BACK + P.RIB, P.GEAR_X - 2 * P.RIB, P.MOTOR_X):
        body += both(span(x - P.RIB / 2, x + P.RIB / 2, rear - P.EPS, y1, P.CAP_Z0, top - P.EPS))
    # straps: down from the roof, forward over the ear, ending on the two front bosses
    xs, ys = P.CAP_SCREWS[1]
    strap_top = P.ARM_Z0 - 0.35
    body += both(span(xs - P.BOSS_R, P.LID_IN - P.POCKET, ys, y1 - 2 * P.EPS, P.HOLD_Z, strap_top))
    body += span(-P.LID_IN + P.POCKET, P.LID_IN - P.POCKET, P.HINGE_Y + P.KNUCKLE_R + P.GAP, ys + P.BOSS_R, P.HOLD_Z, strap_top)
    for x, y in P.CAP_SCREWS:
        body += cap_boss(x, y, P.LID_Z0 - P.FIT if x else top - P.EPS)
        if x:
            keep = P.LID_IN - P.POCKET
            body += rod_z(P.BOSS_R, P.CAP_BOSS_Z, strap_top, x, y) & span(-keep, keep, -99, 99, 0, 99)
    # hinge lug with a U slot for the pin, closed by the strap
    lug = side([(y1 - P.EPS, P.CAP_Z0), (P.HINGE_Y, P.HINGE_Z - P.KNUCKLE_R), (P.HINGE_Y + P.KNUCKLE_R, P.HINGE_Z - P.KNUCKLE_R),
                (P.HINGE_Y + P.KNUCKLE_R, top), (y1 - P.EPS, top)], P.LUG_X0, P.LUG_X1)
    body += lug
    r = P.PIN_R + P.PIN_FIT / 2
    body -= rod_x(r, P.LUG_X0 - P.EPS, P.LUG_X1 + P.EPS, P.HINGE_Y, P.HINGE_Z)
    body -= span(P.LUG_X0 - P.EPS, P.LUG_X1 + P.EPS, P.HINGE_Y - r, P.HINGE_Y + r, P.HINGE_Z, top + P.EPS)
    for x, y in P.CAP_SCREWS:
        body -= boss_bore(x, y, P.CAP_BOSS_Z)
    x, y = P.TAB_X, P.TAB_SCREW_Y
    body += rod_z(P.POST_R, P.STRAP_POST_Z, top, x, y)
    body -= rod_z(P.M3_TAP / 2, top + P.STRAP_T - P.M3_LEN - P.CHIP, top + P.EPS, x, y)
    body -= horn_room()
    # arm knuckles
    rk = P.KNUCKLE_R + P.GAP
    for x0, x1 in knuckles(P.GAP):
        body -= rod_x(rk, x0, x1, P.HINGE_Y, P.HINGE_Z)
    return one(body)


def knuckles(grow=0.0):
    """X ranges of the arm's two knuckles, either side of the lug."""
    return [(P.TAB_X - P.ARM_NECK - grow, P.LUG_X0 - P.FIT * 2 + grow / 2), (P.LUG_X1 + P.FIT * 2 - grow / 2, P.TAB_X + P.ARM_NECK + grow)]


def horn_room():
    """The disc the servo horn sweeps, with clearance."""
    c = P.HORN_ROOM
    return rod_x(P.HORN_R + P.ROLL_R + c, P.HORN_X0 - c, P.HORN_X1 + c / 2, P.SERVO_OUT_Y, P.SERVO_Z)


def strap():
    """White strap that closes the hinge slot: rounded tail under one screw, flat over the pin."""
    x, hw, y0 = P.TAB_X, P.TAB_HW, P.TAB_SCREW_Y
    z0, z1 = P.BEAM_TOP, P.BEAM_TOP + P.STRAP_T
    r = 3.6
    y1 = P.HINGE_Y + P.KNUCKLE_R
    body = plan([(x - r, y0), (x + r, y0), (x + hw, P.BEAM_Y1), (x + hw, y1), (x - hw, y1), (x - hw, P.BEAM_Y1)], z0, z1)
    body += rod_z(r, z0, z1, x, y0)
    return one(body - rod_z(P.M3_CLEAR / 2, z0 - P.EPS, z1 + P.EPS, x, y0))


def hinge_pin():
    return one(rod_x(P.PIN_R, P.PIN_X0, P.PIN_X1, P.HINGE_Y, P.HINGE_Z))


def front_cap():
    """White cap that holds down the front motors and the front servo ear; hidden under the flipper."""
    top, z0 = P.FCAP_TOP, P.CAP_Z0
    y0 = P.AXLE_F - P.MOTOR_L / 2 - P.POCKET
    body = span(-P.GEAR_X, P.GEAR_X, y0, P.FCAP_Y1, z0, z0 + P.CAP_T)
    keep = P.LID_IN - P.POCKET
    ear = P.SERVO_Y + P.SERVO_CASE / 2 + P.FIT
    body += span(-keep, keep, ear, y0 + 2 * P.RIB, P.HOLD_Z, top)
    for x, y in P.FCAP_SCREWS:
        body += cap_boss(x, y, P.LID_Z0 - P.FIT)
        body += cap_boss(x, y, top) & span(-keep, keep, -99, 99, 0, 99)
        body += span(x - P.RIB, x + P.RIB, y, y0 + P.RIB, z0 - P.RIB, z0 + P.EPS) if x else bd.Part()
    # the lids lie over its rear corners
    body -= both(span(P.LID_IN - P.POCKET, P.HALF_W, 0, P.LID_Y1 + P.POCKET, P.LID_Z0 - P.FIT, top + P.EPS))
    body -= horn_room()
    for x, y in P.FCAP_SCREWS:
        body -= boss_bore(x, y, P.CAP_BOSS_Z)
    return one(body)


# ------------------------------------------------------------------------------------------------ flipper
def under_plate(gap=0.0):
    """Half space below the plate's underside."""
    big = 2 * P.HALF_W
    return plate_frame(0, -gap) * bd.Pos(0, 0, -big / 2) * bd.Box(2 * big, 2 * big, big)


def arm():
    """White arm: knuckles on the pin, a sheet that widens towards the plate, and a flange bolted under the plate."""
    z0, t = P.ARM_Z0, P.ARM_T
    neck, wide, c = P.ARM_NECK, P.ARM_WIDE, P.TAB_X
    y_root, y_mid = P.HINGE_Y + 5.0, -8.0
    pts = [(c - neck, P.HINGE_Y), (c + neck, P.HINGE_Y), (c + neck, y_root), (wide, 4.0), (wide, 24.0), (-wide, 24.0),
           (-wide, 4.0), (c - neck - 4.0, y_mid), (c - neck, y_root)]
    body = plan(pts, z0, z0 + t)
    # flange under the plate
    outer, centre = P.SCREW_BACK
    flange = plate_frame(outer - P.PAD_R, 0) * bd.Pos(0, 0, 0) * span(-wide, wide, 0, P.PLATE_D - outer + P.PAD_R + 2, -t, 0)
    body += flange
    body &= under_plate() + span(-99, 99, -99, P.on_plate(P.PLATE_D)[0] - P.POCKET, 0, 99)
    body += plate_frame(centre - P.PAD_R, 0) * span(-P.SPINE_HW - 1, P.SPINE_HW + 1, 0, P.PLATE_D - centre, -t, 0)
    depth = P.NUT_WEB + P.NUT_T
    for x, back in plate_screws():
        body += plate_frame(back, -depth, x) * rod_z(P.PAD_R, 0, depth, 0, 0)
    # centre rib between the motors, under the sheet
    y1, _ = P.on_plate(centre)
    rib = span(-P.RIB, P.RIB, P.FCAP_Y1 + P.GAP, y1, P.AXLE_Z, z0 + P.EPS) & under_plate(P.EPS)
    body += rib
    my, mz = P.MOTOR_CLEAR
    room = span(P.SPINE_HW, wide + 9, P.AXLE_F - P.MOTOR_L, my, 0, mz)
    body -= both(room)
    body -= span(-99, 99, -99, 99, -9, P.DECK_Z + P.GAP) + span(-99, 99, P.ARM_Y1, 99, -9, 99)
    for x0, x1 in knuckles():
        body += rod_x(P.KNUCKLE_R, x0, x1, P.HINGE_Y, P.HINGE_Z)
    lug0, lug1 = P.LUG_X0 - 2 * P.FIT, P.LUG_X1 + 2 * P.FIT
    body -= span(lug0, lug1, P.HINGE_Y - 2 * P.KNUCKLE_R, P.HINGE_Y + P.KNUCKLE_R + 2 * P.GAP, 0, 99)
    body -= rod_x(P.PIN_R - 0.03, P.PIN_X0, P.PIN_X1 + P.RUN, P.HINGE_Y, P.HINGE_Z)
    for x, back in plate_screws():
        frame = plate_frame(back, 0, x)
        body -= frame * rod_z(P.M3_CLEAR / 2, -2 * P.PAD_R, P.EPS, 0, 0)
        r = (P.NUT_AF + P.NUT_FIT) / math.sqrt(3)
        hexagon = bd.extrude(bd.RegularPolygon(r, 6), -2 * P.PAD_R)
        body -= frame * bd.Pos(0, 0, -P.NUT_WEB) * hexagon
    return one(body)


def plate():
    """Grey titanium plate, 1 mm, both ends folded down, corners cut."""
    t, hw = P.PLATE_T, P.PLATE_HW
    c = math.radians(P.WING_FOLD)
    ex, ez = hw + P.WING * math.cos(c), -P.WING * math.sin(c)
    line = bd.FilletPolyline((-ex, ez), (-hw, 0), (hw, 0), (ex, ez), radius=P.BEND_R)
    face = bd.make_face(bd.offset(line, t, side=bd.Side.RIGHT))
    if face.center().Y < line.center().Y:
        face = bd.make_face(bd.offset(line, t, side=bd.Side.LEFT))
    a = math.radians(P.TILT)
    # section plane square to the plate at the lip, extruded back along it
    pl = bd.Plane(origin=(0, P.LIP_Y, P.LIP_Z), x_dir=(1, 0, 0), z_dir=(0, -math.cos(a), math.sin(a)))
    body = pl * bd.extrude(face, P.PLATE_D)
    lip, rear = P.WING_CUT
    big = 3 * P.WING
    cut = bd.Part()
    for s in (1, -1):
        outline = [(s * (hw - 2.5), -P.EPS), (s * (ex + 0.4), lip), (s * (ex + big), lip), (s * (ex + big), -P.EPS)]
        back = [(s * (hw + 1.5), P.PLATE_D + P.EPS), (s * (ex + 0.4), P.PLATE_D - rear), (s * (ex + big), P.PLATE_D - rear), (s * (ex + big), P.PLATE_D + P.EPS)]
        for pts in (outline, back):
            cut += plan(pts, -big, big)
    body -= plate_frame() * cut
    for x, b in plate_screws():
        body -= plate_frame(b, 0, x) * rod_z(P.M3_CLEAR / 2, -P.EPS, t + P.EPS, 0, 0)
    return one(body)


def horn():
    """Servo horn with a rounded end that slides on the underside of the arm."""
    a = math.radians(P.HORN_REST)
    c0, c1 = (P.SERVO_OUT_Y, P.SERVO_Z), (P.ROLL_Y, P.ROLL_Z)
    n0, n1 = [(-math.sin(a) * r, math.cos(a) * r) for r in (P.HORN_HUB_R - P.GAP, P.ROLL_R)]
    pts = [(c0[0] + n0[0], c0[1] + n0[1]), (c1[0] + n1[0], c1[1] + n1[1]), (c1[0] - n1[0], c1[1] - n1[1]), (c0[0] - n0[0], c0[1] - n0[1])]
    x0, x1 = P.HORN_X0, P.HORN_X1
    return one(rod_x(P.HORN_HUB_R, x0, x1, *c0) + rod_x(P.ROLL_R, x0, x1, *c1) + side(pts, x0, x1))


# ------------------------------------------------------------------------------------------------ wheels (axle frame, outer end at +X)
def hub_r():
    """Red printed hub: thin tube core with a D bore and a flange at each end that keeps the foam on."""
    half = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -half, half)
    body += rod_x(P.FLANGE_D / 2, -half, -half + P.FLANGE_T) + rod_x(P.FLANGE_D / 2, half - P.FLANGE_T, half)
    r = P.SHAFT_R + P.BORE_FIT
    deep = P.GEAR_X + P.SHAFT["len"] - P.WHEEL_X + P.GAP
    body -= rod_x(r, -half - P.EPS, deep) & span(-half - P.EPS, deep, -r, r, -r, P.SHAFT_FLAT + P.BORE_FIT)
    return one(body - rod_x(P.HUB_R - P.WALL, deep + P.WALL, half + P.EPS))


def tyre():
    half = P.WHEEL_W / 2 - P.FLANGE_T
    return one(rod_x(P.WHEEL_D / 2, -half, half) - rod_x(P.HUB_R, -half - P.EPS, half + P.EPS))


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


PARTS = {
    "tub": tub, "lid_right": lid_right, "lid_left": lid_left, "rear_cap": rear_cap, "front_cap": front_cap, "strap": strap,
    "hinge_pin": hinge_pin, "arm": arm, "plate": plate, "horn": horn, "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
