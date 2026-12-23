"""Bolt parts, one function per made part, all drawn in robot coordinates at rest (see params.py for the frame)."""
import math

import build123d as bd

from .params import *  # noqa: F401,F403
from . import params as P


# ---------------------------------------------------------------------------------------- helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its two corners."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def plan(points, z0, z1):
    """Plan outline (x, y) extruded from z0 to z1."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.Polygon(*points, align=None), z1 - z0, dir=(0, 0, 1))


def profile(points, x0, x1):
    """Side outline (y, z) extruded from x0 to x1."""
    face = bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.Polygon(*points, align=None)
    return bd.extrude(face, x1 - x0, dir=(1, 0, 0))


def x_cyl(d, x0, x1, y, z):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(d / 2, abs(x1 - x0))


def y_cyl(d, y0, y1, x, z):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(d / 2, abs(y1 - y0))


def z_cyl(d, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(d / 2, abs(z1 - z0))


def both(part):
    """The right-hand part plus its mirror image."""
    return part + left(part)


def left(part):
    return bd.mirror(part, bd.Plane.YZ)


def on_scoop(s, x):
    """Location on the scoop's top face, z square to it."""
    y, z = scoop_point(s, SCOOP_T)
    return bd.Pos(x, y, z) * bd.Rot(-SCOOP_DEG, 0, 0)


def insert_bore(tail=RUN):
    """Heat-set bore, `tail` deeper than the insert, with a lead-in cone and a rounded end; mouth at the origin, opening along +z."""
    depth = INSERT_L + tail
    bore = bd.Pos(0, 0, (EPS - depth) / 2) * bd.Cylinder(INSERT_BORE / 2, depth + EPS)
    lead_in = bd.Pos(0, 0, -INSERT_LEAD / 2) * bd.Cone(INSERT_BORE / 2, (INSERT_BORE + INSERT_LEAD) / 2, INSERT_LEAD)
    return bd.fillet(bore.edges().sort_by(bd.Axis.Z)[0], INSERT_BORE / 2 - FIT / 2) + lead_in


# ------------------------------------------------------------------------------------------- body
def _pod():
    """Rear corner pod: carries the guard screws and the outer end of the pivot pin."""
    x0 = SLOT_X1
    shell = span(x0, HALF_W, POD_Y0, POD_Y1, BASE_Z, DECK_Z)
    room = span(x0 + WALL, HALF_W - INSERT_L - 2 * RUN, POD_Y0 + WALL, POD_Y1 - WALL, FLOOR_Z, DECK_Z - FLOOR_T)
    return shell - room


def _side():
    """Side wall from the wheel well forward, running out into the pointed floor-level prong."""
    ys = (WELL_Y1, TAPER_Y, TIP_Y)
    outer = [(side_x(y), y) for y in ys]
    inner = [(TIP_X - TIP_W, TIP_Y), (panel_out_x(FRONT_Y) - WALL, FRONT_Y), (PANEL_OUT_X0 - WALL, WELL_Y1)]
    wall = plan(outer + inner, BASE_Z, DECK_Z)
    drop = profile([(SLOPE_Y, DECK_Z), (TIP_Y + EPS, side_z(TIP_Y + EPS)), (TIP_Y + EPS, DECK_Z + EPS), (SLOPE_Y, DECK_Z + EPS)],
                   0, HALF_W + EPS)
    return wall - drop


def _motor_bed():
    """Side cheeks, outboard lip and can ribs that hold one gearmotor from below; the panel rib closes the top."""
    x0, x1 = MOTOR_X - MOTOR_L / 2 + CAN_L / 2, LIP_X1
    y0, y1 = AXLE_Y - MOTOR_W / 2 - FIT, AXLE_Y + MOTOR_W / 2 + FIT
    bed = span(x0, x1, y0 - WALL, y1 + WALL, FLOOR_Z, AXLE_Z + MOTOR_H / 2 - RUN)
    seat = span(x0 - EPS, x1 - LIP_T, y0, y1, AXLE_Z - MOTOR_H / 2 - FIT / 2, DECK_Z)
    shaft = span(x1 - LIP_T - EPS, x1 + EPS, AXLE_Y - SHAFT_CLEAR_D / 2, AXLE_Y + SHAFT_CLEAR_D / 2,
                 AXLE_Z - SHAFT_CLEAR_D / 2, DECK_Z)
    bed = bed - seat - shaft
    end = MOTOR_X - MOTOR_L / 2 - FIT / 2
    for y in (y0 - WALL, AXLE_Y + STOP_IN_Y):
        bed += span(end - STOP_T, end, y, y + y1 + WALL - AXLE_Y - STOP_IN_Y, FLOOR_Z, AXLE_Z + RUN)
    return bed


