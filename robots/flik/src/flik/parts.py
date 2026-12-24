"""Printed / cut parts of Flik, each built in the robot frame (assembled position). Sizes live in params.py."""
from functools import partial

from build123d import Align, Axis, Box, Circle, Cylinder, Plane, Polygon, Pos, Rectangle, Rot, Sketch, SlotCenterToCenter, extrude, fillet, make_hull, mirror

from robot.cad import rounding
from robot.cad.rounding import near

from . import params as P

ease = partial(rounding.ease, upright=rounding.AXIS_R, passes=4, checks=(rounding.no_new_slivers,))     # neighbours change after each fillet: look again

MIN3 = (Align.MIN,) * 3
SIDES = (1, -1)


# ------------------------------------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    (x0, x1), (y0, y1) = sorted((x0, x1)), sorted((y0, y1))
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN3)


def yz(points, x0, x1):
    """(y, z) outline extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    return Pos(x0, 0, 0) * extrude(Plane.YZ * Polygon(*points, align=None), x1 - x0, dir=(1, 0, 0))


def hull_yz(circles, x0, x1):
    """Convex outline round (y, z, r) circles, extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    sk = Sketch() + [Pos(y, z) * Rot(0, 0, 200) * Circle(r) for y, z, r in circles]
    return Pos(x0, 0, 0) * extrude(Plane.YZ * make_hull(sk.edges()), x1 - x0, dir=(1, 0, 0))


def cyl_x(r, x0, x1, y, z):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def cyl_y(r, y0, y1, x, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def cyl_z(r, z0, z1, x, y):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))


def drill_x(r, y, z):
    return cyl_x(r, -P.THRU, P.THRU, y, z)


def total(items):
    items = list(items)
    out = items[0]
    for i in items[1:]:
        out += i
    return out


def both(fn):
    """Union of fn(+1) and fn(-1): build one side, repeat on the other."""
    return total(fn(s) for s in SIDES)


def slab(s0, s1, n0, n1, x0, x1):
    """Block on the front slope: s0..s1 down it, n0..n1 above the plate's top face."""
    return yz([P.slope(s, n)[1:] for s, n in ((s0, n0), (s1, n0), (s1, n1), (s0, n1))], x0, x1)


def slope_cyl(x, s, r, n0, n1):
    mid = [(u + v) / 2 for u, v in zip(P.slope(s, n0, x), P.slope(s, n1, x))]
    return Pos(*mid) * Rot(P.SLOPE, 0, 0) * Cylinder(r, abs(n1 - n0))


def round_upright(s, r=P.CORNER_R):
    return fillet(s.edges().filter_by(Axis.Z), r)


# ------------------------------------------------------------------------------------------------ tub
def _behind(n, x0, x1, z0, z1, y0=-P.THRU):
    """Everything behind the slope plane `n` above the plate face, between two heights."""
    return yz([(y0, z0), P.slope_at(z0, n), P.slope_at(z1, n), (y0, z1)], x0, x1)


def _inside(n, x0, x1):
    """Cavity behind the slope plane: round blunt toe, upright just under the deck so that no knife edge is left there."""
    z0, z1, cap = P.FLOOR_Z, P.DECK_Z + 1, P.slope_at(P.DECK_Z - P.WALL_CAP, n)
    toe = P.slope_at(z0 + P.TOE_H, n)
    outline = Polygon((-P.THRU, z0), (toe[0], z0), toe, cap, (cap[0], z1), (-P.THRU, z1), align=None)
    outline = fillet([v for v in outline.vertices() if abs(v.X - toe[0]) < P.SNUG], P.CORNER_R)
    c = Pos(x0, 0, 0) * extrude(Plane.YZ * outline, x1 - x0, dir=(1, 0, 0))
    ends = [e for f in c.faces().filter_by(Axis.X) for e in f.edges()
            if e.center().Y > -P.THRU / 2 and e.center().Z < z1 - P.SNUG]         # the ends' outline, open at the back and the top
    return fillet(ends, P.EASE[0])


