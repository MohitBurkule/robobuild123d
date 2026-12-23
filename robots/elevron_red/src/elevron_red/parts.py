"""Elevron Red printed parts, built from the masters in params.py. build(part=...) is the spec's `model` entry point.

Right-hand (+x) parts are built once and mirrored. `front` picks the build: "forks" (AWS74) or "short" (AWS72).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from build123d import (Align, Text, Axis, Box, Cone, Cylinder, Face, Plane, Polygon, Pos, Rot, Shell, Solid, Sphere, Wire, extrude, fillet,  # noqa: E402
                       mirror)
from scipy.spatial import ConvexHull, HalfspaceIntersection  # noqa: E402

import params as P  # noqa: E402

EPS = 0.01
FAR = 200.0


# ---------------------------------------------------------------- shapes
def _box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def _cyl_x(r, x0, x1, y, z):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def _cyl_y(r, x, y0, y1, z):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def _cyl_z(r, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, z1 - z0)


def _plan(pts, z0, z1):
    return Pos(0, 0, z0) * extrude(Polygon(*pts, align=None), z1 - z0, dir=(0, 0, 1))


def _side(pts, x0, x1):
    return extrude(Plane.YZ.offset(x0) * Polygon(*pts, align=None), x1 - x0, dir=(1, 0, 0))


def _mx(s, sx=-1):
    return s if sx > 0 else mirror(s, Plane.YZ)


def _planes(pts):
    """distinct outward planes (n, d) with n.x + d <= 0 of the hull of pts"""
    eq = ConvexHull(np.asarray(pts, float), qhull_options="Qt").equations
    out = []
    for e in eq:
        if not any(np.allclose(e, f, atol=2e-4) for f in out):
            out.append(e)
    return np.array(out)


def _hull(pts, inset=0.0, open_down=False):
    """Convex solid round pts with flat faces; `inset` moves every face inward (the bottom out instead when open_down)."""
    eq = _planes(pts)
    if inset:
        shift = np.full(len(eq), inset)
        if open_down:
            shift[eq[:, 2] < -0.99] = -1.0
        eq = eq.copy()
        eq[:, 3] += shift
        from scipy.optimize import linprog
        r = linprog([0, 0, 0, -1], A_ub=np.c_[eq[:, :3], np.ones(len(eq))], b_ub=-eq[:, 3], bounds=[(None, None)] * 3 + [(0, None)])
        if r.status or r.x[3] < 0.2:
            return None
        v = HalfspaceIntersection(eq, r.x[:3]).intersections
    else:
        v = np.asarray(pts, float)
    pick = []
    for q in v:   # near-equal corners make sliver faces: keep one of each
        if not any(np.linalg.norm(q - p) < 5e-3 for p in pick):
            pick.append(q)
    v = np.array(pick)
    faces = [Face(Wire.make_polygon([tuple(v[i]) for i in tri], close=True)) for tri in ConvexHull(v).simplices]
    return Solid(Shell(faces)).fix().clean()


def _round(s, r, pick):
    """fillet the picked edges, largest radius that builds"""
    edges = [e for e in s.edges() if pick(e)]
    for k in (1.0, 0.7, 0.4):
        try:
            t = fillet(edges, r * k)
            if t.is_valid:
                return t
        except Exception:  # noqa: BLE001 - OCC refuses a radius: try a smaller one
            continue
    return s


def _stations():
    return [(sx, sy * P.AXLE_Y) for sx in (1, -1) for sy in (1, -1)]


def _well(sx, y):
    w = _box(P.well_x(), FAR, y - P.well_half(), y + P.well_half(), -FAR, FAR)
    return _mx(fillet(w.edges().filter_by(Axis.Z).sort_by(Axis.X)[:2], P.WELL_R), sx)


# ---------------------------------------------------------------- tub + lid
def _block(z0, z1):
    """tub outline from z0 to z1: rectangle with a flank between the wheels, wheel wells, front cut back under the arm"""
    hw = P.CH_W / 2
    b = _box(-hw, hw, P.CH_REAR, P.CH_FRONT, z0, z1) + _box(-P.MID_X, P.MID_X, -P.FLANK_Y, P.FLANK_Y, z0, z1)
    if z0 < P.lid_z0():
        b += _box(-P.FLANK_X, P.FLANK_X, -P.FLANK_Y, P.FLANK_Y, z0, P.WEB_TOP - P.SKIN - P.FIT)
    for sx, y in _stations():
        b -= _well(sx, y)
    r = P.FRONT_RAMP
    return b - _side([(P.CH_FRONT - r, P.CH_TOP + EPS), (P.CH_FRONT + 1, P.CH_TOP + EPS), (P.CH_FRONT + 1, P.CH_TOP - r - 1)], -FAR, FAR)


def _servo_env(grow, up=0.0):
    cx, cy, cz = P.servo_center()
    zl, zh = cz - P.SERVO_W / 2 - grow, cz + P.SERVO_W / 2 + grow + up
    ex = cx + P.SERVO_EAR_OFF
    return (_box(cx - P.SERVO_H / 2 - grow, cx + P.SERVO_H / 2 + grow, cy - P.SERVO_L / 2 - grow, cy + P.SERVO_L / 2 + grow, zl, zh)
            + _box(ex - P.SERVO_EAR_T / 2 - grow, ex + P.SERVO_EAR_T / 2 + grow, cy - P.SERVO_EAR_L / 2 - grow,
                   cy + P.SERVO_EAR_L / 2 + grow, zl, zh))


EAR_POST = 2.4           # ear pocket wall reach along x beside the ear plate
SW_LEDGE = 1.6           # switch end ledges
SW_LEVER = (4.5, 1.5)    # lid tab over the switch: rear end (y), inner half of the front end (x)
BUTTON_R = 2.0           # M2 button head recess radius
BAT_RIB = 2.1            # battery ribs beside the servo ends, length


def chassis():
    z1 = P.lid_z0()
    f, w = P.FIT, P.WALL
    outer = _block(P.CH_Z0, z1)
    hw = P.CH_W / 2 - w
    cav = _box(-hw, hw, P.CH_REAR + w, P.CH_FRONT - w, P.floor_top(), z1 + 1)
    mid = P.MID_X - w
    cav += _box(-mid, mid, -P.FLANK_Y + w, P.FLANK_Y - w, P.floor_top(), z1 + 1)
    for sx, y in _stations():
        cav -= _mx(_box(P.well_x() - w, FAR, y - P.well_half() - w, y + P.well_half() + w, -FAR, FAR), sx)
    # front wall keeps its thickness behind the cut-back edge
    r = P.FRONT_RAMP + 2 * w
    cav -= _side([(P.CH_FRONT - r, P.CH_TOP), (P.CH_FRONT, P.CH_TOP), (P.CH_FRONT, P.CH_TOP - r)], -FAR, FAR)
    # battery lead pocket in the left flank, between the two side screws
    cav += _box(-P.FLANK_X + w, -hw + 1, P.SIDE_SCREWS[0] + P.COL_R + f, P.SIDE_SCREWS[1] - P.COL_R - f, P.floor_top(), P.WEB_TOP - P.SKIN - f - w)
    body = outer - cav
    xo = P.motor_x()
    g = f + w
    # motor cradles
    for sx, y in _stations():
        body += _mx(_box(xo - P.MOTOR_BACK + 3, P.well_x() - EPS, y - P.MOTOR_W / 2 - g, y + P.MOTOR_W / 2 + g, P.floor_top() - EPS, z1), sx) & outer
    # columns under the cover screws
    for x, y in P.COV_SCREWS:
        for sx in (1, -1):
            body += (_cyl_z(P.COL_R, sx * x, y, P.floor_top() - EPS, z1) + _mx(_box(x, P.well_x(), y - 1, y + 1, P.floor_top() - EPS, z1), sx)) & outer
    # bosses for the side panel screws (the flank wall is thin beside the battery and the ESC)
    for sx in (1, -1):
        for y in P.SIDE_SCREWS:
            body += _mx(_cyl_x(P.COL_R, P.well_x(), P.FLANK_X - EPS, y, P.SIDE_SCREW_Z), sx)
    # ear posts of the servo and ribs locating the battery and the ESC
    cx, _, cz = P.servo_center()
    ex = cx + P.SERVO_EAR_OFF
    for sy in (1, -1):
        body += _box(ex - P.SERVO_EAR_T / 2 - f - EAR_POST, ex + P.SERVO_EAR_T / 2 + f + w, sy * (P.SERVO_L / 2 + f), sy * (P.SERVO_EAR_L / 2 + f),
                     P.floor_top() - EPS, cz + P.SERVO_W / 2)
    bx, _, bz = P.bat_center()
    ix = bx + P.BAT_W / 2
    for sy in (1, -1):
        body += _box(ix + f, ix + f + 1.0, sy * (P.BAT_L / 2 - BAT_RIB), sy * (P.BAT_L / 2 + g), P.floor_top() - EPS, bz)
        body += _box(bx - P.BAT_W / 2 + 1, ix + f + 1.0, sy * (P.BAT_L / 2 + f), sy * (P.BAT_L / 2 + g), P.floor_top() - EPS, bz)
    ex0, _, ez = P.esc_center()
    for sy in (1, -1):
        for sx in (1, -1):
            c = _box(ex0 + sx * (P.ESC_W / 2 - 1.5), ex0 + sx * (P.ESC_W / 2 + f + 1.0), sy * (P.ESC_L / 2 - 1.5), sy * (P.ESC_L / 2 + f + 1.0),
                     P.floor_top() - EPS, ez + P.ESC_H / 2)
            body += c - _box(ex0 - P.ESC_W / 2 - f, ex0 + P.ESC_W / 2 + f, -P.ESC_L / 2 - f, P.ESC_L / 2 + f, P.floor_top(), FAR)
    # ledges carrying the switch ends, standing on the tub wall side of the ESC
    sx0, sy0, sz0 = P.sw_center()
    for sy in (1, -1):
        ye = sy0 + sy * P.SW_L / 2
        led = _box(sx0 - P.SW_W / 2 - f - 1, P.CH_W / 2 - EPS, ye - sy * SW_LEDGE, ye + sy * (f + 1.0), sz0 - P.SW_H / 2 - 1.2, z1)
        body += led - _box(sx0 - P.SW_W / 2 - f, sx0 + P.SW_W / 2 + f, sy0 - P.SW_L / 2 - f, sy0 + P.SW_L / 2 + f, sz0 - P.SW_H / 2, FAR)
    body &= outer
    # pockets, open upward
    body -= _servo_env(f, up=FAR)
    for sx, y in _stations():
        body -= _mx(_box(xo - P.MOTOR_BACK - f, xo + P.MOTOR_GB + f, y - P.MOTOR_W / 2 - f, y + P.MOTOR_W / 2 + f, -P.MOTOR_H / 2 - f, FAR), sx)
        body -= _mx(_cyl_x(2.0, xo, FAR, y, 0) + _box(xo, FAR, y - 2.0, y + 2.0, 0, FAR), sx)
    body -= _box(bx - P.BAT_W / 2 - f, ix + f, -P.BAT_L / 2 - f, P.BAT_L / 2 + f, P.floor_top(), FAR)
    hx = P.horn_x()
    body -= _cyl_x(P.HORN_HUB_R + 0.6, hx[0] - 1, hx[1] + 0.9, P.horn_y(), P.SERVO_Z)
    # screw pilots
    for sx in (1, -1):
        for x, y in P.COV_SCREWS:
            body -= _cyl_z(P.TAP_D / 2, sx * x, y, P.cover_screw_z() - P.COV_SCREW_L - 0.6, FAR)
        for y in P.SIDE_SCREWS:
            body -= _mx(_cyl_x(P.TAP_D / 2, P.side_screw_x() - P.SIDE_SCREW_L - 0.1, FAR, y, P.SIDE_SCREW_Z), sx)
    return body


def _lugs():
    """pivot lugs standing on the lid, one each side of the arm"""
    x0, x1 = P.lug_x()
    py, pz, r = P.PIVOT_Y, P.PIVOT_Z, 4.6
    b = P.CH_TOP - P.LID_T / 2
    lug = _side([(py - 9, b), (py + 8, b), (py + r, pz), (py - r, pz)], x0, x1) + _cyl_x(r, x0, x1, py, pz)
    left = _mx(lug)
    # right lug: pad out to the cover's inner wall round the stud, countersunk on the arm side
    lug += _cyl_x(3.4, x0, P.COV_X0 - EPS, P.STUD_Y, P.STUD_Z)
    lug -= _cyl_x(P.PIVOT_D / 2 + 0.2, x0 - 1, P.COV_X0 + 1, P.STUD_Y, P.STUD_Z)
    lug -= Pos(x0 + P.CSK_K / 2 - EPS, P.STUD_Y, P.STUD_Z) * Rot(0, 90, 0) * Cone(P.CSK_D / 2, P.PIVOT_D / 2 + 0.2, P.CSK_K)
    hole = _cyl_x(P.PIVOT_D / 2 + 0.15, -FAR, FAR, py, pz)
    return (lug - hole) + (left - hole)


def lid():
    f = P.FIT
    s = _block(P.lid_z0(), P.CH_TOP)
    # pads clamping the motors, the battery and the ESC
    for sx, y in _stations():
        s += _mx(_box(P.motor_x() - 6, P.motor_x() + 8, y - 4, y + 4, P.MOTOR_H / 2 + 0.05, P.lid_z0() + EPS), sx)
    bx, _, bz = P.bat_center()
    ex, _, ez = P.esc_center()
    for sy in (1, -1):
        s += _cyl_z(2.2, bx + 5, sy * 9.5, bz + P.BAT_H / 2 + f, P.lid_z0() + EPS)
        s += _cyl_z(2.0, ex - 5.0, sy * 7.5, ez + P.ESC_H / 2 + f, P.lid_z0() + EPS)
    s += _lugs()
    # slot for the horn's travel
    hx, y = P.horn_x(), P.horn_y()
    reach = (P.CH_TOP - P.SERVO_Z) * np.tan(np.radians(P.HORN_TRAVEL_DEG)) + P.HORN_W / 2 + 0.8
    s -= _box(hx[0] - 0.4, hx[1] + 0.4, y - 5, y + reach, P.lid_z0() - 1, P.CH_TOP + 1)
    # switch lever slot
    sx, sy, _ = P.sw_center()
    # opening over the slider: the lid keeps the rear end and the inner front corner of the switch down
    y0, y1 = sy - P.SW_L / 2 + SW_LEVER[0] - 1.0, sy + P.SW_L / 2 + f
    s -= _box(sx - P.SW_W / 2, sx + P.SW_W / 2 + f, y0, y1 - 2.5, P.lid_z0() - 1, P.CH_TOP + 1)
    s -= _box(sx - P.SW_W / 2 + SW_LEVER[1], sx + P.SW_W / 2 + f, y0, y1, P.lid_z0() - 1, P.CH_TOP + 1)
    for x, y in P.COV_SCREWS:
        for k in (1, -1):
            s -= _cyl_z(P.CLEAR_D / 2, k * x, y, P.lid_z0() - 1, P.CH_TOP + 1)
    return s


# ---------------------------------------------------------------- red covers
def _cover_pts():
    b0, b1 = P.CH_TOP, P.CH_TOP + 1.2
    x0, x1 = P.COV_X0, P.COV_X1
    base = [(x, y, z) for z in (b0, b1) for x, y in ((x0, P.COV_REAR), (x1, P.COV_REAR), (x1, P.COV_FRONT), (x0, P.COV_FRONT))]
    return base + [(x, y, P.RIDGE_Z) for x in (x0, x0 + 2.0) for y in (P.RIDGE_REAR, P.RIDGE_FRONT)]


def cover():
    """right cover: inner wall beside the arm, roof sloping out to the lid, open notch over the switch"""
    pts = _cover_pts()
    outer = _hull(pts)
    inner = _hull(pts, P.SKIN, open_down=True)
    pads = _cyl_z(P.COV_PAD_R, *P.COV_SCREWS[0], P.CH_TOP, P.COV_PAD_Z) + _cyl_z(P.COV_PAD_R, *P.COV_SCREWS[1], P.CH_TOP, P.COV_PAD_Z)
    s = outer - inner
    # the notch, with its own wall
    n = (P.NOTCH_X, FAR, P.NOTCH_Y0, P.NOTCH_Y1, 0, FAR)
    w = P.SKIN
    s += outer & _box(n[0] - w, n[1], n[2] - w, n[3] + w, n[4], n[5])
    s -= _box(*n)
    s += pads
    s &= _box(P.COV_X0, P.COV_X1, P.COV_REAR, P.COV_FRONT, P.CH_TOP, FAR)
    # stud through the inner wall, its nut in an open seat; cover screws with recessed button heads
    s -= _cyl_x(P.PIVOT_D / 2 + 0.2, P.COV_X0 - 1, P.COV_X0 + 12, P.STUD_Y, P.STUD_Z)
    s -= _cyl_x(3.6, P.COV_X0 + P.SKIN, FAR, P.STUD_Y, P.STUD_Z)
    for x, y in P.COV_SCREWS:
        s -= _cyl_z(P.CLEAR_D / 2, x, y, 0, FAR) + _cyl_z(BUTTON_R, x, y, P.cover_screw_z(), FAR)
    return s


def mark_01():
    """the "0 1" on the right cover's slope, black, let in flush"""
    a, b = np.array([P.COV_X0 + 2.0, P.RIDGE_Z]), np.array([P.COV_X1, P.CH_TOP + 1.2])
    d = (b - a) / np.linalg.norm(b - a)
    q = a + d * (P.MARK_H / 2 + 0.5)
    out = None
    for ch, y in zip("01", P.MARK_Y):
        pl = Plane(origin=(q[0], y, q[1]), x_dir=(0, 1, 0), z_dir=(-d[1], 0, d[0]))
        t = extrude(pl * Text(ch, font_size=P.MARK_H * 1.35, align=(Align.CENTER, Align.CENTER)), -P.MARK_D)
        out = t if out is None else out + t
    return out