def _outline_right():
    """Right half of the tub floor in plan."""
    return [(0, 0), (SLOT_X1, 0), (SLOT_X1, POD_Y1), (LIP_X1, POD_Y1), (LIP_X1, WELL_Y1),
            (PANEL_OUT_X0, WELL_Y1), (panel_out_x(FRONT_Y), FRONT_Y), (panel_out_x(FRONT_Y), TOE_Y), (0, TOE_Y)]


def _walls():
    """Rear, wheel-well and front walls of the right half."""
    top = LEDGE_Z
    x_in = SLOT_X0
    parts = span(0, x_in, 0, WALL, FLOOR_Z, top)                                        # rear wall
    parts += span(x_in - WALL, x_in, 0, LUG_WALL_Y + WALL, FLOOR_Z, top)                    # inner pivot ear
    parts += span(x_in - WALL, LIP_X1, LUG_WALL_Y, LUG_WALL_Y + WALL, FLOOR_Z, top)     # lug well front
    parts += span(LIP_X1 - LIP_T, LIP_X1, POD_Y1 - WALL, WELL_Y1, FLOOR_Z, AXLE_Z - SHAFT_CLEAR_D / 2)   # ties pod to body
    parts += span(SLOT_X1, LIP_X1, POD_Y1 - WALL, LUG_WALL_Y + WALL, FLOOR_Z, DECK_Z)       # outer pivot ear, solid to the pod
    parts += span(LIP_X1 - LIP_T, PANEL_OUT_X0, WELL_Y1, WELL_Y1 + WALL, FLOOR_Z, top)     # wheel well front
    parts += span(0, panel_out_x(FRONT_Y), FRONT_Y - WALL, FRONT_Y, FLOOR_Z, top)          # front bulkhead
    return parts


def _arm_shelf():
    """Sloped roof under the arm nose: the arm dips through the panel slot without opening the bay."""
    y0, y1 = SLOT_Y0 - RUN, FRONT_Y
    drop = ARM_NOSE_T / math.cos(math.radians(SCOOP_DEG)) + RUN
    yc = SCOOP_EDGE_Y - (LEDGE_Z + drop - SCOOP_EDGE_Z) / math.tan(math.radians(SCOOP_DEG))    # where the slope leaves the ledge
    lo = [(yc, LEDGE_Z), (y1, scoop_under_z(y1) - drop)]
    roof = profile([(y0, LEDGE_Z), *lo, (y1, lo[1][1] - WALL), (yc, LEDGE_Z - WALL), (y0, LEDGE_Z - WALL)], SLOT_X0 - WALL, SLOT_X1 + WALL)
    cheeks = [span(x, x + WALL, y0, y1, lo[1][1] - WALL, LEDGE_Z) for x in (SLOT_X0 - WALL, SLOT_X1)]
    above = profile([*lo, (y1 + EPS, lo[1][1]), (y1 + EPS, DECK_Z), (yc, DECK_Z)], SLOT_X0, SLOT_X1)
    keep = span(0, HALF_W, y0 - EPS, y1 + EPS, 0, LEDGE_Z)
    return (roof + cheeks[0] + cheeks[1]) & keep, above


def _panel_rebate():
    """Step in the side wall that the outer edge of the panel sits in."""
    y1 = PANEL_FRONT_OUT_Y + FIT
    return plan([(0, WELL_Y1 - EPS), (PANEL_OUT_X0 + PANEL_GAP, WELL_Y1 - EPS), (panel_out_x(y1) + PANEL_GAP, y1), (0, y1)],
                LEDGE_Z, DECK_Z + EPS)


