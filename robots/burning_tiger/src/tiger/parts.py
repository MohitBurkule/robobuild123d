"""Printed / cut parts of Burning Tiger, each built in the robot frame (assembled position). Sizes live in params.py."""
from functools import partial
from math import cos, degrees, pi, sin

from build123d import (
    Align, Axis, Box, Circle, Cone, Cylinder, Polygon, Pos, Rectangle, Rot, SlotCenterToCenter, extrude, fillet,
)

from robot.cad.parts_lib import hull_yz, rod_x as cyl_x, rod_y as cyl_y, rod_z as cyl_z, side_profile as yz, total

from robot.cad import rounding
from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Press, Rails, ServoSeat, Shell, Stop
from robot.cad.rounding import near

from . import params as P

ease = partial(rounding.ease, upright=rounding.AXIS_R, passes=4, checks=(rounding.no_new_slivers,))     # neighbours change after each fillet: look again

MIN3 = (Align.MIN,) * 3
SIDES = (1, -1)


# ------------------------------------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN3)


def drill_x(r, y, z):
    return cyl_x(r, -P.THRU, P.THRU, y, z)


def round_pocket(cutter, axis, mouth, corner=P.CORNER_R):
    """Rounds a pocket cutter except at its open side: the edges along `axis` first with a larger radius, so that no
    three equal fillets meet in a sphere corner (those mesh badly)."""
    openings = [e.center() for e in mouth.edges()]
    keep = lambda e: all((e.center() - c).length > P.SNUG for c in openings)  # noqa: E731
    c = fillet([e for e in cutter.edges().filter_by(axis) if keep(e)], corner)
    ends = c.faces().filter_by(axis)
    ring = [e for e in (ends.edges() if axis != Axis.Z else c.faces().sort_by(Axis.Z)[0].edges()) if keep(e)]
    return fillet(ring, P.EASE[0])


def both(fn):
    """Union of fn(+1) and fn(-1): build one side, repeat on the other."""
    return total(fn(s) for s in SIDES)


# ------------------------------------------------------------------------------------------------ body
def _chassis():
    """The yellow tub's rooms and fittings and the red lid that sinks into its rim (robot.cad.chassis)."""
    zs, slip = P.SERVO_YZ_OUT[1], 2 * P.SNUG
    motors = tuple(MotorSeat(f"{name} motor", P.MOT, P.MOTOR_CX, y, 0, P.CRADLE_X, P.RIB, P.SNUG, P.SNUG, stop=Stop.behind(P.MOT, P.STOP_T, 0, P.SNUG),
                             slot_gap=P.SLOT_GAP, grip=P.CHEEK_Z + P.MOT.height / 2) for name, y in (("front", P.AXLE_F), ("rear", P.AXLE_R)))
    battery = P.PACK.at(*P.BATTERY_AT[:2], P.FLOOR_Z + P.SNUG)
    board = P.BOARD.at(*P.ESC_AT[:2], P.FLOOR_Z + P.ESC_PAD)
    along_y, along_x = (P.ESC_RAIL / (v / 2 + slip) for v in reversed(P.BOARD.size[:2]))
    (bx, by), h = P.SWITCH_BLOCK, P.BIG_BOSS
    blocks = ((-bx, bx, P.BODY_Y0, P.BODY_Y0 + by), *((s * P.BIG_X - h, s * P.BIG_X + h, P.BIG_BOSS_Y, P.BODY_Y1) for s in SIDES))    # for the switch and nose screws
    seat = Plan.rect(P.LID_X + P.FIT, P.LID_Y0 - P.FIT, P.BODY_Y1 + P.FIT)        # open to the front
    return Chassis(
        Shell(Plan.rect(P.BODY_X, P.BODY_Y0, P.BODY_Y1), P.WALL, P.BODY_Z0, P.FLOOR_Z, P.RIM_Z, keep=blocks, corner_r=P.CORNER_R,
              notch_r=P.CORNER_R, floor_r=P.EASE[0]),
        Lid(seat, P.LID_Z, P.LID_TOP, P.FIT, seat_r=P.CAV_CORNER_R, relief=(P.EASE[0], P.LID_RELIEF)), motors,
        bays=(Rails("battery", battery, P.RIB, P.RAIL_H, slip, lap=P.CORNER),
              Rails("receiver", board, P.RIB, P.ESC_RAIL_H, slip, (along_y, along_x)),
              ServoSeat("servo", P.LIFT_SERVO, (P.SERVO_CX, P.SERVO_CY, zs), (P.EAR_POST, P.EAR_POST),
                        P.EAR_POST_Z - zs + P.LIFT_SERVO.body.size[2] / 2, P.SNUG, P.SNUG, P.EAR_END)),
        presses=(Press("battery", battery, P.RIB, 2 * P.FOOT_HY, P.SNUG, P.FOOT_X / battery.size[0]),),
        loose=P.PACK.leads("battery", battery))


