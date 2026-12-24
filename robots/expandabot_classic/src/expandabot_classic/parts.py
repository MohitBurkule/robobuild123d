"""Expandabot Classic CAD part builders (build123d).

Each part is built in its own local frame and placed in spec.json by at/rot.
"""
import math

import build123d as bd

from robot import catalog
from robot.cad import bay as bay_lib

from .params import *  # noqa: F401,F403

_CAT_CACHE = {}


def catalog_solid(cid):
    if cid not in _CAT_CACHE:
        _CAT_CACHE[cid] = hw._solid(cid)
    return _CAT_CACHE[cid]


def mirror_x(shape):
    return shape.mirror(bd.Plane.YZ)


def x_cyl(r, h):
    return bd.Cylinder(r, h, rotation=(0, 90, 0))


def x_prism(pts, width, x=0.0):
    """Outline of (y, z) points, `width` thick along X, centred on `x`."""
    return bd.Pos(x - width / 2, 0, 0) * bd.extrude(bd.Plane.YZ * bd.Polygon(*pts, align=None), amount=width, dir=(1, 0, 0))


def screw_hole(t):
    return bd.Cylinder(SCREW_CLEAR_D / 2, t + 2 * EPS)


def _fillet_edges(solid, r, pred):
    edges = pred(solid)
    return bd.fillet(edges, radius=r) if edges else solid


# --------------------------------------------------------------------------------------------------------- poses
def motor_pose(left):
    s = 1 if left else -1
    yaw = 0.0 if left else 180.0
    return bd.Pos(s * (MOTOR_ROOT_X - MOTOR_SHAFT["at"][0]), WHEEL_Y, AXLE_Z) * bd.Rot(0, 0, yaw)


def servo_pose():
    # Servo lying on its side, output pointing forward at the bulkhead
    return bd.Pos(SERVO_X, SERVO_Y, SERVO_Z) * bd.Rot(-90, 0, 0)


def switch_pose():
    return bd.Pos(SWITCH_X, SWITCH_Y, SWITCH_Z) * bd.Rot(0, 0, 90)