def _front_boss():
    """One block in the corner behind the wheel well: takes the front guard inserts and the outer panel insert."""
    x, y = PANEL_SCREWS[1]
    return span(x - BOSS_D / 2, side_x(WELL_Y1) - EPS, WELL_Y1, y + BOSS_D / 2 + WALL / 2, FLOOR_Z, LEDGE_Z)


def _root_edges(body):
    """Loaded inside corners of the right half, each named by a point on the edge."""
    x, y = PANEL_SCREWS[1]
    y1 = y + BOSS_D / 2 + WALL / 2
    mid = LEDGE_Z / 2
    spots = [(SLOT_X1, 0, BASE_Z + FLOOR_T / 2), (SLOT_X1, LUG_WALL_Y / 2, FLOOR_Z), (SLOT_X1, LUG_WALL_Y, PIVOT_Z / 2),
             (LIP_X1, WELL_Y1, FLOOR_Z), (LIP_X1, POD_Y1, FLOOR_Z), 
             (x - BOSS_D / 2, WELL_Y1 + WALL, mid),
             (panel_out_x(y1) - WALL, y1, mid)]
    lines = body.edges().filter_by(bd.GeomType.LINE)
    return [min(lines, key=lambda e: e.distance_to(bd.Vector(*p))) for p in spots]


def _right_half():
    body = plan(_outline_right(), BASE_Z, FLOOR_Z) + _walls() + _pod() + _side() + _motor_bed() + _front_boss()
    shelf, above = _arm_shelf()
    body = (body - above) + shelf
    body -= _panel_rebate()
    y = (WELL_Y1 + PANEL_FRONT_OUT_Y) / 2
    body = bd.fillet(body.edges().sort_by_distance((panel_out_x(y) + PANEL_GAP, y, LEDGE_Z))[0], ROOT_R)
    body = bd.fillet(_root_edges(body), ROOT_R)
    for x, y in PANEL_SCREWS:
        body += z_cyl(BOSS_D, FLOOR_Z, LEDGE_Z, x, y)
        body -= bd.Pos(x, y, LEDGE_Z) * insert_bore()
    for y in GUARD_SCREW_Y:
        for z in GUARD_SCREW_Z:
            body -= bd.Pos(HALF_W, y, z) * bd.Rot(0, 90, 0) * insert_bore()
    body -= x_cyl(PIVOT_D, SLOT_X0 - WALL - EPS, HALF_W + EPS, PIVOT_Y, PIVOT_Z)    # runs out through the pod: the pin's way out
    deburr = bd.Cone((PIVOT_D + INSERT_LEAD) / 2, PIVOT_D / 2, INSERT_LEAD)
    body -= bd.Pos(SLOT_X1 + INSERT_LEAD / 2, PIVOT_Y, PIVOT_Z) * bd.Rot(0, 90, 0) * deburr      # ear mouth facing the lug
    return body


def _battery_tray():
    """Low fence round the pack; the right panel's rib presses it down."""
    x0, x1, y0, y1 = BAT_X0 - FIT, BAT_X0 + BAT_W + FIT, BAT_Y0 - FIT, BAT_Y0 + BAT_L + FIT
    z1 = FLOOR_Z + BAT_H / 4
    return span(x0 - WALL, x1 + WALL, y0 - WALL, y1 + WALL, FLOOR_Z, z1) - span(x0, x1, y0, y1, FLOOR_Z, z1 + EPS)


def _servo_mount():
    """Two posts slotted for the servo ears: they take the horn thrust along X and the push along Y."""
    ear_x = SERVO_X + SERVO_EAR_Z
    y0, y1 = SERVO_Y - SERVO_L / 2 - FIT, SERVO_Y + SERVO_L / 2 + FIT
    z1 = SERVO_Z + SERVO_H / 2
    out = None
    for a, b in ((y1, y1 + (SERVO_EAR_L - SERVO_L) / 2 + WALL), (SERVO_Y - SERVO_EAR_L / 2 - WALL, y0)):
        post = span(ear_x - SERVO_EAR_T / 2 - 2 * WALL, ear_x + SERVO_EAR_T / 2 + 2 * WALL, a, b, FLOOR_Z, z1)
        out = post if out is None else out + post
    ear = span(ear_x - SERVO_EAR_T / 2 - FIT, ear_x + SERVO_EAR_T / 2 + FIT, SERVO_Y - SERVO_EAR_L / 2 - FIT,
               SERVO_Y + SERVO_EAR_L / 2 + FIT, FLOOR_Z, DECK_Z)
    return out - ear