CHASSIS = _chassis()


def body():
    posts = [_lid_post(x, y) for x, y in P.LID_SCREWS]
    pod = both(lambda s: box(s * (P.IN_X - P.WALL), s * (P.POD_X - P.WALL), P.POD_Y[0] + P.WALL, P.POD_Y[1] - P.WALL, P.FLOOR_Z, P.POD_Z1 - P.WALL))
    bores = both(lambda s: cyl_y(P.M3_TAP_R, -P.THRU / 2, 1, s * P.BIG_X, P.BIG_Z))           # threads of the two M3 nose screws
    bores += total(cyl_z(P.INSERT_R, P.LID_Z - P.INSERT_BORE, P.THRU, x, y) for x, y in P.LID_SCREWS)
    b = CHASSIS.tub([*posts, *_esc_pads()], [pod, bores, *_rear_opening(), *_switch_seat()], _outside())
    return ease(b, P.EASE, near(_loads(), P.EASE_REACH))


def _loads():
    """Where screws pull on the body: under every lid screw and along both nose screws."""
    lid = [(x, y, P.LID_Z - P.POST_H / 2) for x, y in P.LID_SCREWS]
    lid += [(P.LID_SCREWS[-1][0], P.BODY_Y0 + P.WALL, z) for z in (P.LID_Z, P.LID_Z - P.POST_H)]
    lid += [(s * P.SWITCH_BLOCK[0], P.BODY_Y0 + P.WALL, P.SWITCH_AT[2]) for s in SIDES]
    return lid + [(s * P.BIG_X, y, P.BIG_Z) for s in SIDES for y in (P.BIG_BOSS_Y, -P.WALL)]


def _outside():
    """The tub's block, round at the rear, and the blocks between the wheels."""
    b = CHASSIS.shell.block()
    b = fillet(b.edges().filter_by(Axis.Z).group_by(Axis.Y)[0], P.REAR_ROUND)
    return b + both(lambda s: box(s * P.IN_X, s * P.POD_X, *P.POD_Y, P.BODY_Z0, P.POD_Z1))


def _rear_opening():
    """The middle of the rear wall and the switch block stop under the lid, whose tongue runs out over them."""
    w, round_ = P.SWITCH_BLOCK[0], 2 * P.CORNER_R
    return [box(-w - round_, w + round_, P.BODY_Y0 + P.WALL, P.LID_Y0, P.LID_Z, P.THRU), box(-w, w, -P.THRU * 2, P.LID_Y0, P.LID_Z, P.THRU)]


def _lid_post(x, y):
    """Insert post grown out of the nearest wall."""
    z0, z1, h = P.LID_Z - P.POST_H, P.LID_Z + 1, P.POST_R
    post = cyl_z(h, z0, z1, x, y)
    if abs(x) > P.LUG_X[1]:
        return post + box(x, (1 if x > 0 else -1) * P.IN_X, y - h, min(y + h, -P.WALL / 2), z0, z1)
    return post + box(x - h, x + h, P.BODY_Y0 + P.WALL, y, z0, z1)


def _esc_pads():
    """Two pads that lift the board off the floor."""
    x, y, _ = P.ESC_AT
    return [box(x - P.ESC_RAIL, x + P.ESC_RAIL, y + s * P.ESC_RAIL, y + s * (P.ESC_RAIL + P.RIB), P.FLOOR_Z - P.SNUG, P.FLOOR_Z + P.ESC_PAD) for s in SIDES]


def _switch_seat():
    """Window for the switch in the rear wall and the thread bores of its two screws."""
    _, _, z = P.SWITCH_AT
    y, (_, by), hz = P.BODY_Y0, P.SWITCH_BLOCK, P.SWITCH_HZ
    hole = box(-P.SWITCH_HOLE_HX, P.SWITCH_HOLE_HX, y - 1, y + by + 1, z - hz, z + hz)
    return [fillet(hole.edges().filter_by(Axis.Y), P.EASE[0]), *(cyl_y(P.M2_TAP_R, y, y + by + 1, s * P.SWITCH_EAR, z) for s in SIDES)]