# ---------------------------------------------------------------------------------------------------------- tub
def tub():
    """Black 3D-printed chassis tub with front bulkhead, rear wheel cutouts, closed-top N10 motor pockets,
    internal bays, lid pads, side-plate insert bosses, and front corner wing hinge clevises."""
    outer = bd.Pos(0, (BODY_Y0 + BODY_Y1) / 2, TUB_Z0 + TUB_H / 2) * bd.Box(TUB_W, BODY_L, TUB_H)
    # Hollow interior leaving floor WALL, side walls WALL, rear wall WALL, front bulkhead 2*WALL
    in_w = TUB_W - 2 * WALL
    in_y0 = BODY_Y0 + WALL
    in_y1 = BODY_Y1 - 2 * WALL
    cavity = bd.Pos(0, (in_y0 + in_y1) / 2, TUB_Z0 + WALL + TUB_H / 2) * bd.Box(in_w, in_y1 - in_y0, TUB_H)
    # open slot between the motors at the rear, and a wall round it
    notch_l = TOP_REAR_NOTCH_Y1 - BODY_Y0
    slot = bd.Pos(0, BODY_Y0 + notch_l / 2, TUB_Z0 + TUB_H / 2) * bd.Box(2 * TOP_REAR_NOTCH_HALF_X, notch_l + EPS, TUB_H + 2 * EPS)
    cavity = cavity - bd.Pos(0, WALL / 2, 0) * slot - bd.Pos(0, BODY_Y0 + notch_l / 2, TUB_Z0 + TUB_H / 2) * \
        bd.Box(2 * (TOP_REAR_NOTCH_HALF_X + WALL), notch_l + 2 * WALL, 2 * TUB_H)
    cavity = _fillet_edges(cavity, CHAMFER_R, lambda b: b.edges().filter_by(bd.Axis.Z))
    body = outer - cavity - slot

    # Cut open rear wheel wells on +X and -X
    for s in (-1, 1):
        wx0 = s * (WHEEL_X - WHEEL_W / 2 - RUN_CLEAR - RUN_CLEAR / 2)
        wx1 = s * (TUB_W / 2 + CHAMFER_R + RUN_CLEAR)
        well = bd.Pos((wx0 + wx1) / 2, WHEEL_Y, TUB_Z0 + TUB_H / 2) * \
            bd.Box(abs(wx1 - wx0), WHEEL_D + 2 * RUN_CLEAR + RUN_CLEAR / 2, TUB_H + 2 * EPS)
        well = _fillet_edges(well, CHAMFER_R, lambda b: b.edges().filter_by(bd.Axis.Z))
        body = body - well

    # Closed-top N10 motor pockets on +X and -X
    for left in (True, False):
        s = 1 if left else -1
        # Carve motor pocket (U-channel open on +Z for top-down drop-in, covered by top_panel)
        bx0 = s * MOTOR_INNER_X
        bx1 = s * (WHEEL_X - WHEEL_W / 2 - RUN_CLEAR)
        m_blk_h = AXLE_Z - TUB_Z0 + MOTOR_ENV_Z
        m_blk = bd.Pos((bx0 + bx1) / 2, WHEEL_Y, TUB_Z0 + m_blk_h / 2) * \
            bd.Box(abs(bx1 - bx0), 2 * (MOTOR_ENV_Y + WALL), m_blk_h)
        body = body + m_blk
        mx0 = s * (MOTOR_INNER_X - MOTOR_FIT)
        mx1 = s * MOTOR_ROOT_X
        m_cav = bd.Pos((mx0 + mx1) / 2, WHEEL_Y, AXLE_Z + MOTOR_ENV_Z / 2) * \
            bd.Box(abs(mx1 - mx0), 2 * (MOTOR_ENV_Y + MOTOR_FIT), 3 * MOTOR_ENV_Z)
        body = body - m_cav
        shaft_r = MOTOR_SHAFT["dia"] / 2 + RUN_CLEAR / 2
        shaft_bore = bd.Pos(s * (WHEEL_X - WHEEL_W / 2 - RUN_CLEAR), WHEEL_Y, AXLE_Z) * x_cyl(shaft_r, WIRE_SLOT_H)
        shaft_slot = bd.Pos(s * (WHEEL_X - WHEEL_W / 2 - RUN_CLEAR), WHEEL_Y, (AXLE_Z + TUB_Z1) / 2) * \
            bd.Box(WIRE_SLOT_H, 2 * shaft_r - CLEAR, TUB_Z1 - AXLE_Z + EPS)
        body = body - shaft_bore - shaft_slot

    # Walls that close the electronics box under the deck's front edge
    def wall(x0, x1, y0, y1):
        return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, TUB_Z0 + TUB_H / 2) * bd.Box(x1 - x0, y1 - y0, TUB_H)
    body = body + wall(-TOP_TONGUE_HALF_X, SERVO_X - SERVO_CASE_L / 2 - CLEAR, BOX_Y1 - WALL, BOX_Y1) + \
        wall(-TOP_TONGUE_HALF_X - WALL, -TOP_TONGUE_HALF_X, TOP_BAY_Y0 - WALL, BOX_Y1) + \
        wall(-TUB_W / 2 + WALL / 2, -TOP_TONGUE_HALF_X, TOP_BAY_Y0 - WALL, TOP_BAY_Y0)

    # Front top corners slope down to the bulkhead, like the side plates
    body = body - sum((bd.Pos(s * (TUB_W - WALL) / 2, 0, 0) * front_slope(WALL + EPS) for s in (-1, 1)), start=bd.Part())

    # Lid screw pads with heat-set bores (front pads tapered underneath for support-free printing)
    for px, py in TOP_SCREWS_XY:
        pad = bd.Pos(px, py, TUB_Z0 + TUB_H / 2) * bd.Cylinder(PAD_R, TUB_H)
        bore = bd.Pos(px, py, TUB_Z1 - INSERT_HALF_L) * bd.Cylinder((INSERT_OD - CLEAR) / 2, INSERT_L + RUN_CLEAR)
        body = body + pad - bore

    # Side-plate insert bosses
    for s in (-1, 1):
        for sy in SIDE_SCREW_YS:
            boss = bd.Pos(s * (TUB_W / 2 - SIDE_BOSS_L / 2), sy, SIDE_SCREW_Z) * x_cyl(SIDE_BOSS_R, SIDE_BOSS_L)
            bore = bd.Pos(s * (TUB_W / 2 - INSERT_HALF_L), sy, SIDE_SCREW_Z) * x_cyl((INSERT_OD - CLEAR) / 2, INSERT_L + RUN_CLEAR)
            body = body + boss - bore

    # Switch tray under -X deck
    tray_h = SWITCH_Z - SW_TRAY_DZ + SW_TRAY_H / 2 - TUB_Z0         # stands on the floor
    sw_tray = bd.Pos(SWITCH_X, SWITCH_Y, TUB_Z0 + tray_h / 2) * bd.Box(SW_TRAY_W, SW_TRAY_L, tray_h)
    sw_cut = bd.Pos(SWITCH_X, SWITCH_Y, SWITCH_Z) * bd.Box(SW_CUT_W, SW_CUT_L, SW_CUT_H)
    body = body + sw_tray - sw_cut
    # Lead slot beside the switch: its solder tabs face down onto the tray, so the leads drop into this slot
    # and leave sideways into the tub interior
    sw_lead = bd.Pos(SWITCH_X + SW_LEAD_DX, SWITCH_Y - SW_LEAD_DY, SWITCH_Z - SW_LEAD_DZ) * bd.Box(SW_LEAD_W, SW_LEAD_L, SW_LEAD_H)
    body = body - sw_lead

    # Front corner wing hinge clevises (top & bottom ears bridged to tub front wall)
    for s in (-1, 1):
        px, py = s * WING_PIVOT_X, WING_PIVOT_Y
        for ez in (WING_PIVOT_Z - BRACKET_H / 2 - CLEVIS_Z_GAP, WING_PIVOT_Z + BRACKET_H / 2 + CLEVIS_Z_GAP):
            ear = bd.Pos(px, py, ez) * bd.Cylinder(CLEVIS_R, CLEVIS_T)
            bridge = bd.Pos((px + s * (TUB_W / 2 - RUN_CLEAR)) / 2, py - WALL, ez) * \
                bd.Box(abs(px - s * (TUB_W / 2 - RUN_CLEAR)) + WALL, CLEVIS_R, CLEVIS_T)
            body = body + ear + bridge
        pin_hole = bd.Pos(px, py, WING_PIVOT_Z) * bd.Cylinder(WING_PIN_D / 2 - CLEAR / 2, WING_PIN_LEN + WALL)
        body = body - pin_hole

    # Front skid pads for stable floor support polygon
    for s in (-1, 1):
        skid = bd.Pos(s * SKID_X, SKID_Y, TUB_Z0 - SKID_H / 2) * bd.Box(SKID_W, SKID_L, SKID_H)
        body = body + skid

    # Wedge hinge lugs on the bulkhead, and the window its tail passes through
    for lx in (-LUG_OUT_X, -LUG_IN_X, LUG_IN_X, LUG_OUT_X):
        lug = x_cyl(HINGE_R, LUG_W) + bd.Pos(0, -(HINGE_R + HINGE_GAP + EPS) / 2, 0) * bd.Box(LUG_W, HINGE_R + HINGE_GAP + EPS, 2 * HINGE_R)
        body = body + bd.Pos(lx, WEDGE_Y0, WEDGE_Z0) * lug
    body = body - bd.Pos(0, WEDGE_Y0, WEDGE_Z0) * x_cyl(HINGE_PIN_D / 2 - CLEAR / 4, HINGE_PIN_L + 2 * EPS)
    win_z0 = TUB_Z0 + WALL
    win_z1 = WEDGE_Z0 + TAIL_TOP + TAIL_WIN_GAP
    body = body - bd.Pos(TAIL_X, BODY_Y1 - WALL, (win_z0 + win_z1) / 2) * \
        bd.Box(TAIL_W + 2 * TAIL_WIN_GAP, 2 * WALL + 2 * EPS, win_z1 - win_z0)

    # Bevel both ends of the bulkhead underneath, with the inside corner filled so the wall stays thick
    floor_z, wall_y, w = TUB_Z0 + WALL, BODY_Y1 - 2 * WALL, BEVEL_X1 - BEVEL_X0
    fill = [(wall_y, floor_z), (wall_y, floor_z + BEVEL_FILL), (wall_y - BEVEL_FILL, floor_z)]
    bevel = [(BEVEL_Y0, TUB_Z0 - EPS), (BODY_Y1 + EPS, BEVEL_Z1), (BODY_Y1 + EPS, TUB_Z0 - EPS)]
    for s in (-1, 1):
        def bar(pts):
            return x_prism(pts, w, s * (BEVEL_X0 + BEVEL_X1) / 2)
        body = body + bar(fill) - bar(bevel)

    # Nose stud bore on front bulkhead
    body = body - bd.Pos(0, BODY_Y1 - WALL, NOSE_PIN_Z) * bd.Cylinder(NOSE_PIN_D / 2 - CLEAR / 4, PAD_FRONT_H, rotation=(90, 0, 0))
    return body