# ---------------------------------------------------------------- arm
def _deck(y):
    """top of the arm (z) ahead of its horns: straight rake to the front"""
    (y0, z0), (y1, z1) = ARM_RAKE
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


FUSE_LAP = 0.5           # the two colours overlap this much, so they print as one body
ARM_RAKE = ((24.2, 22.8), (74.5, -7.0))
ARM_FRONT = (74.0, -9.7)
ARM_HEEL = (51.5, -9.7)
ARM_BELLY = (33.2, 8.3)
SADDLE = ((-14.4, 29.8), (-5.2, 25.2), (20.0, 26.0))
HORNS = ((21.6, 27.6), (26.2, 28.2), (24.2, 25.4))     # the two black hooks on the lips


def _arm_side(horns):
    py, pz, r = P.PIVOT_Y, P.PIVOT_Z, P.BOSS_R
    top = [(py, pz + r), *SADDLE, *(HORNS if horns else ()), ARM_RAKE[0], ARM_RAKE[1]]
    return top + [ARM_FRONT, ARM_HEEL, ARM_BELLY, (-7.0, ARM_BELLY[1]), (py + 2, pz - r + 0.4), (py, pz - r)]


def _arm_body(x, horns):
    return _side(_arm_side(horns), -x, x) + _cyl_x(P.BOSS_R, -x, x, P.PIVOT_Y, P.PIVOT_Z)


