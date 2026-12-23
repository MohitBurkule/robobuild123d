"""Wendsleydale made parts (build123d), all modelled in the robot frame at rest."""
import math

import build123d as bd

from .params import *  # noqa: F401,F403


# ------------------------------------------------------------------------------------------------------- helpers
def mirror_x(s):
    return s.mirror(bd.Plane.YZ)


def slab(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def poly_yz(pts, x0, x1):
    """Closed (y, z) polygon extruded from x0 to x1."""
    f = bd.make_face(bd.Polyline(*[(x0, y, z) for y, z in pts], close=True))
    return bd.Solid.extrude(f.face(), bd.Vector(x1 - x0, 0, 0))


def rod_x(r, x0, x1, y, z):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Cylinder(r, x1 - x0, rotation=(0, 90, 0))


def normal_rod(r, x, y, up, down):
    """Cylinder square to the lid surface at (x, y): from `up` above to `down` below its top face."""
    return bd.Pos(x, y, lid_top(y)) * bd.Rot(-lid_slope(y), 0, 0) * bd.Pos(0, 0, (up - down) / 2) * \
        bd.Cylinder(r, up + down)


def sector(r0, r1, a0, a1, x0, x1):
    """Annular sector about the axle, angles in degrees from +y."""
    mid = (a0 + a1) / 2
    p = {(r, a): (x0, *on_circle(AXLE_Y, AXLE_Z, r, a)) for r in (r0, r1) for a in (a0, mid, a1)}
    f = bd.make_face(bd.Wire([
        bd.Line(p[r0, a0], p[r1, a0]), bd.ThreePointArc(p[r1, a0], p[r1, mid], p[r1, a1]),
        bd.Line(p[r1, a1], p[r0, a1]), bd.ThreePointArc(p[r0, a1], p[r0, mid], p[r0, a0])]))
    return bd.Solid.extrude(f.face(), bd.Vector(x1 - x0, 0, 0))


def lid_line(drop=0.0, y0=LID_REAR[0], y1=LID_FRONT[0]):
    """Lid top line lowered square to each slope by `drop`: [(y, z)...] rear to front."""
    dr, df = (drop / math.cos(math.radians(a)) for a in (REAR_SLOPE, FRONT_SLOPE))
    tr, tf = (math.tan(math.radians(a)) for a in (REAR_SLOPE, FRONT_SLOPE))
    zc = LID_CREASE[1]
    yc = -(df - dr) / (tf - tr)
    return [(y0, zc - dr - y0 * tr), (yc, zc - dr - yc * tr), (y1, zc - df - y1 * tf)]


def round_edges(s, r, pick):
    e = [x for x in s.edges() if pick(x)]
    return bd.fillet(e, r) if e else s


def along_x(e):
    return e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0).X) > 1 - FIT


def along_z(e):
    return e.geom_type == bd.GeomType.LINE and abs(e.tangent_at(0).Z) > 1 - FIT


# ------------------------------------------------------------------------------------------------------- chassis
def _house_profile(x0, x1):
    y0, z0, z1 = HOUSE_REAR, HOUSE_Z0, HOUSE_TOP
    s = poly_yz([(EAR_FRONT, z0), (y0, z0), (y0, z1), (EAR_FRONT, z1)], x0, x1)
    s = round_edges(s, HOUSE_R_TOP, lambda e: along_x(e) and e.center().Y < y0 + FIT and e.center().Z > z1 - FIT)
    return round_edges(s, HOUSE_R_LOW, lambda e: along_x(e) and e.center().Y < y0 + FIT and e.center().Z < z0 + FIT)


def _under_lid(s):
    """Trim a solid to stay below the lids."""
    line = lid_line(SKIN, EAR_FRONT, TUB_FRONT)
    return s & poly_yz([(EAR_FRONT, 0), *line, (TUB_FRONT, 0)], -CUT, CUT)