def _switch_tray():
    """Shelf for the slide switch on the battery fence, slider up in the open channel."""
    x0, x1 = SWITCH_X - SWITCH_W / 2 - FIT, SWITCH_X + SWITCH_W / 2 + FIT
    y0, y1 = SWITCH_Y - SWITCH_L / 2 - FIT, SWITCH_Y + SWITCH_L / 2 + FIT
    z0, z1 = SWITCH_Z - SWITCH_H / 2, SWITCH_Z + SWITCH_H / 2 - RUN / 2
    y_end = FRONT_Y - WALL
    tray = span(x0 - WALL, x1 + WALL, y0 - WALL, y_end, z0 - FLOOR_T, z1)
    brace = None
    for x in (x0 - WALL, x1):
        web = profile([(y_end, z0), (y_end, FLOOR_Z), (y0 - WALL, z0 - FLOOR_T), (y0 - WALL, z0)], x, x + WALL)
        brace = web if brace is None else brace + web
    leads = span(x0, x1, y0 + FLOOR_T, y1 - FLOOR_T, z0 - FLOOR_T - EPS, z0 + EPS)
    return tray + brace - span(x0, x1, y0, y1, z0, z1 + EPS) - leads


def tub():
    body = both(_right_half())
    return body + _battery_tray() + _servo_mount() + _switch_tray()


# ----------------------------------------------------------------------------------------- panels
def _panel_outline():
    x_in, x_out = PANEL_REAR_X
    return [(x_in, FIT), (x_out - PANEL_REAR_CH, FIT), (x_out, FIT + PANEL_REAR_CH),
            (SLOT_X0 - WALL, LUG_WALL_Y + WALL), (LIP_X1 - LIP_T, LUG_WALL_Y + 2 * WALL), (LIP_X1 - LIP_T, WELL_Y1 + FIT),
            (PANEL_OUT_X0, WELL_Y1 + FIT), (PANEL_OUT_X1, PANEL_FRONT_OUT_Y), (SLOT_X1, PANEL_FRONT_OUT_Y),
            (SLOT_X1, SLOT_Y0), (SLOT_X0, SLOT_Y0), (SLOT_X0, PANEL_FRONT_IN_Y), (CHANNEL_X1, PANEL_FRONT_IN_Y),
            (CHANNEL_X1, CHANNEL_Y1), (CHANNEL_X0, CHANNEL_Y0)]


def _panel():
    plate = plan(_panel_outline(), LEDGE_Z, DECK_Z)
    rib_x = MOTOR_X - MOTOR_L / 2 + CAN_L / 2
    plate += span(rib_x - WALL, rib_x, AXLE_Y - MOTOR_W / 2, AXLE_Y + MOTOR_W / 2, AXLE_Z + MOTOR_H / 2 + FIT / 2, LEDGE_Z)
    for x, y in PANEL_SCREWS:
        plate -= z_cyl(M2_CLEAR, LEDGE_Z - EPS, DECK_Z + EPS, x, y)
    return plate


def panel_r():
    """Right panel with the rib that holds the battery down."""
    y = BAT_Y
    return _panel() + span(CHANNEL_X1 + RUN, SLOT_X0, y, y + WALL, BAT_Z + BAT_H / 2 + FIT / 2, LEDGE_Z)


def panel_l():
    """Left panel with the rib that holds the servo down."""
    y = SERVO_Y
    return left(_panel()) + span(SERVO_X - SERVO_D / 4, SERVO_FACE_X - WALL - RUN, y, y + WALL,
                                 SERVO_Z + SERVO_H / 2 + FIT / 2, LEDGE_Z)