# ------------------------------------------------------------------------------------------------ lid
def lid():
    z0, z1 = P.LID_Z, P.LID_TOP
    adds = [box(-P.LUG_X[1], P.LUG_X[1], P.BODY_Y0 + P.FIT, P.LID_Y0 + 1, z0, z1), *map(_pivot_lug, SIDES),
            *(_slot_tongue(s, ay) for s in SIDES for ay in (P.AXLE_F, P.AXLE_R))]
    cuts = [_window(), drill_x(P.M3_CLEAR_R, *P.PIVOT), *(cyl_z(P.M2_CLEAR_R, z0 - 1, z1 + 1, x, y) for x, y in P.LID_SCREWS)]
    return ease(CHASSIS.lid(adds, cuts), P.EASE, near([(s * x, *P.PIVOT) for s in SIDES for x in P.LUG_X], P.EASE_REACH * 2))


def _window():
    x0, x1, y0, y1 = P.WINDOW
    hole = extrude(fillet(Rectangle(x1 - x0, y1 - y0).vertices(), P.WINDOW_R), P.THRU, both=True)
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, 0) * hole


def _pivot_lug(s):
    toe = P.LID_Z + P.LUG_TOE_R
    return hull_yz([(*P.PIVOT, P.LUG_TOP_R), (P.LUG_REAR_Y, toe, P.LUG_TOE_R), (P.LUG_FRONT_Y, toe, P.LUG_TOE_R)],
                   s * P.LUG_X[0], s * P.LUG_X[1])


def _slot_tongue(s, ay):
    """Fills the slot above the motor boss when the lid goes on."""
    return box(s * (P.IN_X + P.SNUG), s * P.BODY_X, ay - P.TONGUE_HY, ay + P.TONGUE_HY, P.TONGUE_Z, P.LID_TOP) + \
        box(s * (P.LID_X - 1), s * P.BODY_X, ay - P.TONGUE_HY, ay + P.TONGUE_HY, P.LID_Z, P.LID_TOP)


# ------------------------------------------------------------------------------------------------ nose
def _nose_solid(x=P.NOSE_X):
    return yz([(0, P.BODY_Z0), *P.NOSE_TOP, (P.NOSE_Y1, P.BODY_Z0)], -x, x)


def _nose_pocket(x0, x1):
    """Hollow with round corners; the nose stays solid round the M3 screws and the fork lugs."""
    p = yz(P.NOSE_IN, x0, x1)
    return round_pocket(p, Axis.X, p.faces().sort_by(Axis.Y)[0])


def _nose_shell(solid_to):
    """Solid from the M3 screws out to |x| = solid_to, hollow elsewhere."""
    gx, gy = P.WHEEL_GAP_X, P.WHEEL_GAP_Y
    solid = _nose_solid()
    n = solid - _nose_pocket(P.BIG_R - P.BIG_X, P.BIG_X - P.BIG_R) - both(lambda s: _nose_pocket(s * solid_to, s * (gx - P.RIB)))
    for s in SIDES:                                                # corner cut back for the front wheel
        n -= box(s * gx, s * P.THRU, -1, gy, -P.THRU, P.THRU)
    return n


def _nose_holes(n):
    n -= both(lambda s: cyl_y(P.M3_CLEAR_R, -1, P.THRU, s * P.BIG_X, P.BIG_Z))
    ends = (0, P.NOSE_Y1 / 2, P.NOSE_Y1)
    n = ease(n, P.EASE, near([(s * x, y, z) for s in SIDES for x, z in ((P.BIG_X, P.BIG_Z), (P.NOSE_X, P.BODY_Z0)) for y in ends], P.EASE_REACH))
    return ease(n, P.EASE, near([(s * x, P.NOSE_Y1, P.FORK_BOLT[1]) for s in SIDES for x in (P.LUG_IN, P.LUG_OUT)], P.LUG_REACH))


def nose_fork():
    return _nose_holes(_nose_shell(P.LUG_OUT) + both(_fork_lug) - both(_fork_slot))


def _fork_lug(s):
    circles = [(*P.FORK_BOLT, P.LUG_R), *((y, z, P.LUG_BACK_R) for y, z in P.LUG_BACK)]
    lug = hull_yz(circles, s * P.LUG_IN, s * P.LUG_OUT) - box(-P.THRU, P.THRU, -P.THRU, 0, -P.THRU, P.THRU)
    half = P.FORK_T / 2 + P.RIB
    back = box(s * P.FORK_X - half, s * P.FORK_X + half, P.SLOT_Y - P.SLOT_BACK, P.NOSE_Y1, P.BODY_Z0, P.THRU)
    return lug + (back & _nose_solid())