def _half_tub():
    """Right half: side bay, wheel-well wall, housing side with motor pocket and ear."""
    bay = slab(0, SIDE_X, WELL_Y, TUB_FRONT, HOUSE_Z0, CUT)
    bay += slab(0, HOUSE_X, EAR_FRONT, WELL_Y + WALL, HOUSE_Z0, CUT)
    room = slab(BAY_X + WALL, SIDE_X - WALL, WELL_Y + WALL, TUB_FRONT - WALL, FLOOR_Z, CUT)
    room = round_edges(room, R_IN, along_z)
    channel = slab(-BAY_X, BAY_X, HOUSE_REAR + WALL, TUB_FRONT - WALL, FLOOR_Z, CUT)
    neck = slab(-CUT, HOUSE_X - WALL, EAR_FRONT, WELL_Y + 2 * WALL, FLOOR_Z, CUT)
    bay = _under_lid(bay - room - channel - neck)

    house = _house_profile(0, HOUSE_X) - channel
    house -= slab(-FIT, EAR_X0, HOUSE_REAR - WALL, HOUSE_REAR + 2 * WALL, WINDOW_Z, CUT)

    # motor pocket block, open outboard; the can back butts on a stop with a wire slot
    x0, x1 = MOTOR_X - MOTOR_BACK - FIT, MOTOR_X + MOTOR_FACE
    hw, hh = MOTOR_W / 2 + MOTOR_WALL, MOTOR_H / 2 + MOTOR_WALL
    block = slab(x0 - MOTOR_WALL, HOUSE_X + MOTOR_WALL, AXLE_Y - hw, AXLE_Y + hw, HOUSE_Z0, AXLE_Z + hh)
    s = bay + house + block
    s -= slab(x0, x1, AXLE_Y - MOTOR_W / 2, AXLE_Y + MOTOR_W / 2, AXLE_Z - MOTOR_H / 2, AXLE_Z + MOTOR_H / 2)
    s -= slab(x0 - 2 * MOTOR_WALL, x0 + WALL, AXLE_Y - MOTOR_W / 3, AXLE_Y + MOTOR_W / 3, AXLE_Z - MOTOR_H / 3, CUT)
    return s


def _half_bosses(s):
    """Screw bosses and pilots of the lids and the side plate."""
    bay = slab(0, SIDE_X, WELL_Y, TUB_FRONT, HOUSE_Z0, CUT)
    side, top = (*PLATE_SCREWS, *GUARD_SCREWS), (*LID_SCREWS, *PAD_SCREWS)
    for y, z in side:
        s += _under_lid(rod_x(BOSS_OD / 2, SIDE_X - SCREW_L, SIDE_X, y, z)) & bay
    for x, y in top:
        s += _under_lid(normal_rod(BOSS_OD / 2, x, y, 0, SCREW_L + WALL)) & bay
    for y, z in side:
        s -= rod_x(SCREW_PILOT / 2, SIDE_X - SCREW_L + WALL / 2, SIDE_X + WALL, y, z)
    for x, y in top:
        s -= normal_rod(SCREW_PILOT / 2, x, y, SKIN, SCREW_L + FIT)
    return s


def _half_ear(s):
    """Hinge bore, fender socket and the ledge the servo cap sits on."""
    s -= rod_x(PIN_D / 2, EAR_X0 - WALL, HOUSE_X + WALL, HINGE_Y, HINGE_Z)
    s -= rod_x(FEND_PEG_D / 2 + FIT, HOUSE_X - FEND_PEG_L - FIT, HOUSE_X + WALL, *FEND_PEG)
    s -= slab(-FIT, CAP_X + FIT, CAP_Y0 - FIT, CAP_WING_Y1 + FIT, SERVO_TOP, CUT)
    return s - bd.Pos(*CAP_SCREW, HOUSE_TOP - SCREW_L / 2) * bd.Cylinder(SCREW_PILOT / 2, SCREW_L + 2 * FIT)


def _fence(at, length, width):
    """Low printed frame round a pack lying lengthwise on the floor, notched at both ends for its leads."""
    x, y, _ = at
    hx, hy = width / 2 + FIT, length / 2 + FIT
    t, z0 = FENCE_T, FLOOR_Z - FLOOR_T / 2
    s = slab(x - hx - t, x + hx + t, y - hy - t, y + hy + t, z0, FLOOR_Z + FENCE_H)
    s -= slab(x - hx, x + hx, y - hy, y + hy, FLOOR_Z, CUT)
    s -= slab(x - width / 4, x + width / 4, -CUT, CUT, FLOOR_Z, CUT)
    return s & slab(-SIDE_X, SIDE_X, WELL_Y, TUB_FRONT, HOUSE_Z0, CUT)