def _plan(grow, z0, z1, y1=2 * P.THRU):
    """The tub's stepped plan (narrow between the wheels), shrunk by `grow`."""
    fx, rx = P.FRONT_X - grow, P.REAR_X - grow
    return box(-fx, fx, P.STEP_Y + grow, y1, z0, z1) + box(-rx, rx, P.REAR_Y + grow, P.STEP_Y + grow + 1, z0, z1)


def tub():
    z0, z1 = P.TUB_Z0, P.DECK_Z
    t = _plan(0, z0, z1) & _behind(-P.NOSE_N, -P.FRONT_X, P.FRONT_X, z0, z1)
    t &= box(-P.THRU, P.THRU, -P.THRU, P.TOE_Y, z0, z1)
    t -= _recess()
    cavity = _plan(P.WALL, P.FLOOR_Z, z1 + 1)
    cavity = round_upright(cavity)
    wide = _inside(-P.NOSE_N - P.WALL, P.RECESS_X + P.WALL, P.FRONT_X - P.BOSS_DEEP)     # thick cheeks hold the front side screws
    bay = box(P.REAR_X, P.FRONT_X - P.WALL, -P.THRU, P.CHEEK_Y, P.FLOOR_Z, z1 + 1)
    wide += fillet(bay.edges().filter_by(Axis.Z).group_by(Axis.Y)[-1].sort_by(Axis.X)[-1], P.CORNER_R)
    mid = _inside(-P.RECESS_N - P.WALL, -P.RECESS_X - 2 * P.WALL - P.EASE[0], P.RECESS_X + 2 * P.WALL + P.EASE[0])
    t -= cavity & (mid + wide + mirror(wide, Plane.YZ))
    t += both(_motor_cradle)
    t -= both(_shaft_slot)
    t += _servo_posts() + _battery_rails() + _esc_rails()
    return _tub_bosses(t)


def _recess():
    """Room for the arm's front in the nose."""
    return slab(-P.THRU, P.LEG_END + 0.5, -P.RECESS_N, P.THRU, -P.RECESS_X, P.RECESS_X)


def _tub_bosses(t):
    z1, r, x_in = P.DECK_Z, P.POST_R, P.FRONT_X - P.WALL / 2
    for x, y in P.DECK_SCREWS:                                   # posts for the deck screws, grown out of the nearest wall
        post = cyl_z(r, z1 - P.POST_H, z1, x, y)
        side = 1 if x > 0 else -1
        post += box(x - r, x + r, P.REAR_Y + P.WALL / 2, y, z1 - P.POST_H, z1) if not x else \
            box(x, side * x_in, y - r, y + r, z1 - P.POST_H, z1)
        t += post
    t += both(lambda s: total(cyl_x(r, s * (P.FRONT_X - P.BOSS_DEEP), s * x_in, *yz_) for yz_ in P.SIDE_SCREWS[:1]))
    t += both(lambda s: cyl_y(r, P.REAR_Y + P.WALL / 2, P.REAR_Y + P.REAR_BOSS, s * P.REAR_SCREW[0], P.REAR_SCREW[1]))
    t -= total(cyl_z(P.INSERT_R, z1 - P.INSERT_BORE, P.THRU, x, y) for x, y in P.DECK_SCREWS)
    t -= both(lambda s: total(cyl_x(P.INSERT_R, s * (P.FRONT_X - P.BOSS_DEEP - 1), s * P.THRU, *yz_) for yz_ in P.SIDE_SCREWS))
    t -= both(lambda s: cyl_y(P.INSERT_R, -P.THRU, P.REAR_Y + P.REAR_BOSS + 1, s * P.REAR_SCREW[0], P.REAR_SCREW[1]))
    return ease(t, P.EASE, near(_tub_loads(), P.EASE_REACH))


def _tub_loads():
    """Where the deck and the screws pull on the tub."""
    z = P.DECK_Z
    y1 = P.slope_at(z, -P.RECESS_N)[0]
    spots = [(x, y, z - P.INSERT_L) for x, y in P.DECK_SCREWS] + \
        [(s * (P.FRONT_X - P.WALL), y, zz) for s in SIDES for y, zz in P.SIDE_SCREWS] + \
        [(s * P.REAR_SCREW[0], P.REAR_Y + P.WALL, P.REAR_SCREW[1]) for s in SIDES]
    corners = [(P.REAR_X, P.STEP_Y), (P.IN_X, P.STEP_Y + P.WALL), (P.FRONT_X, P.slope_at(z, -P.NOSE_N)[0]), (P.RECESS_X, y1), (P.RECESS_X, y1 + P.EASE_REACH),
               (P.RECESS_X, y1 - P.WALL)]
    return spots + [(s * x, y, z) for s in SIDES for x, y in corners]


