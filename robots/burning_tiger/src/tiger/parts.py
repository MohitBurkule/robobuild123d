"""Printed / cut parts of Burning Tiger, each built in the robot frame (assembled position)."""
from math import cos, pi, radians, sin

from build123d import (Align, Axis, Box, Cylinder, GeomType, Plane, Polygon, Pos, Rot, chamfer, extrude, fillet, make_hull,
                       Circle, RectangleRounded, Sketch, SlotCenterToCenter)

from . import params as P

MIN3 = (Align.MIN,) * 3


def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN3)


def yz(sketch_pts, x0, x1):
    """(y, z) outline extruded from x0 to x1."""
    return Pos(x0, 0, 0) * extrude(Plane.YZ * Polygon(*sketch_pts, align=None), x1 - x0, dir=(1, 0, 0))


def cyl_x(r, x0, x1, y, z):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def cyl_y(r, y0, y1, x, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)


def cyl_z(r, z0, z1, x, y):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def both(fn):
    """Union of fn(+1) and fn(-1): build one side, repeat on the other."""
    return fn(1) + fn(-1)


def sbox(s, x0, x1, *rest):
    return box(min(s * x0, s * x1), max(s * x0, s * x1), *rest)


def hull_yz(circles, x0, x1):
    """Convex outline round (y, z, r) circles, extruded in x."""
    sk = Sketch() + [Pos(y, z) * Circle(r) for y, z, r in circles]
    return Pos(x0, 0, 0) * extrude(Plane.YZ * make_hull(sk.edges()), x1 - x0, dir=(1, 0, 0))


# ------------------------------------------------------------------------------------------------ body
def body():
    b = box(-P.BODY_X, P.BODY_X, P.BODY_Y0, P.BODY_Y1, P.BODY_Z0, P.RIM_Z)
    b = _round_rear(b)
    pod = both(lambda s: sbox(s, P.IN_X, P.POD_X, *P.POD_Y, P.BODY_Z0, P.POD_Z1))
    b += pod
    y0, y1 = P.BODY_Y0 + P.WALL, P.BODY_Y1 - P.WALL
    b -= box(-P.IN_X, P.IN_X, y0, y1, P.FLOOR_Z, P.RIM_Z + 1)
    b -= both(lambda s: sbox(s, P.IN_X - 1, P.POD_X - P.WALL, P.POD_Y[0] + P.WALL, P.POD_Y[1] - P.WALL, P.FLOOR_Z,
                             P.POD_Z1 - P.WALL))
    # lid seat: front and rear walls drop to the lid underside, side rims stay up round the lid edge
    b -= box(-P.LID_X - P.FIT, P.LID_X + P.FIT, P.LID_Y0 - P.FIT, 1, P.LID_Z, P.RIM_Z + 1)
    b -= box(-P.LUG_X[1] - P.FIT, P.LUG_X[1] + P.FIT, P.BODY_Y0 - 1, y0 + 1, P.LID_Z, P.RIM_Z + 1)
    for x, y in P.LID_SCREWS:                                     # insert posts, tied to the wall
        z0 = P.LID_Z - 6.0
        b += cyl_z(P.POST_R, z0, P.LID_Z, x, y)
        if abs(x) > 10:
            s = 1 if x > 0 else -1
            b += sbox(s, abs(x), P.IN_X, y - 1.0, y + 1.0, z0, P.LID_Z)
        else:
            b += box(x - 1.0, x + 1.0, y0, y, z0, P.LID_Z)
        b -= cyl_z(P.INSERT_R, P.LID_Z - 5.0, P.LID_Z + 1, x, y)
    for ay in (P.AXLE_F, P.AXLE_R):
        b += both(lambda s: _motor_cradle(s, ay))
        b -= both(lambda s: _shaft_slot(s, ay))
    b += _servo_mount() + _battery_rails() + _esc_rails()
    b = _nose_seat(b)
    return _switch_seat(b)


def _round_rear(b):
    return fillet(b.edges().filter_by(Axis.Z).group_by(Axis.Y)[0], 2.0)