# ---------------------------------------------------------------------------------------------------- top_panel
def top_panel():
    """One-piece 1.5 mm CF T-shaped top plate with rear wheel cutouts, rear centre notch,
    open front corner bays, and elongated switch travel slot."""
    cx, cy = 0.0, (TOP_REAR_Y0 + TOP_FRONT_Y1) / 2
    pts = [
        (-TOP_X_MAX - cx, TOP_REAR_Y0 - cy),
        (-TOP_REAR_NOTCH_HALF_X - cx, TOP_REAR_Y0 - cy),
        (-TOP_REAR_NOTCH_HALF_X - cx, TOP_REAR_NOTCH_Y1 - cy),
        (TOP_REAR_NOTCH_HALF_X - cx, TOP_REAR_NOTCH_Y1 - cy),
        (TOP_REAR_NOTCH_HALF_X - cx, TOP_REAR_Y0 - cy),
        (TOP_X_MAX - cx, TOP_REAR_Y0 - cy),
        (TOP_X_MAX - cx, TOP_BAY_Y0 - cy),
        (TOP_POCKET_X1 - cx, TOP_BAY_Y0 - cy),
        (TOP_POCKET_X1 - cx, TOP_POCKET_Y - cy),
        (TOP_TONGUE_HALF_X - cx, TOP_POCKET_Y - cy),
        (TOP_TONGUE_HALF_X - cx, TOP_FRONT_Y1 - cy),
        (-TOP_TONGUE_HALF_X - cx, TOP_FRONT_Y1 - cy),
        (-TOP_TONGUE_HALF_X - cx, TOP_BAY_Y0 - cy),
        (-TOP_X_MAX - cx, TOP_BAY_Y0 - cy),
    ]
    plate = bd.Pos(0, 0, -TOP_T / 2) * bd.extrude(bd.Polygon(*pts, align=None), amount=TOP_T)

    # Rear wheel cutouts
    w_cx = (TOP_WHEEL_SLOT_X0 + TOP_WHEEL_SLOT_X1) / 2
    w_cy = (TOP_WHEEL_SLOT_Y0 + TOP_WHEEL_SLOT_Y1) / 2
    w_sx = TOP_WHEEL_SLOT_X1 - TOP_WHEEL_SLOT_X0
    w_sy = TOP_WHEEL_SLOT_Y1 - TOP_WHEEL_SLOT_Y0
    for s in (-1, 1):
        plate = plate - bd.Pos(s * w_cx - cx, w_cy - cy, 0) * bd.Box(w_sx, w_sy, TOP_T + 2 * EPS)

    # Elongated switch travel slot on -X
    top_bb = (catalog_solid(SWITCH_ID).moved(switch_pose()) &
              bd.Pos(0, 0, TOP_Z1) * bd.Box(120, 120, 2 * TOP_T)).bounding_box()
    kx = (top_bb.min.X + top_bb.max.X) / 2
    y_min = top_bb.min.Y - SW_LEVER_TRAVEL - 0.5
    y_max = top_bb.max.Y + 0.5
    ky = (y_min + y_max) / 2
    kw = (top_bb.max.X - top_bb.min.X) + 2 * CLEAR
    kl = y_max - y_min
    plate = plate - bd.Pos(kx - cx, ky - cy, 0) * bd.Box(kw, kl, TOP_T + 2 * EPS)

    # Fillet all vertical corners >= laser kerf
    plate = _fillet_edges(plate, SLOT_R, lambda p: [e for e in p.edges() if abs(e.center().Z) < SHELL_TOL])

    for px, py in TOP_SCREWS_XY:
        plate = plate - bd.Pos(px - cx, py - cy, 0) * screw_hole(TOP_T)
    return plate


