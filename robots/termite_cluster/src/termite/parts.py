"""Solids of Defiant, all in world coordinates at rest except the wheel parts (own axle at the origin)."""
from build123d import (Align, Axis, Box, Cylinder, Location, Plane, Polygon, Pos, PolarLocations, Rot, extrude, fillet, mirror)

from . import params as P

UPX = Rot(0, 90, 0)               # cylinder axis Z -> X
LOW = (Align.CENTER, Align.CENTER, Align.MIN)


def span(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def side_prism(points, x0, x1):
    """Side profile [(y, z)] extruded from x0 to x1."""
    face = Plane.YZ * Polygon(*points, align=None)
    return Pos(x0, 0, 0) * extrude(face, x1 - x0, dir=(1, 0, 0))


def both(part):
    """The part and its left/right mirror image."""
    return part + mirror(part, Plane.YZ)


def four(part):
    half = both(part)
    return half + mirror(half, Plane.XZ)


def rounded(part, axis, radius):
    return fillet(part.edges().filter_by(axis), radius)


# ---------------------------------------------------------------- lips
def lip_frame(front):
    """Location on the bar's tip, local +Y along the lip towards its edge, +Z up."""
    if front:
        return Pos(0, P.F_TIP_Y, P.F_SLOT_Z) * Rot(-P.F_LIP_A, 0, 0)
    return Pos(0, -P.R_TIP_Y, P.R_SLOT_Z) * Rot(0, 0, 180) * Rot(P.R_LIP_A, 0, 0)


def lip_reach(front):
    dy = P.F_LIP_Y - P.F_TIP_Y if front else P.R_LIP_Y - P.R_TIP_Y
    dz = P.F_SLOT_Z - P.F_LIP_Z if front else P.R_LIP_Z - P.R_SLOT_Z
    return (dy ** 2 + dz ** 2) ** 0.5


def lip(front=True):
    """Tongue in the slot, then the full-width sheet, slightly flared towards its edge."""
    reach, edge = lip_reach(front), P.LIP_X + P.LIP_FLARE
    inside, hole = P.lip_in(front)
    tongue = P.RAIL_X - P.FIT
    half = [(0, -inside), (tongue, -inside), (tongue, P.LIP_T), (P.LIP_X, P.LIP_T), (edge, reach), (0, reach)]
    outline = Polygon(*half, align=None)
    sheet = extrude(outline + mirror(outline, Plane.YZ), P.LIP_T / 2, both=True)
    corners = [e for e in sheet.edges().filter_by(Axis.Z) if abs(abs(e.center().X) - tongue) < P.SLOT_GAP and e.center().Y > 0]
    sheet = fillet(corners, P.LIP_T / 2)
    sheet -= both(Pos(P.LIP_SCREW_X, -hole, 0) * Cylinder(P.M2_CLEAR / 2, 4 * P.LIP_T))
    return lip_frame(front) * sheet


def lip_slot(front):
    w, t = 2 * P.RAIL_X, P.LIP_T + 2 * P.SLOT_GAP
    inside, _ = P.lip_in(front)
    return lip_frame(front) * Pos(0, -P.FIT / 2, 0) * Box(w, 2 * inside + P.FIT, t)


# ---------------------------------------------------------------- chassis
def front_bar():
    top, tip = (P.F_TOP_Y, P.F_TOP_Z), (P.F_TIP_Y, P.F_TIP_Z1)
    skin = P.SKIN
    outer = side_prism([(P.BODY_Y - 2 * skin, P.F_TOP_Z), top, tip, (P.F_TIP_Y, P.F_TIP_Z0), (P.F_LOW_Y, P.F_TIP_Z0 + skin),
                        (P.F_LOW_Y, P.F_TIP_Z0 + 2 * skin), (P.F_TIP_Y - 3 * skin, P.F_TIP_Z1 + skin / 2),
                        (P.F_TOP_Y - skin / 2, P.F_TOP_Z - skin), (P.BODY_Y - 2 * skin, P.F_TOP_Z - skin)], -P.RAIL_X, P.RAIL_X)
    return outer


def front_rail():
    prof = [(P.F_END_Y, P.F_END_Z0), (P.F_END_Y, P.F_END_Z1), (P.BODY_Y, P.F_TOP_Z), (P.F_TOP_Y, P.F_TOP_Z), (P.F_TIP_Y, P.F_TIP_Z1),
            (P.F_TIP_Y, P.F_TIP_Z0), (P.F_LOW_Y, P.F_TIP_Z0 + P.SKIN)]
    return side_prism(prof, P.RAIL_X, P.FRAME_X) + cross(P.F_END_Y, P.F_END_Z0, P.F_END_Z1)


def rear_bar():
    skin = P.SKIN
    prof = [(-P.R_PANEL_Y, P.R_PANEL_Z), (-P.R_TIP_Y, P.R_TIP_Z1), (-P.R_TIP_Y, P.R_TIP_Z0), (-P.R_LOW_Y, P.R_LOW_Z),
            (-P.R_LOW_Y, P.R_LOW_Z + 1.25 * skin), (-P.R_TIP_Y + 4 * skin, P.R_PANEL_Z - skin), (-P.R_PANEL_Y, P.R_PANEL_Z - skin)]
    return side_prism(prof, -P.RAIL_X, P.RAIL_X)


def rear_rail():
    prof = [(-P.R_END_Y, P.R_END_Z0), (-P.R_END_Y, P.R_END_Z1), (-P.R_PANEL_Y, P.R_PANEL_Z), (-P.R_TIP_Y, P.R_TIP_Z1),
            (-P.R_TIP_Y, P.R_TIP_Z0), (-P.R_LOW_Y, P.R_LOW_Z)]
    return side_prism(prof, P.RAIL_X, P.FRAME_X) + cross(-P.R_END_Y - P.CROSS_T, P.R_END_Z0, P.R_END_Z1)


def cross(y0, z0, z1):
    """Block from the body to the rail, hollowed from below."""
    w = P.WALL
    block = span(P.BODY_X - w / 2, P.FRAME_X, y0, y0 + P.CROSS_T, z0, z1)
    return block - rounded(span(P.BODY_X + w, P.RAIL_X, y0 + w, y0 + P.CROSS_T - w, z0 - 1, z1 - w), Axis.Z, 1)


def lip_bosses(front):
    """Solid columns through the bar at the lip screws; trimmed to the bar's own outline by the caller."""
    col = Pos(P.LIP_SCREW_X, -P.lip_in(front)[1], 0) * Cylinder(P.BOSS_R, P.WHEEL_R)
    return lip_frame(front) * both(col)


def bar_envelope(front):
    if front:
        prof = [(P.F_LOW_Y, P.F_TIP_Z0 + P.SKIN), (P.F_LOW_Y, P.F_TOP_Z), (P.F_TOP_Y, P.F_TOP_Z), (P.F_TIP_Y, P.F_TIP_Z1), (P.F_TIP_Y, P.F_TIP_Z0)]
    else:
        prof = [(-P.R_PANEL_Y, P.R_PANEL_Z), (-P.R_TIP_Y, P.R_TIP_Z1), (-P.R_TIP_Y, P.R_TIP_Z0), (-P.R_LOW_Y, P.R_LOW_Z)]
    return side_prism(prof, -P.RAIL_X, P.RAIL_X)


def lip_screw_holes(front):
    """Driven from below at both ends: the heads never show in the top view."""
    low = P.lip_head_z(front)
    hole = Pos(P.LIP_SCREW_X, -P.lip_in(front)[1], low) * Cylinder(P.M2_PILOT / 2, P.LIP_SCREW_L + P.FIT, align=LOW)
    head = Pos(P.LIP_SCREW_X, -P.lip_in(front)[1], low) * Cylinder(P.M2_HEAD_D / 2 + 0.2, P.WHEEL_R, align=(Align.CENTER, Align.CENTER, Align.MAX))
    return lip_frame(front) * both(hole + head)


def motor_mounts():
    """One corner: cheek ribs beside the gearbox, half of the pillar both cans butt against, and the lid screw boss."""
    rib0, rib1 = P.MOTOR_Y - P.GEARBOX_W / 2 - P.FIT, P.MOTOR_Y + P.GEARBOX_W / 2 + P.FIT
    gx1 = P.BODY_X - P.WALL
    gx0 = gx1 - P.GEARBOX_L + 1
    top = P.LID_Z
    can = P.MOTOR_X - P.MOTOR_BACK - P.FIT
    part = span(gx0, gx1, rib0 - P.POST_T, rib0, P.DECK_Z, top) + span(gx0, gx1, rib1, P.BODY_Y - P.WALL, P.DECK_Z, top)
    part += span(0, can, P.MOTOR_Y - P.CAN_STOP - P.WALL / 2, P.MOTOR_Y - P.CAN_STOP + P.WALL / 2, P.DECK_Z, P.WALL)
    part += span(0, can, P.MOTOR_Y + P.CAN_STOP - P.WALL / 2, P.MOTOR_Y + P.CAN_STOP + P.WALL / 2, P.DECK_Z, P.WALL)
    part += span(0, P.BOSS_R, P.LID_SCREW_Y - P.BOSS_R, P.BODY_Y - P.WALL, P.LID_Z - P.LID_SCREW_L - 1, P.LID_Z)
    return part


def bays():
    """Corner posts and supports of the battery, the receiver/ESC and the switch."""
    t, f = P.POST_T, P.FIT
    out = None
    for x, y, w, l, z0 in ((P.BAT_X, P.BAT_Y, P.BAT_W, P.BAT_L, P.BAT_Z - P.BAT_H / 2), (P.ESC_X, P.ESC_Y, P.ESC_W, P.ESC_L, P.ESC_Z - P.ESC_H / 2)):
        top = min(z0 + 3 * t, P.LID_Z)
        dx, dy = w / 2 + f, l / 2 + f
        leg = 4 * t
        for sx in (1, -1):
            for sy in (1, -1):
                c = span(x + sx * dx, x + sx * (dx + t), y + sy * (dy - leg), y + sy * (dy + t), P.DECK_Z, top)
                c += span(x + sx * (dx - leg / 2), x + sx * (dx + t), y + sy * dy, y + sy * (dy + t), P.DECK_Z, top)
                c += span(x + sx * (dx - t), x + sx * dx, y + sy * (dy - leg), y + sy * dy, P.DECK_Z, z0)
                inside = abs(x + sx * (dx + t)) < P.BODY_X - P.WALL / 2
                if not inside:
                    c = c & span(-P.BODY_X + P.WALL / 2, P.BODY_X - P.WALL / 2, -P.BODY_Y, P.BODY_Y, P.DECK_Z, top)
                out = c if out is None else out + c
    dx, dy, z0 = P.SW_W / 2 + f, P.SW_L / 2 + f, P.SW_Z - P.SW_H / 2
    box = span(-P.BODY_X + P.WALL / 2, P.SW_X + dx + t, P.SW_Y - dy - t, P.SW_Y + dy + t, P.DECK_Z, P.LID_Z)
    box -= span(P.SW_X - dx, P.SW_X + dx, P.SW_Y - dy, P.SW_Y + dy, z0, P.LID_Z + 1)
    box -= span(P.SW_X - dx + t / 2, P.SW_X + dx - t / 2, P.SW_Y - dy + t / 2, P.SW_Y + dy - t / 2, P.DECK_Z, z0 + 1)
    box -= span(P.SW_X, P.SW_X + dx + 2 * t, P.SW_Y - dy + t, P.SW_Y + dy - t, P.DECK_Z, z0)      # wires leave under the switch
    return out + box


def floor_windows():
    """Weight windows under the battery and the motors: each part still rests on its supports or the window's rim."""
    mx, my = P.MOTOR_WINDOW
    pack = Pos(P.BAT_X, P.BAT_Y, P.BODY_Z0) * Box(P.BAT_W - 2 * P.POST_T, P.WINDOW_L, 4 * P.FLOOR)
    motor = Pos(P.MOTOR_X, P.MOTOR_Y, P.BODY_Z0) * Box(mx, my, 4 * P.FLOOR)
    return rounded(pack, Axis.Z, P.WINDOW_R) + four(rounded(motor, Axis.Z, P.WINDOW_R))


def wheel_wells():
    r = P.WHEEL_R + P.RUN_GAP
    return four(Pos((P.BODY_X + P.RAIL_X) / 2, P.MOTOR_Y, 0) * UPX * Cylinder(r, P.RAIL_X - P.BODY_X)) - span(
        -P.BODY_X, P.BODY_X, -P.BODY_Y, P.BODY_Y, -r, r)


def chassis():
    body = rounded(span(-P.BODY_X, P.BODY_X, -P.BODY_Y, P.BODY_Y, P.BODY_Z0, P.BODY_Z1), Axis.Z, P.FILLET)
    cavity = span(-P.BODY_X + P.WALL, P.BODY_X - P.WALL, -P.BODY_Y + P.WALL, P.BODY_Y - P.WALL, P.DECK_Z, P.BODY_Z1 + 1)
    seat = span(-P.LID_X - P.LID_GAP, P.LID_X + P.LID_GAP, -P.LID_Y - P.LID_GAP, P.LID_Y + P.LID_GAP, P.LID_Z, P.BODY_Z1 + 1)
    frames = both(front_rail()) + front_bar() + both(rear_rail()) + rear_bar()
    for front in (True, False):
        frames += lip_bosses(front) & bar_envelope(front)
    part = body + (frames - span(-P.BODY_X + 0.1, P.BODY_X - 0.1, -P.BODY_Y + 0.1, P.BODY_Y - 0.1, P.BODY_Z0 - 9, P.BODY_Z1 + 9))
    part -= rounded(cavity, Axis.Z, P.FILLET)
    part += (four(motor_mounts()) + bays()) & span(-P.BODY_X + 0.1, P.BODY_X - 0.1, -P.BODY_Y + 0.1, P.BODY_Y - 0.1, P.BODY_Z0 + 0.1, P.BODY_Z1)
    rim = P.BODY_X - P.WALL / 2, P.MOTOR_Y - P.GEARBOX_W / 2 - P.FIT          # closes the gap beside the lid, open over the gearboxes
    part += span(-rim[0], rim[0], -rim[1], rim[1], P.LID_Z, P.BODY_Z1) - span(-P.LID_X, P.LID_X, -P.BODY_Y, P.BODY_Y, P.DECK_Z, 2 * P.BODY_Z1)
    part -= rounded(seat, Axis.Z, P.FILLET)
    part -= four(Pos(P.BODY_X, P.MOTOR_Y, 0) * UPX * Cylinder(P.BOSS_D / 2 + 0.3, 4 * P.WALL))
    part -= floor_windows() + wheel_wells()
    pilot = P.LID_SCREW_L - P.LID_T + 0.4
    hole = Pos(0, P.LID_SCREW_Y, P.LID_Z) * Cylinder(P.M2_PILOT / 2, pilot, align=(Align.CENTER, Align.CENTER, Align.MAX))
    part -= hole + mirror(hole, Plane.XZ)
    for front in (True, False):
        part -= lip_slot(front) + lip_screw_holes(front)
    return part


# ---------------------------------------------------------------- lid and wheels
def lid():
    sheet = rounded(Pos(0, 0, P.LID_Z) * Box(2 * P.LID_X, 2 * P.LID_Y, P.LID_T, align=LOW), Axis.Z, P.FILLET)
    for sy in (1, -1):
        sheet -= Pos(0, sy * P.LID_SCREW_Y, P.LID_Z) * Cylinder(P.M2_CLEAR / 2, 4 * P.LID_T)
    slot = Pos(P.SW_X, P.SW_Y + P.SW_HOLE_DY, P.LID_Z) * Box(P.SW_HOLE_W, P.SW_HOLE_L, 4 * P.LID_T)
    return sheet - rounded(slot, Axis.Z, P.FILLET)


def tyre():
    body = Cylinder(P.WHEEL_R, P.TYRE_W) - Cylinder(P.HUB_R, 2 * P.TYRE_W)
    cut = Pos(P.WHEEL_R, 0, 0) * Box(2 * P.SLOT_DEPTH, P.SLOT_W, 2 * P.TYRE_W)
    for loc in PolarLocations(0, P.BLOCKS):
        body -= loc * cut
    return UPX * body


def hub(side=1):
    """White drum with a rim ring on each face; web and D bore on the motor side."""
    w = P.WHEEL_W
    ring = (w - P.TYRE_W) / 2
    body = Cylinder(P.HUB_R, w)
    for s in (1, -1):
        body += Pos(0, 0, s * (w - ring) / 2) * Cylinder(P.HUB_RIM_R, ring)
    body -= Pos(0, 0, P.HUB_WALL) * Cylinder(P.HUB_R - P.HUB_WALL, w)
    body += Cylinder(P.HUB_BOSS_R, w)
    bore = Cylinder(P.SHAFT_D / 2, 2 * w) - Pos(0, P.SHAFT_FLAT + P.SHAFT_D, 0) * Box(2 * P.SHAFT_D, 2 * P.SHAFT_D, 2 * w)
    hub_x = Rot(0, 90, 0) * (body - bore)            # local x of the disc -> -Z
    return hub_x if side > 0 else Rot(0, 0, 180) * hub_x


PARTS = {"chassis": chassis, "lid": lid, "lip_front": lambda: lip(True), "lip_rear": lambda: lip(False), "tyre": tyre,
         "hub_r": lambda: hub(1), "hub_l": lambda: hub(-1)}