def _fork_slot(s):
    half = P.FORK_T / 2 + P.SNUG
    slot = box(s * P.FORK_X - half, s * P.FORK_X + half, P.SLOT_Y, P.THRU, -P.THRU, P.THRU)
    return fillet(slot.edges().filter_by(Axis.Z).group_by(Axis.Y)[0], P.SLOT_ROUND) + \
        cyl_x(P.M2_CLEAR_R, s * P.LUG_IN - s, s * P.LUG_OUT + s, *P.FORK_BOLT)


def nose_wedge():
    return _nose_holes(_nose_shell(P.BIG_X + P.BIG_R) - both(_over_ramp)) + both(_ramp)


def _ramp_face(s, x0, x1, high):
    """Space from the sloped top face of a ramp up to `high`, over its whole length."""
    (ty, tz), toe = P.RAMP_TOP, (P.RAMP_TOE, P.GROUND + P.FIT * 2 + P.RAMP_LIP)
    return yz([(ty, tz), toe, (toe[0], toe[1] + high), (ty, tz + high)], s * x0, s * x1)


def _over_ramp(s):
    """The bar ends at the ramps: their faces run up to the top edge in one plane."""
    return _ramp_face(s, P.RAMP_X[0], P.THRU, P.THRU)


def _ramp_tape(s):
    """Clear tape on a ramp, where it has lifted and gone pale."""
    (x0, x1), (ty, tz), run = P.RAMP_X, P.RAMP_TOP, (P.RAMP_TOE - P.RAMP_TOP[0]) / cos(P.RAMP_SLOPE)
    sheet = box(s * (x0 + P.TAPE_IN), s * (x1 - P.TAPE_IN), P.TAPE_IN, P.TAPE_IN + P.TAPE_SHARE * run, 0, P.TAPE_T)
    return Pos(0, ty, tz) * Rot(-degrees(P.RAMP_SLOPE), 0, 0) * sheet


def tape_scoop():
    d0, d1 = P.SCOOP_TAPE_D
    return _sloped(d0, d1, 0, P.TAPE_T) & box(-P.SCOOP_TAPE_HX, P.SCOOP_TAPE_HX, 0, P.THRU, -P.THRU, P.THRU)


def _ramp(s):
    """Hollow ramp with a closed floor and one rib: a box section, so a hit on the tip does not fold it at the middle."""
    (x0, x1), (ty, tz), w, back = P.RAMP_X, P.RAMP_TOP, P.RAMP_WALL, P.RAMP_BACK
    g, toe = P.GROUND + P.FIT * 2, P.RAMP_TOE
    outer = yz([(back, P.BODY_Z0), (back, tz), (ty, tz), (toe, g + P.RAMP_LIP), (toe, g), (P.NOSE_Y1 + P.RAMP_REAR_CUT, g)], s * x0, s * x1)
    run = toe - 2 * 2 * w
    core = yz([(back + w, g - 1), (back + w, tz - w), (ty, tz - w), (run, g), (run, g - 1)], s * (x0 + w), s * (x1 - w))
    bend = P.NOSE_Y1 + P.RAMP_REAR_CUT + P.RAMP_FLOOR / 2                                 # the floor follows the kinked underside
    core = core & yz([(back + w, P.BODY_Z0), (bend, g + P.RAMP_FLOOR), (P.THRU, g + P.RAMP_FLOOR), (P.THRU, P.THRU),
                      (back + w, P.THRU)], -P.THRU, P.THRU)
    ramp = outer - core
    ramp -= box(s * (x0 + w), s * (x1 - w), back + w, P.RAMP_VENT_Y, -P.THRU, P.BODY_Z0)              # slot that keeps the hollow open
    return ramp + (core & outer & box(s * P.RAMP_RIB_X, s * (P.RAMP_RIB_X + P.RIB), 0, P.THRU, -P.THRU, P.THRU))


# ------------------------------------------------------------------------------------------------ forks
def fork(s=1):
    f = yz(P.FORK, s * P.FORK_X - P.FORK_T / 2, s * P.FORK_X + P.FORK_T / 2)
    f = fillet([e for e in f.edges().filter_by(Axis.X) if _is_corner(e.center())], P.FORK_ROUND)
    return f - drill_x(P.M2_CLEAR_R, *P.FORK_BOLT)