def _motor_cradle(s):
    """Two notched cross ribs under the gearmotor and an end stop behind it; the side wall takes the gearbox face."""
    ay, h, end = P.AXLE_Y, P.MOTOR_HY + P.SNUG, P.MOTOR_CX - P.MOTOR_HX - P.SNUG
    y0 = P.REAR_Y + P.WALL / 2                                    # the ribs run into the rear wall
    ribs = total(box(s * x, s * (x + P.RIB), y0, ay + h + P.RIB, P.FLOOR_Z, P.CHEEK_Z) for x in P.CRADLE_X)
    ribs -= box(s * end, s * P.IN_X, ay - h, ay + h, -P.MOTOR_HZ, P.THRU)
    return ribs + box(s * (end - P.RIB), s * end, ay - P.STOP_HY, ay + P.STOP_HY, P.FLOOR_Z, P.STOP_Z)


def _shaft_slot(s):
    x0, x1 = s * (P.IN_X - 0.5), s * (P.REAR_X + 1)
    return box(x0, x1, P.AXLE_Y - P.SLOT_R, P.AXLE_Y + P.SLOT_R, 0, P.THRU) + cyl_x(P.SLOT_R, x0, x1, P.AXLE_Y, 0)


def _servo_posts():
    """A post at each end of the servo with a slot for its ear; the servo drops in from above, the deck holds it down."""
    cy, z0 = P.SERVO_CY, P.SERVO_YZ[1] - P.SERVO_HZ - P.SNUG
    x0, x1 = P.EAR_X[0] - P.SNUG, P.EAR_X[1] + P.SNUG
    posts = both(lambda s: box(x0 - P.EAR_POST, x1 + P.EAR_POST, cy + s * (P.SERVO_HY + P.SNUG), cy + s * P.EAR_POST_Y,
                               P.FLOOR_Z, P.EAR_POST_Z))
    return posts - box(x0, x1, cy - P.EAR_HY - P.SNUG, cy + P.EAR_HY + P.SNUG, z0, P.THRU)


def _frame(at, hx, hy, h):
    """Rectangular ring of ribs round a pocket of half size hx x hy."""
    x, y, _ = at
    hx, hy = hx + P.SNUG * 2, hy + P.SNUG * 2
    outer = box(x - hx - P.RIB, x + hx + P.RIB, y - hy - P.RIB, y + hy + P.RIB, P.FLOOR_Z, P.FLOOR_Z + h)
    return outer - box(x - hx, x + hx, y - hy, y + hy, P.FLOOR_Z, P.THRU)


def _battery_rails():
    x, y, _ = P.BATTERY_AT
    ring = _frame(P.BATTERY_AT, P.BATTERY_HX, P.BATTERY_HY, P.RAIL_H)
    ring -= box(x - P.BATTERY_HX + P.CORNER, x + P.BATTERY_HX - P.CORNER, -P.THRU * 2, P.THRU, P.FLOOR_Z, P.THRU)
    return ring - box(-P.THRU, P.THRU, y - P.BATTERY_HY + P.CORNER, y + P.BATTERY_HY - P.CORNER, P.FLOOR_Z, P.THRU)


def _esc_rails():
    x, y, _ = P.ESC_AT
    ring = _frame(P.ESC_AT, P.ESC_HX, P.ESC_HY, P.ESC_RAIL_H)
    keep = box(x - P.ESC_RAIL, x + P.ESC_RAIL, -P.THRU * 2, P.THRU * 2, -P.THRU, P.THRU) + \
        box(-P.THRU, P.THRU, y - P.ESC_RAIL, y + P.ESC_RAIL, -P.THRU, P.THRU)
    pads = both(lambda s: box(x + s * P.ESC_RAIL, x + s * (P.ESC_RAIL + P.RIB), y - P.ESC_RAIL, y + P.ESC_RAIL, P.FLOOR_Z,
                              P.FLOOR_Z + P.ESC_PAD))
    return (ring & keep) + pads