# ----------------------------------------------------------------------------------- wheel guards
def guard_r():
    """1.5 mm clear polycarbonate wheel guard, laser cut."""
    y0 = POD_Y0
    pts = [(y0, GUARD_Z0), (GUARD_Y1_BOT, GUARD_Z0), (GUARD_Y1_TOP, GUARD_Z1), (y0, GUARD_Z1)]
    plate = profile(pts, HALF_W, HALF_W + GUARD_T)
    for y in GUARD_SCREW_Y:
        for z in GUARD_SCREW_Z:
            plate -= x_cyl(M2_CLEAR, HALF_W - EPS, HALF_W + GUARD_T + EPS, y, z)
    return plate


def guard_l():
    return left(guard_r())


# ---------------------------------------------------------------------------------------- lifter
def arm_r():
    """Square lift arm: pivot lug at the rear, nose cut to the scoop angle."""
    x0, x1 = ARM_X - ARM_W / 2, ARM_X + ARM_W / 2
    a = math.radians(SCOOP_DEG)
    drop = ARM_NOSE_T / math.cos(a)
    y_top = SCOOP_EDGE_Y - (ARM_TOP_Z - SCOOP_EDGE_Z) / math.tan(a)
    y_bot = SCOOP_EDGE_Y - (ARM_BOT_Z + drop - SCOOP_EDGE_Z) / math.tan(a)
    side = [(ARM_Y0, PIVOT_Z), (LUG_Y1, PIVOT_Z), (LUG_Y1, ARM_BOT_Z), (y_bot, ARM_BOT_Z),
            (ARM_NOSE_Y - ARM_NOSE_T * math.sin(a), scoop_under_z(ARM_NOSE_Y) - ARM_NOSE_T * math.cos(a)),
            (ARM_NOSE_Y, scoop_under_z(ARM_NOSE_Y)), (y_top, ARM_TOP_Z), (ARM_Y0, ARM_TOP_Z)]
    arm = profile(side, x0, x1)
    arm = bd.fillet(arm.edges().sort_by_distance((ARM_X, LUG_Y1, ARM_BOT_Z))[0], ROOT_R) + x_cyl(2 * LUG_R, x0, x1, PIVOT_Y, PIVOT_Z)
    arm -= x_cyl(PIVOT_D + FIT, x0 - EPS, x1 + EPS, PIVOT_Y, PIVOT_Z)
    for z in PLATE_SCREW_Z:
        arm -= bd.Pos(ARM_X, ARM_Y0, z) * bd.Rot(90, 0, 0) * insert_bore(tail=2 * RUN)      # the M2x8 reaches past the insert
    for s in SCOOP_SCREW_S:
        arm -= on_scoop(s, ARM_X) * bd.Pos(0, 0, -SCOOP_T) * insert_bore()
    return arm


def arm_l():
    return left(arm_r())


def rear_plate():
    """Black cross plate behind the body: a tab on each arm, a low bar and two knuckles for the link bolt."""
    y0, y1 = ARM_Y0 - PLATE_T, ARM_Y0
    tab = PLATE_HALF_W - ARM_W
    shoulder = tab - (PLATE_Z1 - PLATE_BAR_Z1)
    half = [(0, PLATE_Z0), (PLATE_HALF_W, PLATE_Z0), (PLATE_HALF_W, PLATE_Z1), (tab, PLATE_Z1),
            (shoulder, PLATE_BAR_Z1), (0, PLATE_BAR_Z1)]
    face = bd.Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * bd.Polygon(*half, align=None)
    plate = both(bd.extrude(face, y1 - y0, dir=(0, 1, 0)))
    for x0, x1 in knuckle_spans():
        plate += x_cyl(KNUCKLE_D, x0, x1, KNUCKLE_Y, KNUCKLE_Z)
        plate += span(x0, x1, y0, y1, PLATE_BAR_Z1 - WALL, KNUCKLE_Z)
    plate -= x_cyl(PIN_D + FIT, -PLATE_HALF_W, PLATE_HALF_W, KNUCKLE_Y, KNUCKLE_Z)
    for x in (-ARM_X, ARM_X):
        for z in PLATE_SCREW_Z:
            plate -= y_cyl(M2_CLEAR, y0 - EPS, y1 + EPS, x, z)
    return plate