def _tongue(tip):
    """red blade: runs out of the strip to the floor"""
    y0 = ARM_RAKE[1][0] - 8
    z = ARM_FRONT[1]
    return _side([(y0, z), (tip, z), (tip, z + 0.9), (ARM_RAKE[1][0] + 1.0, _deck(ARM_RAKE[1][0] + 1.0) + 1.6), (y0, _deck(y0))], -P.LIP_X, P.LIP_X)


def arm():
    """black: two cheeks with lips, a web between them under the red strip, open underneath"""
    s = _arm_body(P.ARM_X, True)
    x = P.ARM_X - P.CHEEK_T
    drop = P.RAIL_T + P.ROOF_T
    chan = Pos(0, 0, -drop) * _arm_body(x, False)
    keep = _cyl_x(5.0, -x, x, P.PIVOT_Y, P.PIVOT_Z) + _box(-x, x, ARM_RAKE[1][0] - 9, FAR, -FAR, FAR)
    chan -= keep
    lower = _side([(q[0], q[1] - drop - 0.0) for q in ((-12, 27.5), SADDLE[1], SADDLE[2], ARM_RAKE[0], (ARM_RAKE[1][0] - 9, _deck(ARM_RAKE[1][0] - 9)))]
                  + [(ARM_RAKE[1][0] - 9, -FAR), (-12, -FAR)], -x, x)
    s -= chan + (lower - keep)
    s -= _strip_zone(P.RAIL_T - FUSE_LAP)
    # cross bolts tie the cheeks; a tube round each keeps them apart
    for y, z in P.ARM_BOLTS:
        s += _cyl_x(3.0, -P.ARM_X + EPS, P.ARM_X - EPS, y, z)
        s -= _cyl_x(P.PIVOT_D / 2 + 0.2, -FAR, FAR, y, z)
    s -= _cyl_x(P.PIVOT_D / 2 + 0.15, -FAR, FAR, P.PIVOT_Y, P.PIVOT_Z)
    # hook on the right cheek: the push rod's bent end sits in its notch, open to the rear and below
    y, z = P.ROD_ARM
    c = P.ROD_D / 2 + 0.1
    s += _side([(y - 2.4, z + c + 1.6), (y + c + 2.0, z + c + 1.6), (y + c + 2.0, z - 1.4), (y + c, z - 1.4), (y + c, z + c), (y - 2.4, z + c)],
               P.ARM_X - 0.3, P.rod_x() + P.ROD_D / 2)
    return s