# ------------------------------------------------------------------------------------------------ deck
def deck():
    z0, z1 = P.DECK_Z, P.DECK_TOP
    d = _plan(0, z0, z1, P.slope_at(z1, -P.NOSE_N)[0])
    d -= box(-P.RECESS_X, P.RECESS_X, P.slope_at(z1, -P.RECESS_N)[0], 2 * P.THRU, z0, z1)
    d += both(lambda s: _lug(s, P.LUG_OUT) + _lug(s, P.LUG_IN))
    d -= drill_x(P.M3_CLEAR_R, 0, P.HINGE_Z)
    x0, x1, y0, y1 = P.SLOT
    d -= round_upright(box(x0, x1, y0, y1, z0 - 1, z1 + 1))
    d += both(_motor_foot) + _battery_foot() + _esc_foot()
    d -= total(cyl_z(P.M2_CLEAR_R, z0 - P.THRU, z1 + 1, x, y) for x, y in P.DECK_SCREWS)
    sx, sy, _ = P.SWITCH_AT
    off, hw, hl = P.SWITCH_LEVER
    d -= round_upright(box(sx - hw, sx + hw, sy + off - hl, sy + off + hl, z0 - 1, z1 + 1), P.EASE[1])
    d -= both(lambda s: cyl_z(P.M2_CLEAR_R, z0 - 1, z1 + 1, sx, sy + s * P.SWITCH_EAR))
    feet = [(s * x, y, z1) for s in SIDES for x in (*P.LUG_IN, *P.LUG_OUT) for y in P.LUG_FOOT_Y]
    ribs = [(s * P.MOTOR_FOOT_X, P.AXLE_Y, z0) for s in SIDES] + \
        [(P.ESC_FOOT_X, P.ESC_AT[1], z0), (P.BATTERY_AT[0] + P.BATTERY_HX - P.CORNER, P.BATTERY_AT[1], z0)]
    corners = [(s * x, y, z1) for s in SIDES for x, y in ((P.REAR_X, P.STEP_Y), (P.RECESS_X, P.slope_at(z1, -P.RECESS_N)[0]))]
    return ease(d, P.EASE, near(feet + ribs + corners, P.EASE_REACH))


def _lug(s, xs):
    y0, y1 = P.LUG_FOOT_Y
    z0 = P.DECK_TOP - P.DECK_T / 2
    side = Pos(0, P.HINGE_Z) * Rot(0, 0, 200) * Circle(P.LUG_R) + Polygon((y0, z0), (y1, z0), (y1, P.DECK_TOP + 1), (y0, P.DECK_TOP + 1), align=None)
    x0, x1 = sorted(s * x for x in xs)
    return Pos(x0, 0, 0) * extrude(Plane.YZ * make_hull(side.edges()), x1 - x0, dir=(1, 0, 0))


def _motor_foot(s):
    """Rib under the deck that keeps the motor down in its cradle."""
    x = s * P.MOTOR_FOOT_X
    return box(x - P.RIB / 2, x + P.RIB / 2, P.AXLE_Y - P.FOOT_HY, P.AXLE_Y + P.FOOT_HY, P.MOTOR_HZ + P.SNUG, P.DECK_Z)


def _battery_foot():
    x, y, z = P.BATTERY_AT
    x0 = x + P.BATTERY_HX - P.CORNER
    return box(x0, x0 + P.RIB, y - P.FOOT_HY, y + P.FOOT_HY, z + P.BATTERY_HZ + P.SNUG, P.DECK_Z)


def _esc_foot():
    """Rib from the deck down onto the ESC board."""
    y, top = P.ESC_AT[1], P.ESC_AT[2] + 1.25 + P.SNUG * 2
    return box(P.ESC_FOOT_X, P.ESC_FOOT_X + P.RIB, y - P.FOOT_HY, y + P.FOOT_HY, top, P.DECK_Z)