def _motor_cradle(s, ay):
    """Two cross ribs under the gearbox and can, side cheeks that stop the motor sliding fore-aft, an end stop."""
    x0, x1 = P.MOTOR_CX - P.MOTOR_LEN_IN - P.FIT, P.IN_X
    h = 6.0 + P.FIT
    c = None
    for rx in (P.IN_X - 6.0, x0 + 10.0):
        rib = sbox(s, rx, rx + 1.2, ay - h - 1.2, ay + h + 1.2, P.FLOOR_Z, 1.5)
        rib -= sbox(s, rx - 1, rx + 3, ay - h, ay + h, -5.0 - 0.05, 3)
        c = rib if c is None else c + rib
    c += sbox(s, x0 - 1.4, x0 - 0.2, ay - 5, ay + 5, P.FLOOR_Z, -0.8)
    return c


def _shaft_slot(s, ay):
    r = 2.3
    return sbox(s, P.IN_X - 0.5, P.BODY_X + 1, ay - r, ay + r, 0, P.RIM_Z + 1) + \
        cyl_x(r, min(s * (P.IN_X - .5), s * (P.BODY_X + 1)), max(s * (P.IN_X - .5), s * (P.BODY_X + 1)), ay, 0)


def _servo_mount():
    """A post at each end of the servo with a slot for its ear; the servo drops in from above, the lid holds it down."""
    cx, cy, cz = P.SERVO_CX, P.SERVO_CY, P.SERVO_YZ_OUT[1]
    ex0, ex1 = cx + 5.65 - P.FIT, cx + 8.15 + P.FIT
    out = None
    for s in (1, -1):
        a, b_ = cy + s * (11.5 + P.FIT), cy + s * 17.6
        p = box(ex0 - 1.6, ex1 + 1.6, min(a, b_), max(a, b_), P.FLOOR_Z, 3.0)
        p -= box(ex0, ex1, min(a, cy + s * 16.2), max(a, cy + s * 16.2), cz - 6.05, 4)
        p -= box(ex0, ex1, min(a, b_) - (0 if s > 0 else 0), max(a, b_), cz - 6.05, 4) & \
            box(ex0, ex1, min(cy + s * 11, cy + s * 16.2), max(cy + s * 11, cy + s * 16.2), cz - 6.05, 4)
        out = p if out is None else out + p
    return out


def _battery_rails():
    x, y, _ = P.BATTERY_AT
    hx, hy = 9 + P.FIT, 14 + P.FIT
    z0, z1 = P.FLOOR_Z, P.FLOOR_Z + 4.0
    r = None
    for sx in (1, -1):
        for sy in (1, -1):
            cx0, cx1 = sorted((x + sx * hx, x + sx * (hx + 1.2)))
            cy0, cy1 = sorted((y + sy * (hy + 1.2), y + sy * (hy - 4)))
            c = box(cx0, cx1, cy0, cy1, z0, z1)
            r = c if r is None else r + c
            ex0, ex1 = sorted((x + sx * (hx + 1.2), x + sx * (hx - 4)))
            ey0, ey1 = sorted((y + sy * hy, y + sy * (hy + 1.2)))
            r += box(ex0, ex1, ey0, ey1, z0, z1)
    return r


def _esc_rails():
    x, y, _ = P.ESC_AT
    z0, z1 = P.FLOOR_Z, P.FLOOR_Z + 2.4
    hx, hy = 9.5 + P.FIT, 16 + P.FIT
    r = box(x - 5, x + 5, y + hy, y + hy + 1.2, z0, z1) + box(x - 5, x + 5, y - hy - 1.2, y - hy, z0, z1)
    return r + box(x - hx - 1.2, x - hx, y - 8, y + 8, z0, z1)


def _nose_seat(b):
    """Bosses behind the front wall that the two M3 nose screws cut their thread in."""
    for s in (1, -1):
        b += box(s * P.BIG_X - 3.2, s * P.BIG_X + 3.2, -7.9, -P.WALL + .1, P.BIG_Z - 3.2, P.LID_Z)
        b += box(s * P.BIG_X - .8, s * P.BIG_X + .8, -7.9, -P.WALL + .1, P.FLOOR_Z, P.BIG_Z)
        b -= cyl_y(1.25, -9, 1, s * P.BIG_X, P.BIG_Z)
    return b


def _switch_seat(b):
    x, y, z = P.SWITCH_AT
    b += box(-11, 11, P.BODY_Y0 + P.WALL - .1, P.BODY_Y0 + 6.2, z - 4.0, z + 4.0)
    b -= box(-10.2, 10.2, P.BODY_Y0 - 1, P.BODY_Y0 + 0.6, z - 3.1, z + 3.1)
    b -= box(-5.5, 5.5, P.BODY_Y0 - 1, P.BODY_Y0 + 9, z - 3.1, z + 3.1)
    for s in (1, -1):
        b -= cyl_y(1.5, P.BODY_Y0, P.BODY_Y0 + 5.2, s * 7.5, z)
    return b