def _strip_zone(depth):
    """room of the red strip: the top `depth` between the lips, from the boss to the front"""
    body = _arm_body(P.LIP_X, False)
    band = body - Pos(0, 0, -depth) * body
    band &= _box(-P.LIP_X, P.LIP_X, P.PIVOT_Y - 2, FAR, 0, FAR) + _box(-P.LIP_X, P.LIP_X, 30, FAR, -FAR, FAR)
    y = ARM_RAKE[1][0] - 8 + FUSE_LAP
    return band + _box(-P.LIP_X, P.LIP_X, y, FAR, -FAR, FAR) + _box(-P.LIP_X, P.LIP_X, 0, FAR, 26.4, FAR)


def arm_rail(front="forks"):
    """red strip and blade tongue, one print with the arm (second colour)"""
    tip = P.TIP_74 if front == "forks" else P.TIP_72 - 4.0
    body = _arm_body(P.LIP_X, False)
    band = (body - Pos(0, 0, -P.RAIL_T) * body) & (_box(-FAR, FAR, P.PIVOT_Y - 2, FAR, 0, FAR) + _box(-FAR, FAR, 30, ARM_RAKE[1][0] - 8, -FAR, FAR))
    s = band + _tongue(tip)
    if front != "forks":
        s -= _blade_box()
    return s