def chassis():
    half = _half_ear(_half_bosses(_half_tub()))
    s = half + mirror_x(half)
    # servo cradle: a rib under the case and a post behind the front mounting ear
    x1 = TAB_X
    x0 = x1 - SCREW_L + TAB_T - WALL / 2
    y1 = SERVO_Y + SERVO_L / 2
    z0 = FLOOR_Z - FLOOR_T / 2
    s += slab(-WALL, WALL, HOUSE_REAR + WALL / 2, y1, z0, SERVO_BOT)
    s += slab(x0, x1, y1 + FIT, SERVO_Y + TAB_HALF, z0, SERVO_TOP - WALL)
    s -= rod_x(SCREW_PILOT / 2, x0 + WALL / 2, x1 + WALL, SERVO_Y + TAB_HOLE, HINGE_Z)
    s += _fence(BAT, BAT_L, BAT_W) + _fence(ESC, ESC_L, ESC_W)
    # wires cross the channel through the bay walls
    return s - slab(-BAY_X - 2 * WALL, BAY_X + 2 * WALL, WIRE_Y0, WIRE_Y1, FLOOR_Z + WALL, WIRE_Z1)


# ------------------------------------------------------------------------------------------------------- flipper
def _arm_solid(half_x, drop, bottom):
    """Region between the arm's top line lowered by `drop` and the (y, z) polyline `bottom` (front to rear)."""
    pt = lambda p: (-half_x, p[0], p[1] - drop)  # noqa: E731
    a, m, b, q, e = (pt(p) for p in (*HUMP, ARM_LOW, (TEE_Y0, TEE_BACK_Z)))
    low = bd.Polyline(e, *[(-half_x, *p) for p in bottom], a)
    f = bd.make_face(bd.Wire([bd.ThreePointArc(a, m, b), bd.Line(b, q), bd.Line(q, e), *low.edges()]))
    return bd.Solid.extrude(f.face(), bd.Vector(2 * half_x, 0, 0))


def flipper():
    """One print: hump over the servo, straight arm between the lids, full-width front plate with two lips."""
    s = _arm_solid(ARM_X, 0, ARM_UNDER) - _arm_solid(CHEEK_X, SKIN, ((TEE_Y0, -CUT), (HUMP[0][0], -CUT)))
    s -= slab(-CHEEK_X, CHEEK_X, -CUT, HUMP[0][0], 0, CUT)
    s += rod_x(HUB_R_ARM, -ARM_X, ARM_X, HINGE_Y, HINGE_Z) - slab(-CHEEK_X, CHEEK_X, -CUT, 0, 0, CUT)
    # front plate: a thin wedge from the lid line down to the lip
    tee = poly_yz([(TEE_Y0, TEE_Z0), (TEE_Y1, TEE_Z0), (TEE_Y1, TEE_Z0 + LIP_T), (TEE_Y0, TEE_BACK_Z)], -TEE_X, TEE_X)
    s += tee - poly_yz(TEE_HOLLOW, -TEE_X + RIB_T, TEE_X - RIB_T)
    lip = slab(TAB_FRONT_X - TAB_FRONT_W / 2, TAB_FRONT_X + TAB_FRONT_W / 2, TEE_Y1 - WALL, TEE_Y1 + TAB_FRONT_L,
               TEE_Z0, TEE_Z0 + LIP_T)
    s += lip + mirror_x(lip)
    s -= rod_x(PIN_D / 2 + FIT, -CUT, CUT, HINGE_Y, HINGE_Z)
    return s - _horn(FIT / 3)