# ------------------------------------------------------------------------------------------------ lid
def lid():
    x0, x1, y0, y1 = P.WINDOW
    t0, t1 = P.LID_Z, P.LID_TOP
    p = box(-P.LID_X, P.LID_X, P.LID_Y0, 0, t0, t1)
    p += box(-P.LUG_X[1], P.LUG_X[1], P.BODY_Y0 + .3, P.LID_Y0 + 1, t0, t1)
    y, z = P.PIVOT
    lug = both(lambda s: _lug(s))
    p += lug
    p += box(-P.LUG_X[0] - .1, P.LUG_X[0] + .1, P.BODY_Y0 + .3, P.BODY_Y0 + 1.9, t0, z)      # rear web ties the lugs
    p -= box(x0, x1, y0, y1, t0 - 1, t1 + 1)
    p = fillet(p.edges().filter_by(Axis.Z).filter_by(lambda e: x0 - .1 < e.center().X < x1 + .1 and
                                                     y0 - .1 < e.center().Y < y1 + .1), 1.0)
    p -= cyl_x(1.6, -20, 20, y, z)
    for sx, sy in P.LID_SCREWS:
        p -= cyl_z(1.2, t0 - 1, t1 + 1, sx, sy)
    return p


def _lug(s):
    y, z = P.PIVOT
    x0, x1 = sorted((s * P.LUG_X[0], s * P.LUG_X[1]))
    return hull_yz([(y, z, 2.95), (P.BODY_Y0 + .8, P.LID_Z + .6, .5), (-66.0, P.LID_Z + .6, .5)], x0, x1)


# ------------------------------------------------------------------------------------------------ nose
def _nose_solid(x):
    prof = [(0.0, P.BODY_Z0), *P.NOSE_TOP, (P.NOSE_Y1, P.BODY_Z0)]
    return yz(prof, -x, x)


def _nose_shell(x):
    w = P.WALL
    inner = [(-1, P.BODY_Z0 + P.FLOOR), (-1, 4.7), (5.0, 4.2), (8.8, 3.2), (P.NOSE_Y1 - w, 1.7),
             (P.NOSE_Y1 - w, P.BODY_Z0 + P.FLOOR)]
    n = _nose_solid(x) - yz(inner, -x + w, x - w)
    for s in (1, -1):
        n += cyl_y(3.0, 0, P.NOSE_Y1 - .5, s * P.BIG_X, P.BIG_Z)
        n -= sbox(s, P.WHEEL_IN - 1.0, x + 1, -1, 3.2, -40, 40)          # clears the front wheels
        n += sbox(s, P.WHEEL_IN - 2.2, x, 3.2, 3.2 + w, P.BODY_Z0, P.NOSE_TOP[1][1]) & _nose_solid(x)
        n += sbox(s, P.WHEEL_IN - 2.2, P.WHEEL_IN - 1.0, 0, 3.3, P.BODY_Z0, 5.8) & _nose_solid(x)
    return n


def _nose_holes(n):
    for s in (1, -1):
        n -= cyl_y(1.7, -1, 20, s * P.BIG_X, P.BIG_Z)
    return n


def nose_fork():
    n = _nose_shell(P.NOSE_X)
    y, z = P.FORK_BOLT
    for s in (1, -1):
        x0, x1 = sorted((s * P.LUG_IN, s * P.LUG_OUT))
        n += hull_yz([(y, z, P.LUG_R), (5.0, z + 2.5, 3.5), (5.0, P.BODY_Z0 + 3.5, 3.5)], x0, x1) - \
            box(-60, 60, -20, 0, -40, 40)
        f0, f1 = s * P.FORK_X - P.FORK_T / 2 - .1, s * P.FORK_X + P.FORK_T / 2 + .1
        n -= box(f0, f1, 9.9, 40, P.BODY_Z0 - 5, 10)
        n -= cyl_x(1.15, x0 - 1, x1 + 1, y, z)
    return _nose_holes(n)