def _is_corner(c):
    return any(abs(c.Y - y) + abs(c.Z - z) < P.SNUG for y, z in P.FORK_ROUNDS)


# ------------------------------------------------------------------------------------------------ arm
def _rail(s):
    r = yz(P.RAIL_SIDE, s * P.RAIL_IN, s * P.RAIL_OUT) + hull_yz(P.HUMP, s * P.RAIL_IN, s * P.RAIL_OUT)
    return r - drill_x(P.M3_CLEAR_R, *P.PIVOT) - drill_x(P.M2_CLEAR_R, *P.TUBE_R_YZ) - drill_x(P.M2_CLEAR_R, *P.TUBE_F_YZ)


def _sloped(d0, d1, n0, n1, x=P.SCOOP_X):
    """Block between distances d0..d1 down the scoop slope and n0..n1 above the plate top face."""
    return yz([P.slope(d, n)[1:] for d, n in ((d0, n0), (d1, n0), (d1, n1), (d0, n1))], -x, x)


def _screw_cyl(x, d, r, n0, n1):
    mid = [(u + v) / 2 for u, v in zip(P.slope(d, n0, x), P.slope(d, n1, x))]
    return Pos(*mid) * Rot(P.SCOOP_DEG, 0, 0) * Cylinder(r, abs(n1 - n0))


def _scoop_holes(r, n0, n1):
    return total(_screw_cyl(x, d, r, n0, n1) for x, d in P.SCOOP_SCREWS)


def _scoop_base():
    """Wedge under the sheet: hollow from below, solid under the inserts."""
    t, g, (leg0, leg1) = -P.PLATE_T, P.GROUND + P.BASE_GAP, P.LEG_Y
    top, tip = P.slope(0, t)[1:], P.slope(P.BASE_LEN, t)[1:]
    blk = yz([(leg0, P.LEG_FOOT_Z), (leg1, P.LEG_FOOT_Z), top, tip, (tip[0], g), (leg1, g), (leg0, P.LEG_FOOT_Z * 2 - 1)],
             -P.SCOOP_X, P.SCOOP_X)
    skin = t - P.BASE_SKIN
    far = next(d / 2 for d in range(int(2 * P.BASE_LEN), 0, -1) if P.slope(d / 2, skin)[2] > g)
    cav = yz([(P.CAV_Y, g - 1), P.slope(2, skin)[1:], P.slope(far, skin)[1:], (P.slope(far, skin)[1], g - 1)],
             -P.CAV_X, P.CAV_X)
    return blk - round_pocket(cav, Axis.X, cav.faces().sort_by(Axis.Z)[0], P.CAV_CORNER_R)


def _sheet_seat():
    """Room for the sheet and the strip, with a round back edge."""
    seat = _sloped(-P.SEAT_BACK, P.SCOOP_LEN, -P.PLATE_T, P.STRIP_T)
    back = seat.edges().filter_by(Axis.X).group_by(Axis.Y)[0] + seat.edges().filter_by(Axis.X).group_by(Axis.Y)[1]
    return fillet(back, P.EASE[0])


def arm():
    a = both(_rail) + _scoop_base() - _scoop_holes(P.INSERT_R, -P.PLATE_T - P.INSERT_L - 1, 1)
    spots = [P.slope(d, -P.BOSS_DEEP / 2, x) for x, d in P.SCOOP_SCREWS] + [(s * P.RAIL_OUT, *P.PIVOT) for s in SIDES]
    return ease(a, P.EASE, near(spots, P.EASE_REACH * 2)) - _sheet_seat()


def scoop_plate():
    """1 mm sheet from under the clamp strip to the floor."""
    return _sloped(0, P.SCOOP_LEN, -P.PLATE_T, 0) - _scoop_holes(P.M2_CLEAR_R, -2, 2)


def clamp_strip():
    return _sloped(0, P.STRIP_L, 0, P.STRIP_T) - _scoop_holes(P.M2_CLEAR_R, -2, 2)


def _tube(at, x0, x1, r=P.TUBE_OD / 2):
    return cyl_x(r, x0, x1, *at) - drill_x(P.M2_CLEAR_R, *at)


def tube_front():
    return _tube(P.TUBE_F_YZ, -P.RAIL_IN, P.RAIL_IN)


def tube_rear_l():
    return _tube(P.TUBE_R_YZ, -P.RAIL_IN, P.LINK_X[0] - P.FIT)