def _horn(grow=0.0):
    x0, x1 = HORN_X0 - grow, HORN_X1 + grow
    w = HORN_W / 2 + grow
    y1 = HINGE_Y + HORN_L - HORN_W / 2
    s = rod_x(HORN_R + grow, x0, x1, HINGE_Y, HINGE_Z) + slab(x0, x1, HINGE_Y, y1, HINGE_Z - w, HINGE_Z + w)
    return s + rod_x(w, x0, x1, y1, HINGE_Z)


def horn():
    return _horn()


def hinge_pin_r():
    x0 = HORN_X1 + FIT
    return rod_x(PIN_D / 2, x0, x0 + PIN_L, HINGE_Y, HINGE_Z)


def servo_cap():
    """Cross bar between the ears: closes the rear and holds the servo down."""
    s = slab(-CAP_X, CAP_X, CAP_Y0, CAP_WING_Y1, SERVO_TOP, HOUSE_TOP)
    s += slab(-CAP_IN_X, CAP_IN_X, CAP_WING_Y1 - WALL, CAP_Y1, SERVO_TOP, HOUSE_TOP)
    s &= _house_profile(-CUT, CUT)
    hole = bd.Pos(*CAP_SCREW, HOUSE_TOP) * bd.Cylinder(SCREW_CLR / 2, CUT / 4)
    return s - hole - mirror_x(hole)


# --------------------------------------------------------------------------------------------------- lids and pads
def _lid():
    s = poly_yz([*lid_line(), *reversed(lid_line(SKIN))], LID_X0, LID_X1)
    for x, y in (*LID_SCREWS, *PAD_SCREWS):
        s -= normal_rod(SCREW_CLR / 2, x, y, SKIN, 2 * SKIN)
    return s


def _keeper(x, z_top):
    """Rib under a lid that ends just above the pack on the floor."""
    return slab(x - KEEP_L / 2, x + KEEP_L / 2, KEEP_Y, KEEP_Y + KEEP_T, z_top + FIT, lid_top(KEEP_Y) - SKIN / 2)


def switch_pose():
    """Flange flat against the underside of the right lid, lever up through it."""
    a = lid_slope(SWITCH_Y)
    return bd.Pos(SWITCH_X, SWITCH_Y, lid_top(SWITCH_Y)) * bd.Rot(-a, 0, 0) * bd.Pos(0, 0, -SKIN - SW_FLANGE[2])


def lid_l():
    return mirror_x(_lid() + _keeper(-BAT[0], BAT[2] + BAT_H / 2))


def lid_r():
    """Right lid: keeper rib for the ESC, socket and lever slot for the power switch."""
    fl, fw, fz = SW_FLANGE
    sock = bd.Pos(0, 0, fz - SW_BODY[1] / 2) * (
        bd.Box(fl + 2 * WALL, fw + 2 * WALL, SW_BODY[1] + SKIN) - bd.Box(fl, fw, CUT))
    slot = bd.Pos(0, 0, fz) * bd.Box(2 * (SW_LEVER[2] + SW_LEVER[0] / 2 + 2 * FIT), SW_LEVER[1] + 4 * FIT, 3 * SKIN)
    return _lid() + _keeper(ESC[0], ESC[2] + ESC_H / 2) + switch_pose() * sock - switch_pose() * slot


def pad_r():
    y1 = LID_FRONT[0]
    y0 = y1 - PAD_L * math.cos(math.radians(FRONT_SLOPE))
    up = PAD_T / math.cos(math.radians(FRONT_SLOPE))
    s = poly_yz([(y1, lid_top(y1)), (y0, lid_top(y0)), (y0, lid_top(y0) + up), (y1, lid_top(y1) + up)], LID_X0, LID_X1)
    for x, y in PAD_SCREWS:
        s -= normal_rod(SCREW_CLR / 2, x, y, 2 * PAD_T, SKIN)
    return s