# ------------------------------------------------------------------------------------------------ arm
def arm():
    a = _tray() + _leg() + both(_knuckle) + _clevis()
    a = a & _under_plate()
    a -= drill_x(P.M3_CLEAR_R, 0, P.HINGE_Z)
    a -= cyl_x(P.M2_CLEAR_R, -P.THRU, P.LINK_X[1] + P.FIT, *P.PIN)
    a -= cyl_x(P.M2_TAP_R, P.CLEVIS_R[0] - 1, P.CLEVIS_R[1] + 1, *P.PIN)
    a -= both(lambda s: cyl_z(P.INSERT_R, P.ARM_TOP - P.INSERT_BORE, P.THRU, s * P.LID_SCREW[0], P.LID_SCREW[1]))
    x, d = P.PLATE_SCREW
    a -= both(lambda s: slope_cyl(s * x, d, P.INSERT_R, -P.LEG_N - 1, 1))
    spots = [(s * P.LID_SCREW[0], P.LID_SCREW[1], P.ARM_TOP - P.INSERT_L) for s in SIDES] + [(s * P.KNUCKLE_X[0], P.ARM_Y0, P.HINGE_Z) for s in SIDES]
    spots += [P.slope(k, -P.LEG_N, s * x) for s in SIDES for k in (d - P.EASE_REACH * 2, d, d + P.EASE_REACH * 2, P.LEG_END)] + [(P.CLEVIS_L[0], *P.PIN)]
    return ease(a, P.EASE, near(spots, P.EASE_REACH * 1.5))


def _under_plate():
    return _behind(-P.SHEET, -P.THRU, P.THRU, -P.THRU, P.ARM_TOP)


def _tray():
    """Hollow box under the lid, open below."""
    x, w = P.ARM_X, P.ARM_WALL
    y1 = P.slope_at(P.ARM_Z0, -P.LEG_N)[0]
    t = box(-x, x, P.ARM_Y0, P.THRU, P.ARM_Z0, P.ARM_TOP)
    t &= _behind(-P.SHEET, -x, x, -P.THRU, P.THRU)
    pocket = box(w - x, x - w, P.ARM_Y0 + w, y1 - w, P.ARM_Z0 - 1, P.ARM_TOP - P.ARM_SKIN)
    t -= round_upright(pocket)
    (sx, sy), r = P.LID_SCREW, P.POST_R
    return t + both(lambda s: cyl_z(r, P.ARM_TOP - P.INSERT_BORE - 1, P.ARM_TOP, s * sx, sy))


def _leg():
    """The sloped front: a skin with a rim and two screw bosses behind it."""
    x, w = P.ARM_X, P.ARM_WALL
    leg = slab(0, P.LEG_END, -P.LEG_N, -P.SHEET, -x, x)
    s0 = (P.PLATE_TOP[1] - P.ARM_Z0) / 0.7 - P.LEG_T             # the pocket starts below the tray
    leg -= slab(s0, P.LEG_END - w, -P.LEG_N - 1, -P.SHEET - P.LEG_SKIN, w - x, x - w)
    leg += slab(s0 - 1, P.LEG_END, -P.LEG_N, -P.SHEET, -w / 2, w / 2)
    sx, d = P.PLATE_SCREW
    return leg + both(lambda s: slope_cyl(s * sx, d, P.POST_R, -P.LEG_N, -P.SHEET))


def _knuckle(s):
    x0, x1 = (s * x for x in P.KNUCKLE_X)
    r, z = P.KNUCKLE_R, P.HINGE_Z
    k = cyl_x(r, x0, x1, 0, z) + box(x0, x1, 0, P.ARM_Y0 + P.ARM_WALL, z - r, P.ARM_TOP)
    return k


def _clevis():
    """Two ribs either side of the link; its pin runs from the arm's left side into the thick right rib."""
    return total(box(x0, x1, P.ARM_Y0 + P.ARM_WALL / 2, P.CLEVIS_Y1, P.ARM_Z0, P.ARM_TOP) for x0, x1 in (P.CLEVIS_L, P.CLEVIS_R))


# ------------------------------------------------------------------------------------------------ yellow sheet
def lid():
    p = box(-P.LID_X, P.LID_X, P.LID_Y0, P.LID_Y1, P.ARM_TOP, P.LID_TOP)
    return p - both(lambda s: cyl_z(P.M2_CLEAR_R, 0, P.THRU, s * P.LID_SCREW[0], P.LID_SCREW[1]))