def top_panel_at():
    return (0.0, (TOP_REAR_Y0 + TOP_FRONT_Y1) / 2, TUB_Z1 + TOP_T / 2)


# --------------------------------------------------------------------------------------------------- side_plates
def front_slope(width):
    """Prism above the sloped front corner, `width` thick along X, in the world frame (centred on X = 0)."""
    top, end = TUB_Z1 + EPS, BODY_Y1 - 2 * WALL
    pts = [(SLOPE_Y0, top), (SLOPE_Y1, SLOPE_Z), (end, SLOPE_Z), (end, top)]
    return x_prism(pts, width)


def _side_base():
    y0, y1, z0, z1 = SIDE_Y0, SIDE_Y1, SIDE_Z0, SIDE_Z1
    yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
    plate = bd.Pos(0, 0, 0) * bd.Box(SHEET_T, y1 - y0, z1 - z0)
    plate = _fillet_edges(plate, SIDE_R, lambda p: [e for e in p.edges() if abs(e.center().X) < SHELL_TOL and e.center().Y < 0])
    plate = plate - bd.Pos(0, -yc, -zc) * front_slope(2 * SHEET_T)
    knee = [e for e in plate.edges().filter_by(bd.Axis.X) if abs(e.center().Y + yc - SLOPE_Y1) < SHELL_TOL and abs(e.center().Z + zc - SLOPE_Z) < SHELL_TOL]
    plate = bd.fillet(knee, CHAMFER_R)
    for sy in SIDE_SCREW_YS:
        plate = plate - bd.Pos(0, sy - yc, SIDE_SCREW_Z - zc) * x_cyl(SCREW_CLEAR_D / 2, SHEET_T + 2 * EPS)
    return plate