# -------------------------------------------------------------------------------------- clear plates, guards, fenders
def side_plate_r():
    pts = [(TIP_Y, TIP_Z), (PLATE_SHOULDER_Y, PLATE_TOP_Z), (PLATE_REAR_Y, PLATE_TOP_Z), (PLATE_REAR_Y, PLATE_Z0),
           (TUB_FRONT, PLATE_Z0)]
    s = poly_yz(pts, PLATE_IN, PLATE_OUT)
    for (y, z), r in zip(pts, (TIP_R, PLATE_R_TOP, PLATE_R_TOP, PLATE_R_LOW)):
        s = round_edges(s, r, lambda e: along_x(e) and math.hypot(e.center().Y - y, e.center().Z - z) < FIT)
    for y, z in (*PLATE_SCREWS, *GUARD_SCREWS, *FEND_SCREWS):
        s -= rod_x(SCREW_CLR / 2, PLATE_IN - WALL, PLATE_OUT + WALL, y, z)
    return s


def guard_r():
    x0, x1 = PLATE_OUT, PLATE_OUT + GUARD_T
    s = sector(GUARD_R - GUARD_W / 2, GUARD_R + GUARD_W / 2, -GUARD_A, GUARD_A, x0, x1)
    for y, z in GUARD_SCREWS:
        s += rod_x(GUARD_BOSS_R, x0, x1, y, z)
    for y, z in GUARD_SCREWS:
        s -= rod_x(SCREW_CLR / 2, x0 - WALL, x1 + WALL, y, z)
    return s


def fender_r():
    s = round_edges(sector(FEND_R0, FEND_R1, FEND_A0, FEND_A1, HOUSE_X + FIT, PLATE_IN), R_IN, along_x)
    s += rod_x(FEND_PEG_D / 2, HOUSE_X - FEND_PEG_L, HOUSE_X + WALL, *FEND_PEG)
    for y, z in FEND_SCREWS:
        s -= rod_x(SCREW_PILOT / 2, PLATE_IN - SCREW_L + PLATE_T - FIT, PLATE_IN + WALL, y, z)
    return s


# -------------------------------------------------------------------------------------------------------- wheels
def _axle(r, x0, x1):
    return rod_x(r, x0, x1, AXLE_Y, AXLE_Z)


def hub_r():
    """Cup hub: the ring reaches back over the gearbox, the web sits outboard of it."""
    s = _axle(HUB_R, TYRE_X0, HUB_X1) - _axle(HUB_R - HUB_WALL, TYRE_X0 - WALL, WEB_X0)
    s -= _axle(HUB_R - HUB_WALL, WEB_X1, HUB_X1 + WALL)
    s += _axle(BOSS_R, WEB_X0, HUB_X1)
    for a in (0, 180):
        s -= rod_x(SPOKE_HOLE_R, WEB_X0 - WALL, HUB_X1, *on_circle(AXLE_Y, AXLE_Z, SPOKE_R, a))
    bore = _axle(SHAFT_D / 2 + FIT / 3, WEB_X0 - WALL, HUB_X1 + WALL)
    return s - (bore & slab(0, CUT, -CUT, CUT, 0, AXLE_Z + SHAFT_FLAT + FIT / 3))


def tyre_r():
    s = round_edges(_axle(WHEEL_R, TYRE_X0, TYRE_X1), GROOVE_W, lambda e: e.geom_type == bd.GeomType.CIRCLE)
    s -= _axle(HUB_R, TYRE_X0 - WALL, TYRE_X1 + WALL)
    pitch = (TYRE_X1 - TYRE_X0) / (GROOVES + 1)
    for i in range(GROOVES):
        x = TYRE_X0 + (i + 1) * pitch
        s -= _axle(CUT, x - GROOVE_W / 2, x + GROOVE_W / 2) - _axle(WHEEL_R - GROOVE_D, x - GROOVE_W, x + GROOVE_W)
    return s


RIGHT = {"pad": pad_r, "side_plate": side_plate_r, "guard": guard_r, "fender": fender_r, "hub": hub_r,
         "tyre": tyre_r, "hinge_pin": hinge_pin_r}
PARTS = {"chassis": chassis, "flipper": flipper, "horn": horn, "servo_cap": servo_cap, "lid_r": lid_r,
         "lid_l": lid_l}
for _n, _f in RIGHT.items():
    PARTS[f"{_n}_r"] = _f
    PARTS[f"{_n}_l"] = (lambda f: lambda: mirror_x(f()))(_f)