def flipper():
    x, d = P.PLATE_SCREW
    return slab(0, P.PLATE_LEN, -P.SHEET, 0, -P.PLATE_X, P.PLATE_X) - both(lambda s: slope_cyl(s * x, d, P.M2_CLEAR_R, -P.THRU, P.THRU))


def side(s=1):
    p = yz(P.SIDE, s * P.FRONT_X, s * P.SIDE_X)
    return p - total(drill_x(P.M2_CLEAR_R, y, z) for y, z in P.SIDE_SCREWS)


def rear():
    p = box(-P.REAR_X, P.REAR_X, P.REAR_Y - P.SHEET, P.REAR_Y, P.TUB_Z0, P.REAR_TOP)
    return p - both(lambda s: cyl_y(P.M2_CLEAR_R, -P.THRU, P.THRU, s * P.REAR_SCREW[0], P.REAR_SCREW[1]))


def tab(s=1):
    """Clear tab under the front deck screw, reaching out over the side panel (AWS 73 and 74)."""
    x, y = P.DECK_SCREWS[0]
    length = 2 * (P.TAB_OUT - x)
    t = extrude(SlotCenterToCenter(length - P.TAB_W, P.TAB_W), P.TAB_T)
    t = Pos(s * x, y, P.DECK_TOP) * t
    t &= box(s * P.TAB_IN, s * P.THRU * 2, -P.THRU, P.THRU * 2, 0, P.THRU)
    return t - cyl_z(P.M2_CLEAR_R, 0, P.THRU, s * x, y)


# ------------------------------------------------------------------------------------------------ linkage
def link():
    b = hull_yz([(*P.PIN, P.EYE_R), (*P.HORN_PIN, P.PIN_EYE_R)], *P.LINK_X)
    return b - drill_x(P.M2_CLEAR_R, *P.PIN) - drill_x(P.PIN_R + P.FIT / 2, *P.HORN_PIN)


def arm_pin():
    """M2x25 button screw through the arm that the link turns on."""
    return cyl_x(P.PIN_R, -P.ARM_X - P.SNUG, P.ARM_PIN_LEN - P.ARM_X, *P.PIN) + \
        cyl_x(P.PIN_HEAD_R, -P.ARM_X - P.PIN_HEAD, -P.ARM_X, *P.PIN)


def horn():
    h = hull_yz([(*P.SERVO_YZ, P.HUB_R), (*P.HORN_PIN, P.PIN_EYE_R)], *P.HORN_X)
    return h - drill_x(P.M2_TAP_R, *P.HORN_PIN) - drill_x(P.HORN_SCREW_R, *P.SERVO_YZ)


def link_pin():
    """M2 screw used as the crank pin: threads into the horn, the link turns on its shank."""
    x = P.LINK_X[0] - P.SNUG
    return cyl_x(P.PIN_R, x, x + P.PIN_LEN, *P.HORN_PIN) + cyl_x(P.PIN_HEAD_R, x - P.PIN_HEAD, x, *P.HORN_PIN)


# ------------------------------------------------------------------------------------------------ wheels
def wheel(s):
    """Smooth tyre and hub in one TPU print, dished from inside."""
    w, r = P.WHEEL_W, P.WHEEL_R
    body = extrude(Circle(r), w) - extrude(Circle(r - P.RIM) - Circle(P.HUB_WALL_R), w - P.WEB)
    bore = Circle(P.BORE_R) - Pos(0, P.FLAT + P.BORE_R) * Rectangle(2 * 2 * P.BORE_R, 2 * P.BORE_R)
    body = Rot(0, 90, 0) * Rot(0, 0, 90) * (body - extrude(bore, w))
    return Pos(s * P.WHEEL_IN, P.AXLE_Y, 0) * (body if s > 0 else Rot(0, 0, 180) * body)


PARTS = {"tub": tub, "deck": deck, "arm": arm, "lid": lid, "flipper": flipper, "side_r": lambda: side(1), "side_l": lambda: side(-1),
         "rear": rear, "tab_r": lambda: tab(1), "tab_l": lambda: tab(-1), "link": link, "horn": horn, "link_pin": link_pin, "arm_pin": arm_pin,
         "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1)}