def nose_wedge():
    n = _nose_shell(P.NOSE_X)
    x0, x1 = P.RAMP_X
    ty, tz = P.RAMP_TOP
    w, g, back = P.RAMP_WALL, P.GROUND + .4, P.RAMP_BACK
    outer = [(back, P.BODY_Z0), (back, tz), (ty, tz), (P.RAMP_TOE, g + 1.0), (P.RAMP_TOE, g), (P.NOSE_Y1 + 1.6, g)]
    k = w * 1.15
    inner = [(back + w, g - 1), (back + w, tz - w), (ty - .3, tz - w), (P.RAMP_TOE - 3.4 * k, g), (P.RAMP_TOE - 3.4 * k, g - 1)]
    for s in (1, -1):
        a, b_ = sorted((s * x0, s * x1))
        ramp = yz(outer, a, b_) - yz(inner, a + w, b_ - w)
        ramp -= box(a + w, b_ - w, back + w, P.NOSE_Y1 + 2, g - 1, P.BODY_Z0 + .1)
        ramp += yz(inner, s * 45.2 - .6, s * 45.2 + .6) & yz(outer, a, b_)          # rib under the ramp face
        n += ramp
    return _nose_holes(n)


# ------------------------------------------------------------------------------------------------ forks
def fork(s=1):
    f = yz(P.FORK, s * P.FORK_X - P.FORK_T / 2, s * P.FORK_X + P.FORK_T / 2)
    sharp = [e for e in f.edges().filter_by(Axis.X) if _is_corner(e, ((18.9, -11.9), (37.0, -13.0), (12.6, -9.5)))]
    f = fillet(sharp, 0.6)
    return f - cyl_x(1.1, s * P.FORK_X - 3, s * P.FORK_X + 3, *P.FORK_BOLT)


def _is_corner(e, pts):
    c = e.center()
    return any(abs(c.Y - a) < .05 and abs(c.Z - b) < .05 for a, b in pts)


# ------------------------------------------------------------------------------------------------ arm
RAIL_SIDE = [(-80.3, 14.0), (-77.4, 23.6), (-75.0, 25.6), (-69.6, 25.7), (-56.0, 14.2), (3.0, 16.4), (7.6, 14.0),
             (17.4, 7.2), (17.4, -4.6), (13.4, -6.0), (13.4, 6.2), (6.4, 9.6), (3.0, 9.0), (-57.0, 7.7), (-70.0, 7.8)]


def _rail(s):
    x0, x1 = sorted((s * P.RAIL_IN, s * P.RAIL_OUT))
    y, z = P.PIVOT
    r = yz(RAIL_SIDE, x0, x1) + hull_yz([(y, z, 3.4), (y + 1.5, z + 6, 4.4), (y + 9, z + 1, 4.1)], x0, x1)
    for (hy, hz), rad in ((P.PIVOT, 1.65), (P.TUBE_R_YZ, 1.15), (P.TUBE_F_YZ, 1.15)):
        r -= cyl_x(rad, x0 - 1, x1 + 1, hy, hz)
    return r


def _sloped(x, d0, d1, n0, n1):
    """Block between distances d0..d1 down the scoop slope and n0..n1 above the plate top face."""
    a, b, c, d = (P.slope(d0, n0), P.slope(d1, n0), P.slope(d1, n1), P.slope(d0, n1))
    return yz([p[1:] for p in (a, b, c, d)], -x, x)


def arm():
    a = both(_rail)
    t = -P.PLATE_T
    g = P.GROUND + .9
    top0, seat1 = P.slope(0, t), P.slope(26.0, t)
    side = [(13.4, -4.0), (17.4, -4.0), top0[1:], seat1[1:], (seat1[1] - 1, g), (17.4, g), (13.4, -9.2)]
    blk = yz(side, -P.SCOOP_X, P.SCOOP_X)
    cav = [(P.LEG_Y[1] + .4, g - 1), (P.slope(0, t - 2)[1], P.slope(1.4, t - 2.0)[2]), P.slope(26, t - 2)[1:], (45, g - 1)]
    pocket = yz(cav, -P.SCOOP_X + 1.6, P.SCOOP_X - 1.6)
    for x, d in P.SCOOP_SCREWS:
        pocket -= _screw_cyl(x, d, 2.9, -8, 1)
    blk -= pocket
    a += blk
    for x, d in P.SCOOP_SCREWS:
        a -= _screw_cyl(x, d, 1.5, t - 4.2, 3)
    return a


def _screw_cyl(x, d, r, n0, n1):
    p, q = P.slope(d, n0, x), P.slope(d, n1, x)
    mid = [(u + v) / 2 for u, v in zip(p, q)]
    return Pos(*mid) * Rot(P.SCOOP_DEG, 0, 0) * Cylinder(r, abs(n1 - n0))