def _blade_box():
    z = ARM_FRONT[1]
    return _box(-P.LIP_X, P.LIP_X, P.TIP_72 - 4.0 - P.BLADE_LAP, P.TIP_72, z, z + P.BLADE_T)


def blade():
    """AWS72: bare steel edge under the tongue"""
    return _blade_box()


def horn():
    x0, x1 = P.horn_x()
    y, z = P.horn_y(), P.SERVO_Z
    hw, tr, zt = P.HORN_W / 2, P.HORN_TIP_R, P.HORN_TOP - P.HORN_TIP_R
    s = _side([(y - hw, z), (y + hw, z), (y + tr, zt), (y - tr, zt)], x0, x1) + _cyl_x(tr, x0, x1, y, zt) + _cyl_x(P.HORN_HUB_R, x0, x1, y, z)
    return s - _cyl_x(P.ROD_D / 2 + 0.15, x0 - 1, x1 + 1, y, P.HORN_PIN_Z)


def pushrod():
    """steel wire bent at both ends: horn hole to arm cheek hole"""
    x, r = P.rod_x(), P.ROD_D / 2
    a, b = np.array([P.horn_y(), P.HORN_PIN_Z]), np.array(P.ROD_ARM)
    d = b - a
    L = float(np.linalg.norm(d))
    ang = float(np.degrees(np.arctan2(d[1], d[0])))
    m = (a + b) / 2
    s = Pos(x, *m) * Rot(ang, 0, 0) * Rot(90, 0, 0) * Cylinder(r, L)
    s += _cyl_x(r, P.horn_x()[0], x, *a) + _cyl_x(r, P.ARM_X + 0.3, x, *b)
    for q in (a, b):
        s += Pos(x, *q) * Sphere(r)
    return s