def side_left():
    return _side_base()


def side_right():
    return mirror_x(_side_base())


def side_at(side):
    return (side * SIDE_X, (SIDE_Y0 + SIDE_Y1) / 2, (SIDE_Z0 + SIDE_Z1) / 2)


# -------------------------------------------------------------------------------------------------------- wedge
def wedge():
    """Black 3D-printed fork in the hinge frame: two deep arms, a plate across them and two tapered tips."""
    L = math.hypot(WEDGE_Y1 - WEDGE_Y0, WEDGE_Z1 - WEDGE_Z0)
    y0, y1 = WEDGE_PLATE_Y0 - WEDGE_Y0, WEDGE_PLATE_Y1 - WEDGE_Y0
    cb_y = (CROSSBAR_Y - WEDGE_Y0) / math.cos(math.radians(WEDGE_REST_DEG))
    half = [(WEDGE_ARM_IN, 0.0), (WEDGE_W0 / 2, 0.0), (WEDGE_W1 / 2, y1), (WEDGE_TIP_X_OUT, L), (WEDGE_TIP_X_IN, L), (WEDGE_NOTCH_X, y1)]
    left = [(-x, y) for x, y in reversed(half)]
    outline = half + left + [(-WEDGE_ARM_IN, y0), (WEDGE_ARM_IN, y0)]
    base = -WEDGE_T / 2
    plate = bd.Pos(0, 0, base) * bd.extrude(bd.Polygon(*outline, align=None), amount=WEDGE_T, dir=(0, 0, 1))
    plate = _fillet_edges(plate, WEDGE_WIN_R, lambda p: [e for e in p.edges().filter_by(bd.Axis.Z)
                                                       if abs(e.center().Y - y0) < SHELL_TOL])
    plate = _fillet_edges(plate, WEDGE_TIP_R, lambda p: [e for e in p.edges().filter_by(bd.Axis.Z) if abs(e.center().Y - L) < SHELL_TOL])
    for s in (-1, 1):
        arm = [(s * WEDGE_ARM_IN, 0.0), (s * WEDGE_W0 / 2, 0.0), (s * WEDGE_W1 / 2, y1), (s * WEDGE_ARM_IN, y1)]
        plate = plate + bd.Pos(0, 0, base) * bd.extrude(bd.Polygon(*arm, align=None), amount=WEDGE_ARM_T, dir=(0, 0, 1))
    plate = plate - bd.Pos(0, cb_y, CROSSBAR_Z) * x_cyl(CROSSBAR_D / 2 + BORE_FIT, WEDGE_W1 + 2 * EPS)
    # Knuckles round the hinge pin and the tail the servo horn presses on
    for s in (-1, 1):
        plate = plate + bd.Pos(s * (WEDGE_ARM_IN + WEDGE_W0 / 2) / 2, 0, 0) * x_cyl(HINGE_R, WEDGE_W0 / 2 - WEDGE_ARM_IN)
    tail_l = WEDGE_Y0 - TAIL_END_Y
    tail = bd.Pos(TAIL_X, -tail_l / 2, TAIL_TOP - TAIL_T / 2) * bd.Box(TAIL_W, tail_l, TAIL_T)
    plate = plate + bd.Rot(-WEDGE_REST_DEG, 0, 0) * tail
    return plate - x_cyl(HINGE_PIN_D / 2 + BORE_FIT, WEDGE_W0 + 2 * EPS)