def tube_rear_r():
    """Right spacer with a thin sleeve the link eye turns on."""
    t = _tube(P.TUBE_R_YZ, P.LINK_X[1] + P.FIT, P.RAIL_IN) + \
        _tube(P.TUBE_R_YZ, P.LINK_X[0] - P.FIT, P.LINK_X[1] + 1, P.SLEEVE_R)
    return ease(t, P.EASE, near([(P.LINK_X[1], *P.TUBE_R_YZ)], P.EASE_REACH))


def link():
    """Bent bar from the rear spacer to the horn pin; cranked upward so it clears the lid behind the window."""
    knee = (*P.LINK_KNEE, P.LINK_KNEE_R)
    b = hull_yz([(*P.TUBE_R_YZ, P.EYE_R), knee], *P.LINK_X) + hull_yz([knee, (*P.HORN_PIN, P.PIN_EYE_R)], *P.LINK_X)
    b -= drill_x(P.EYE_BORE, *P.TUBE_R_YZ)
    # the eye clears the rounded shoulder of the spacer
    b -= Pos(P.LINK_X[1] - P.EASE[0] / 2, *P.TUBE_R_YZ) * Rot(0, 90, 0) * Cone(P.EYE_BORE, P.EYE_BORE + P.EASE[0], P.EASE[0])
    return b - drill_x(P.PIN_R + P.FIT / 2, *P.HORN_PIN)


def horn():
    h = hull_yz([(*P.SERVO_YZ_OUT, P.HUB_R), (*P.HORN_PIN, P.PIN_EYE_R)], *P.HORN_X)
    h += cyl_x(P.HUB_R, P.HUB_X, P.HORN_X[1], *P.SERVO_YZ_OUT)
    return h - drill_x(P.M2_TAP_R, *P.HORN_PIN) - drill_x(P.HORN_SCREW_R, *P.SERVO_YZ_OUT)


def link_pin():
    """M2 screw used as the crank pin: threads into the horn, the link turns on its shank."""
    x = P.LINK_X[0] - P.SNUG
    return cyl_x(P.PIN_R, x, x + P.PIN_LEN, *P.HORN_PIN) + cyl_x(P.PIN_HEAD_R, x - P.PIN_HEAD, x, *P.HORN_PIN)


# ------------------------------------------------------------------------------------------------ wheels
def _gear():
    root, pts = P.WHEEL_R - P.TOOTH_H, []
    for i in range(P.TEETH):
        for f, h in P.TOOTH_SHAPE:
            a, r = 2 * pi * (i + f) / P.TEETH, root + h * P.TOOTH_H
            pts.append((r * cos(a), r * sin(a)))
    return extrude(Polygon(*pts, align=None), P.WHEEL_W)


def wheel(s, ay):
    """Local z runs from the inner face (0) to the outer face; dished from inside, three windows in the outer web."""
    dish = Circle(P.WHEEL_R - P.TOOTH_H - P.RIM) - Circle(P.HUB_WALL_R)
    w = _gear() - extrude(dish, P.WHEEL_W - P.WEB)
    slot = Pos(P.WINDOW_AT, 0, 0) * Rot(0, 0, 90) * extrude(SlotCenterToCenter(P.WINDOW_LEN, P.WINDOW_W), P.THRU)
    w -= total(Rot(0, 0, 90 + k * 360 / 3) * slot for k in range(3))
    bore = Circle(P.BORE_R) - Pos(0, P.FLAT + P.BORE_R) * Rectangle(2 * 2 * P.BORE_R, 2 * P.BORE_R)
    w = Rot(0, 90, 0) * (w - extrude(bore, P.WHEEL_W))
    return Pos(s * P.WHEEL_IN, ay, 0) * (w if s > 0 else Rot(0, 0, 180) * w)


PARTS = {f.__name__: f for f in (body, lid, nose_fork, nose_wedge, arm, scoop_plate, clamp_strip, tube_front, tube_rear_r,
                                 tube_rear_l, link, link_pin, horn, tape_scoop)}
PARTS |= {"tape_r": lambda: _ramp_tape(1), "tape_l": lambda: _ramp_tape(-1)}
PARTS |= {"fork_r": lambda: fork(1), "fork_l": lambda: fork(-1)}
PARTS |= {f"wheel_{a}{b}": (lambda s=s, y=y: wheel(s, y)) for a, y in (("f", P.AXLE_F), ("r", P.AXLE_R))
          for b, s in (("r", 1), ("l", -1))}