def scoop_plate():
    """1 mm sheet from under the clamp strip to the floor."""
    p = _sloped(P.SCOOP_X, 0, P.SCOOP_LEN, -P.PLATE_T, 0)
    for x, d in P.SCOOP_SCREWS:
        p -= _screw_cyl(x, d, 1.2, -5, 5)
    return p


def clamp_strip():
    p = _sloped(P.SCOOP_X, 0, P.STRIP_L, 0, P.STRIP_T)
    for x, d in P.SCOOP_SCREWS:
        p -= _screw_cyl(x, d, 1.2, -5, 5)
    return p


def _tube(yz_, x0, x1):
    return cyl_x(P.TUBE_OD / 2, x0, x1, *yz_) - cyl_x(1.15, x0 - 1, x1 + 1, *yz_)


def tube_front():
    return _tube(P.TUBE_F_YZ, -P.RAIL_IN + .05, P.RAIL_IN - .05)


def tube_rear(side):
    """Two spacers with the link eye between them."""
    x0, x1 = (P.LINK_X[1] + .15, P.RAIL_IN - .05) if side == "r" else (-P.RAIL_IN + .05, P.LINK_X[0] - .15)
    return _tube(P.TUBE_R_YZ, x0, x1)


def link():
    """Bent bar from the rear tube bolt to the horn pin; cranked upward so it clears the lid behind the window."""
    (y0, z0), (y1, z1) = P.TUBE_R_YZ, P.HORN_PIN
    ky, kz = y0 + 13.5, z0 - 5.4
    b = hull_yz([(y0, z0, 3.4), (ky, kz, 2.4)], *P.LINK_X) + hull_yz([(ky, kz, 2.4), (y1, z1, 2.9)], *P.LINK_X)
    return b - cyl_x(1.15, 0, 9, y0, z0) - cyl_x(1.1, 0, 9, y1, z1)


def horn():
    (y0, z0), (y1, z1) = P.SERVO_YZ_OUT, P.HORN_PIN
    h = hull_yz([(y0, z0, 3.6), (y1, z1, 2.9)], *P.HORN_X)
    h += cyl_x(3.4, 2.75, P.HORN_X[0] + .1, y0, z0)
    return h - cyl_x(1.05, 0, 9, y1, z1) - cyl_x(1.1, 0, 9, y0, z0)


# ------------------------------------------------------------------------------------------------ wheels
def wheel(s, ay):
    root = P.WHEEL_R - P.TOOTH_H
    pts = []
    for i in range(P.TEETH):
        for f, r in ((0, root), (.18, P.WHEEL_R), (.55, P.WHEEL_R), (.73, root)):
            a = 2 * pi * (i + f) / P.TEETH
            pts.append((r * cos(a), r * sin(a)))
    w = extrude(Polygon(*pts, align=None), P.WHEEL_W)                         # z 0 = inner face, z W = outer face
    w -= Pos(0, 0, -1) * extrude(Circle(root - 1.5) - Circle(3.4), P.WHEEL_W + 1 - 1.8)
    for k in range(3):
        a = 120 * k + 90
        w -= Rot(0, 0, a) * Pos(9.0, 0, 0) * Rot(0, 0, 90) * extrude(SlotCenterToCenter(4.6, 4.6), 20)
    bore = Circle(1.45) - Pos(0, 1.1 + 1.0) * RectangleRounded(6, 2.0, .1)
    w -= extrude(bore, P.WHEEL_W)
    w = Rot(0, 90, 0) * w
    if s < 0:
        w = Rot(0, 0, 180) * w
    return Pos(s * P.WHEEL_IN, ay, 0) * w


PARTS = {
    "body": body, "lid": lid, "nose_fork": nose_fork, "nose_wedge": nose_wedge, "arm": arm, "scoop_plate": scoop_plate, "clamp_strip": clamp_strip,
    "tube_front": tube_front, "tube_rear_r": lambda: tube_rear("r"), "tube_rear_l": lambda: tube_rear("l"),
    "link": link, "horn": horn, "fork_r": lambda: fork(1), "fork_l": lambda: fork(-1),
    **{f"wheel_{a}{b}": (lambda s=s, y=y: wheel(s, y)) for a, y in (("f", P.AXLE_F), ("r", P.AXLE_R))
       for b, s in (("r", 1), ("l", -1))},
}