def wedge_pin():
    """2 mm steel pin the wedge turns on, pressed into the four bulkhead lugs."""
    return x_cyl(HINGE_PIN_D / 2, HINGE_PIN_L)


def crossbar():
    """Brushed steel crossbar spanning the wedge window."""
    return x_cyl(CROSSBAR_D / 2, CROSSBAR_L)


# ----------------------------------------------------------------------------------------------- wings & brackets
def bracket_left():
    """Dark-grey printed corner hinge bracket in hinge frame (pivot at (0,0,0), arm along +Y)."""
    arm = bd.Pos(0, BRACKET_L / 2, 0) * bd.Box(BRACKET_W, BRACKET_L, BRACKET_H)
    hub = bd.Cylinder(BRACKET_W / 2, BRACKET_H)
    blk = arm + hub
    blk = blk - bd.Cylinder(WING_PIN_D / 2 + 0.2, BRACKET_H + 2 * EPS)
    for dy in WING_SCREW_DYS:
        blk = blk - bd.Pos(0, dy, 0) * x_cyl((INSERT_OD - CLEAR) / 2, BRACKET_W + 2 * EPS)
    return blk


def bracket_right():
    return mirror_x(bracket_left())


def wing_left():
    """Pale-mint G10/PC expanding wing bolted to bracket_left (hinge frame)."""
    pts = [
        (WING_ROOT_Y, 0.0),
        (WING_LEN, 0.0),
        (WING_LEN - WING_TIP_CHAMFER, -WING_H),
        (WING_ROOT_Y, -WING_H),
    ]
    # Plane.YZ * Polygon extrudes in -X, so start at BRACKET_W / 2 + WING_GAP + WING_T
    blade = bd.Pos(BRACKET_W / 2 + WING_GAP + WING_T, 0, WING_H / 2) * \
        bd.extrude(bd.Plane.YZ * bd.Polygon(*pts, align=None), amount=WING_T)
    for dy in WING_SCREW_DYS:
        blade = blade - bd.Pos(BRACKET_W / 2 + WING_GAP + WING_T / 2, dy, 0) * x_cyl(SCREW_CLEAR_D / 2, WING_T + 2 * EPS)
    return blade