def knuckle_spans():
    """X ranges of the two knuckles either side of the link."""
    a = LINK_W / 2 + KNUCKLE_GAP
    return (LINK_X - a - KNUCKLE_T, LINK_X - a), (LINK_X + a, LINK_X + a + KNUCKLE_T)


def scoop():
    """1.5 mm clear polycarbonate scoop: one flat laser-cut sheet lying on the arm noses at 31 degrees."""
    half = [(0, 0), (SCOOP_HALF_W, 0), (SCOOP_HALF_W, SCOOP_L - SCOOP_CORNER_L), (SCOOP_REAR_HALF_W, SCOOP_L), (0, SCOOP_L)]
    pts = half + [(-x, y) for x, y in reversed(half[1:-1])]
    flat = bd.extrude(bd.Polygon(*pts, align=None), SCOOP_T, dir=(0, 0, -1))
    for x in (-ARM_X, ARM_X):
        for s in SCOOP_SCREW_S:
            flat -= z_cyl(M2_CLEAR, -SCOOP_T - EPS, EPS, x, s)
    y, z = scoop_point(0, SCOOP_T)
    return bd.Pos(0, y, z) * bd.Rot(-SCOOP_DEG, 0, 0) * bd.Rot(0, 0, 180) * flat


def link():
    """Black push link from the knuckles over the channel, bent down to the servo horn."""
    x0, x1 = LINK_X - LINK_W / 2, LINK_X + LINK_W / 2
    h = LINK_H / 2
    top = [(KNUCKLE_Y, KNUCKLE_Z + h), (LINK_BEND_Y, KNUCKLE_Z + h), (HORN_TIP[0] + h, HORN_TIP[1] + h / 2)]
    low = [(HORN_TIP[0] - h, HORN_TIP[1] - h / 2), (LINK_BEND_Y - h, KNUCKLE_Z - h), (KNUCKLE_Y, KNUCKLE_Z - h)]
    bar = profile(top + low, x0, x1)
    bar += x_cyl(LINK_H + WALL, x0, x1, *KNUCKLE) + x_cyl(LINK_H, x0, x1, *HORN_TIP)
    return bar - x_cyl(PIN_D + FIT, x0 - EPS, x1 + EPS, *KNUCKLE) - x_cyl(HORN_PIN_D + FIT, x0 - EPS, x1 + EPS, *HORN_TIP)


def horn():
    """White single-arm servo horn."""
    x0, x1 = HORN_X - HORN_T / 2, HORN_X + HORN_T / 2
    root, tip = 3.5, 2.6
    blade = profile([(HORN_Y, HORN_Z - root), (HORN_TIP[0], HORN_Z - tip), (HORN_TIP[0], HORN_Z + tip), (HORN_Y, HORN_Z + root)], x0, x1)
    blade += x_cyl(2 * root, x0, x1, HORN_Y, HORN_Z) + x_cyl(2 * tip, x0, x1, *HORN_TIP)
    return blade - x_cyl(HORN_PIN_D, x0 - EPS, x1 + EPS, *HORN_TIP)


# ------------------------------------------------------------------------------------------- pins
def pivot_pin_r():
    return x_cyl(PIVOT_D, SLOT_X0 - WALL, SLOT_X1 + WALL, PIVOT_Y, PIVOT_Z)


def pivot_pin_l():
    return left(pivot_pin_r())


def horn_pin():
    return x_cyl(HORN_PIN_D, HORN_X - HORN_T / 2, LINK_X + LINK_W / 2, *HORN_TIP)


def link_pin():
    (a, _), (_, b) = knuckle_spans()
    return x_cyl(PIN_D, a, b, *KNUCKLE)


PARTS = {f.__name__: f for f in (tub, panel_l, panel_r, guard_l, guard_r, arm_l, arm_r, rear_plate, scoop, link, horn,
                                 pivot_pin_l, pivot_pin_r, horn_pin, link_pin)}