def pivot_cap():
    x0 = P.lug_x()[1]
    return _cyl_x(P.CAP_R, x0, x0 + P.CAP_T, P.PIVOT_Y, P.PIVOT_Z) - _cyl_x(P.PIVOT_D / 2 + 0.2, x0 - 1, x0 + 3, P.PIVOT_Y, P.PIVOT_Z)


# ---------------------------------------------------------------- side panels (+x built, -x mirrored)
def _rows(sections):
    """hull points of plan sections [(z, [(x, y) ...])]"""
    return [(x, y, z) for z, pts in sections for x, y in pts]


def _corner(cx, cy, r, a0, a1, n=5):
    """points of a rounded plan corner"""
    return [(cx + r * np.cos(t), cy + r * np.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]


def _bulge(plan, z_top):
    """hull rows of a pod: `plan(inset)` drawn in at the rounded top and bottom edges, full width between"""
    g = P.sole_z()
    return _rows([(z_top, plan(2.8)), (z_top - 0.8, plan(1.4)), (z_top - 2.4, plan(0.3)), (z_top - 4.0, plan(0.0)), (g + 3.0, plan(0.0)), (g + 1.0, plan(0.7)), (g, plan(1.8))])


def _rear_pod():
    x0, x1 = P.pod_x0(), P.SP_X
    y0, y1 = P.SP_REAR, P.WAIST[0][0]
    r = 4.5

    def plan(d):
        return [(x0, y0 + d / 2), *_corner(x1 - d - r, y0 + d / 2 + r, r, -90, 0), *_corner(x1 - d - r, y1 - r + 1.0, r, 0, 60), (x0, y1 + 3.5)]
    return _bulge(plan, P.REAR_TOP)


def _front_pod():
    x0, x1 = P.pod_x0(), P.SP_X
    y0, y1 = P.WAIST[1][1], P.AXLE_Y + P.well_half()
    r = 4.5

    def plan(d):
        return [(x0, y0 - 1.5), *_corner(x1 - d - r, y0 + r - 1.0, r, -60, 0), (x1 - d, y1 + 1.5), (x0, y1 + 1.5)]
    return _bulge(plan, P.POD_TOP)


def _nose(front):
    """the wedge across the front of the wheel and tub, from the pod to the arm"""
    x1, g = P.SP_X, P.sole_z()
    y0, y1, t = P.AXLE_Y + P.well_half(), P.NOSE_Y + 0.8, P.POD_TOP
    top = [(P.NOSE_X0, y0), (P.NOSE_X0, y1), (x1 - 6.5, y1 - 0.2), (x1 - 2.8, y0)]
    r = 5.0
    round_ = _corner(x1 - 1.0 - r, 43.0, r, 0, 70)
    if front == "forks":
        low = [(P.NOSE_X0, y0), (P.NOSE_X0, 49.6), (P.FORK_X0 + 6, 49.8), *round_, (x1 - 1.0, y0)]
    else:
        low = [(P.NOSE_X0, y0), (P.NOSE_X0, 59.6), (27.0, 53.0), (44.8, 48.9), *round_, (x1 - 1.0, y0)]
    mid = [(x1, y0), *_corner(x1 - r, 39.5, r, 0, 60)]
    return _rows([(t, top), (g, low), (g + 0.8, [(x, y - (0.3 if y > y1 else 0)) for x, y in low]), (g + 4.0, mid), (t - 4.0, [(x, min(y, y1 + 1.5)) for x, y in mid])])


def _nose_triangle():
    """photo: a triangle outline moulded into the wedge face"""
    a, b, c = (np.array(q) for q in ((P.NOSE_X0, P.NOSE_Y + 0.8, P.POD_TOP), (27.0, 52.7, P.sole_z() + 0.8), (44.8, 48.6, P.sole_z() + 0.8)))
    n = np.cross(c - a, b - a)
    n = n / np.linalg.norm(n) * (1 if np.cross(c - a, b - a)[1] > 0 else -1)
    pl = Plane(origin=tuple((a + b + c) / 3 + np.array([0, 0, 1.5])), x_dir=tuple(np.array([1.0, 0, 0]) - n * n[0]), z_dir=tuple(n))
    tri = [(-7.0, -3.5), (7.5, 4.0), (-5.0, 5.0)]
    m = np.mean(tri, axis=0)
    ring = Polygon(*tri, align=None) - Polygon(*[tuple(m + (np.array(q) - m) * 0.72) for q in tri], align=None)
    pts = _nose("short")
    return (extrude(pl * ring, 5.0) + extrude(pl * ring, -5.0)) & (_hull(pts) - _hull(pts, P.VENT_D))


def _fork_pts():
    x0, x1, g = P.FORK_X0, P.FORK_X1, P.sole_z()
    yb, yt = P.FORK_BARB_Y, P.FORK_TIP_Y
    root = [(x0, 40.0, z) for z in (g, P.fork_top(40))] + [(P.SP_X - 4.5, 40.0, P.fork_top(40)), (P.SP_X - 2.5, 40.0, g), (x1 + 0.6, 56.0, g), (x1 + 0.4, 56.0, P.fork_top(56))]
    neck = [(x0, 57.5, z) for z in (g, P.fork_top(57.5))]
    beam = [(x, y, z) for x in (x0, x1) for y in (50.0, yb + 1) for z in (g, P.fork_top(y))]
    barb = [(x, y, z) for x in (x0, x1) for y, z in ((yb, g), (yb, P.fork_top(yb) + P.FORK_BARB_H), (yt, g), (yt, g + 0.8))]
    return [root + neck, beam, barb]


def _web():
    """thin waist between the pods: outer skin beside the tub flank and a top lip over it"""
    (a, b), (c, d) = P.WAIST
    g = P.sole_z()
    x0 = P.FLANK_X + P.FIT / 2
    s = _box(x0, P.WEB_X, a - 1, d + 1, g + 2.3, P.WEB_TOP) + _box(P.MID_X + P.FIT, P.WEB_X, a - 1, d + 1, P.WEB_TOP - P.SKIN, P.WEB_TOP)
    # scooped flares where the waist runs out into the pods
    x1 = P.SP_X
    for pts in ([(x0, a - 2), (x1 - 2, a - 2), (x1 - 2, a + 0.3), (P.WEB_X + 3.5, b - 3), (P.WEB_X, b), (x0, b)],
                [(x0, c), (P.WEB_X, c), (P.WEB_X + 3.5, c + 3.2), (x1 - 2.5, d - 3), (x1 - 2.5, d + 2), (x0, d + 2)]):
        s += _plan(pts, g + 1.6, P.WEB_TOP + 0.6)
    return s


def side_panel(front="forks"):
    g = P.sole_z()
    solids = [_rear_pod(), _front_pod(), _nose(front)] + (_fork_pts() if front == "forks" else [])
    s = _web()
    for pts in solids:
        s += _hull(pts)
    for pts in solids:
        core = _hull(pts, P.SKIN, open_down=True)
        if core is not None:
            s -= core
    # hollow flares, keeping the skins
    f = P.FIT
    # clear the tyres and the tub
    for y in (P.AXLE_Y, -P.AXLE_Y):
        s -= _box(0, P.pod_x0(), y - P.well_half(), y + P.well_half(), -FAR, FAR)
    s -= _box(0, P.CH_W / 2 + f, -FAR, P.CH_FRONT + f, -FAR, FAR)
    s -= _box(0, P.MID_X + f, -P.FLANK_Y - f, P.FLANK_Y + f, -FAR, FAR)
    s -= _box(0, P.FLANK_X + f / 2, -P.FLANK_Y - f, P.FLANK_Y + f, -FAR, P.WEB_TOP - P.SKIN)
    for y in P.SIDE_SCREWS:
        s -= _cyl_x(P.CLEAR_D / 2, 0, FAR, y, P.SIDE_SCREW_Z) + _cyl_x(BUTTON_R, P.side_screw_x(), FAR, y, P.SIDE_SCREW_Z)
    if front == "short":
        s -= _nose_triangle()
    # tongue over the tub front
    s += _box(P.TAB_X - P.TAB_W / 2, P.TAB_X + P.TAB_W / 2, P.CH_FRONT - 1.2, P.NOSE_Y, P.POD_TOP - 3.0, P.POD_TOP + 1.0) & _tab_zone()
    # vents (photo: III and IIIII), leaning like the photo
    for y0, y1, top, n in ((P.SP_REAR + 7, P.WAIST[0][0] - 5.0, P.REAR_TOP, 2), (P.WAIST[1][1] + 3.5, P.AXLE_Y + 11.0, P.POD_TOP, 4)):
        for i in range(n):
            y = y0 + (y1 - y0) * (i + 0.5) / n
            s -= _box(P.SP_X - P.VENT_D, FAR, y - P.VENT_W / 2, y + P.VENT_W / 2, g + 3.5, top - 3.0)
    return s


def _tab_zone():
    """above the cut-back tub front edge, with a gap"""
    r, f = P.FRONT_RAMP, P.FIT
    y0 = P.CH_FRONT - r
    return _side([(y0 + f, P.CH_TOP + 1), (P.NOSE_Y, P.CH_TOP + 1), (P.NOSE_Y, 0), (P.CH_FRONT + f, 0), (P.CH_FRONT + f, P.CH_TOP - r - f + 1.0)], 0, FAR)


# ---------------------------------------------------------------- wheels
def tyre(sx=1, sy=1):
    x, y = P.TRACK_X, sy * P.AXLE_Y
    t = _cyl_x(P.WHEEL_R, x - P.WHEEL_W / 2, x + P.WHEEL_W / 2, y, 0) - _cyl_x(P.HUB_R, x - P.WHEEL_W, x + P.WHEEL_W, y, 0)
    return _mx(t, sx)


def hub(sx=1, sy=1):
    x0, y = P.tyre_x0(), sy * P.AXLE_Y
    h = _cyl_x(P.HUB_R, x0, x0 + P.WHEEL_W, y, 0) - _cyl_x(1.55, x0 - 1, x0 + P.SHAFT_BITE + 0.5, y, 0)
    h -= _cyl_x(P.HUB_R - 1.4, x0 + P.SHAFT_BITE + 1.9, x0 + P.WHEEL_W + 1, y, 0)
    return _mx(h, sx)


PARTS = {"chassis": chassis, "lid": lid, "cover_r": cover, "cover_l": lambda: _mx(cover()), "arm": arm, "horn": horn, "pushrod": pushrod,
         "pivot_cap": pivot_cap, "mark_01": mark_01, "blade": blade}


def build(part, sx=1, sy=1, front="forks"):
    if part == "tyre":
        return tyre(sx, sy)
    if part == "hub":
        return hub(sx, sy)
    if part == "arm_rail":
        return arm_rail(front)
    if part in ("side_r", "side_l"):
        return _mx(side_panel(front), 1 if part == "side_r" else -1)
    return PARTS[part]()


if __name__ == "__main__":
    for n in [*PARTS, "arm_rail", "side_r"]:
        for fr in (("forks", "short") if n in ("arm_rail", "side_r") else ("forks",)):
            s = build(n, front=fr)
            bb = s.bounding_box()
            print(f"{n:10s} {fr:6s} vol {s.volume:8.0f} solids {len(s.solids())} valid {s.is_valid} {tuple(round(v, 1) for v in (*bb.min, *bb.max))}")