def wing_right():
    return mirror_x(wing_left())


def hinge_pin():
    return bd.Cylinder(WING_PIN_D / 2, WING_PIN_LEN)


def horn():
    """White printed servo horn: hub on the output (axis Y), arm along -X, round tip that presses the wedge's tail."""
    def disc(r, t):
        return bd.Cylinder(r, t, rotation=(90, 0, 0))
    arm_y = HORN_HUB_L - HORN_T / 2
    hub = bd.Pos(0, HORN_HUB_L / 2, 0) * disc(HORN_HUB_R, HORN_HUB_L)
    arm = bd.Pos(-HORN_LEN / 2, arm_y, 0) * bd.Box(HORN_LEN, HORN_T, HORN_W)
    return hub + arm + bd.Pos(-HORN_LEN, arm_y, 0) * disc(HORN_TIP_R, HORN_T)


def nose_pin():
    """White front bulkhead nose stud."""
    return bd.Cylinder(NOSE_PIN_D / 2, NOSE_PIN_L, rotation=(90, 0, 0))


# ------------------------------------------------------------------------------------------------------- wheels
def _wheel_base():
    """Grooved grey TPU rear wheel with 12 radial tread notches and N10 D-bore."""
    w = bd.Cylinder(WHEEL_D / 2, WHEEL_W, rotation=(0, 90, 0))
    for i in range(WHEEL_NOTCHES):
        a = 2 * math.pi * i / WHEEL_NOTCHES
        ny = (WHEEL_D / 2) * math.cos(a)
        nz = (WHEEL_D / 2) * math.sin(a)
        notch = bd.Pos(0, ny, nz) * bd.Rot(math.degrees(a), 0, 0) * bd.Box(WHEEL_W + 2 * EPS, 2 * WHEEL_NOTCH_D, WHEEL_NOTCH_W)
        w = w - notch
    # D-bore matching the N10 3 mm D-shaft (flat 0.5 mm deep): the flat carries drive torque
    shaft_r = MOTOR_SHAFT["dia"] / 2
    bore_r = shaft_r + BORE_FIT
    top = shaft_r - D_FLAT
    bore = x_cyl(bore_r, WHEEL_W + 2 * EPS) & \
        bd.Pos(0, 0, top - bore_r) * bd.Box(WHEEL_W + 2 * EPS, 2 * bore_r + EPS, 2 * bore_r)
    return w - bore


def wheel_left():
    return _wheel_base()


def wheel_right():
    return mirror_x(_wheel_base())


def mass_g(made):
    cat_ids = [DRIVE_MOTOR_ID] * 2 + [SERVO_ID, BATTERY_ID, ESC_ID, SWITCH_ID]
    m = sum(catalog.find(c).mass_g for c in cat_ids)
    rho = {"print": catalog.density(PRINT_MAT), "petg": catalog.density(WEDGE_MAT), "sheet": catalog.density(SHEET_MAT),
           "cf": catalog.density(TOP_MAT) or 1.55, "tyre": catalog.density("tpu"), "steel": 7.85}
    for _name, (solid, kind) in made.items():
        m += solid.volume / 1000.0 * rho[kind]
    return m
