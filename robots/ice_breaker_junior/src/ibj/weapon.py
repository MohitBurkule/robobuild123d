"""Weapon module: core, two arms with their pods, cover, horns, strap, disc and shaft."""
import math

import build123d as bd

from . import params as P
from .screws import cut
from .shapes import box, hull_yz, side, xcyl, xy, yz, zcyl


def _hump(drop=0.0, rear=P.ARM_REAR, front=26.0, z0=P.ARM_Z0):
    """Side outline of the hump, lowered by `drop` (the arms sit under the cover)."""
    r = P.HUMP_ROUND - drop
    cz = P.hump_top(P.HUMP_REAR_Y) - drop - r
    cy = rear + r
    rounded = [(cy + r * math.cos(math.radians(a)), cz + r * math.sin(math.radians(a))) for a in (180, 165, 150, 135, 120, 106)]
    return [(rear, z0)] + rounded + [(front, P.hump_top(front) - drop), (front, z0)]


def core():
    """Printed spine: screwed down into the tub, the arms bolt to its flanks."""
    x, y0, y1, z0 = P.CORE_X, P.CORE_Y0, P.CORE_Y1, P.CORE_Z0
    zf = z0 + P.CORE_FLOOR_T
    s = box(-x, x, y0, y1, z0, zf)
    s += box(P.DISC_X1 + P.RUN, x, y0, P.CORE_NOSE_Y, z0, zf)
    for sg in (1, -1):
        s -= box(sg * (x + 1), sg * (x - P.HOOK_W - P.FIT), y0 - 1, y0 + P.HOOK_L, z0 - 1, z0 + P.HOOK_T + P.FIT)
        s += box(sg * x, sg * (x - P.PLATE + 0.4), y0 + 3.7, y1 - 3.0, z0, P.CORE_TOP)
        for y, z in P.ARM_SCREWS:
            s += xcyl(P.BOSS_R, sg * x, sg * (x - P.INSERT_L - 0.2), y, z)
            s += box(sg * x, sg * (x - P.INSERT_L - 0.2), y - 1.0, y + 1.0, z0, z)
    s -= xcyl(P.DISC_R + P.RUN, P.DISC_X0 - P.RUN, P.DISC_X1 + P.RUN, P.AXLE_Y, P.AXLE_Z)
    return cut(s, "core")


def _lug_yz():
    return P.polar(P.LOCK_R + 0.6, P.LOCK_DEG)


def arm(sgn):
    """One side plate of the hump with its round pod; right holds the motor, left the outer bearing."""
    pid = "arm_r" if sgn > 0 else "arm_l"
    ay, az = P.AXLE_Y, P.AXLE_Z
    plate = yz(_hump(P.COVER_T, front=22.0), P.ARM_X0, P.ARM_X1)
    rim_in = P.POD_IN_R if sgn > 0 else -P.POD_IN_L
    ly, lz = _lug_yz()
    pod = hull_yz([(ay, az, P.POD_R)], rim_in, P.POD_WALL_X1)
    pod += hull_yz([(ly, lz, 3.2), (ay + 3, az + 4, 6)], P.POD_WALL_X0 - 3.0, P.POD_WALL_X1)
    pod += xcyl(3.2, rim_in + 0.6, P.POD_WALL_X1, ly, lz)
    # beak: sloping deflector from the pod's crown out to the lid
    s = plate + pod + _beak()
    s -= xcyl(P.POD_R - P.POD_RIM, -20, P.POD_WALL_X0, ay, az)
    s -= box(-60, P.ARM_X0 - 6.0, -60, 80, 0, 80) if sgn < 0 else box(-60, -50, -60, 80, 0, 80)
    s -= box(P.POD_WALL_X1 + 0.1, 60, -60, P.LID_FRONT + P.FIT, 0, P.ARM_Z0)      # the beak stops above the lid
    bosses = None
    for y, z in P.HORN_SCREWS:
        b = xcyl(P.BOSS_R, P.ARM_X1 - 0.2, P.ARM_X1 - P.INSERT_L - 1.0, y, z)
        bosses = b if bosses is None else bosses + b
    x, y = P.HT_SCREW
    top = P.hump_top(y) - P.COVER_T
    ht = box(P.HT_IN, P.ARM_X1, y - P.BOSS_R, y + P.BOSS_R, top - P.INSERT_L - 4.4, top + 2) & yz(
        _hump(P.COVER_T, front=22.0), 0, 20)
    s += (bosses & yz(_hump(P.COVER_T, front=22.0), 0, 20)) + ht
    if sgn < 0:
        s += xcyl(P.BRG_R + 1.8, -P.BRG_X1, P.POD_WALL_X0 + 0.5, ay, az)
        for a in P.DISC_BOLT_DEG:       # hex key reaches the disc screws through the pod wall
            y, z = P.polar(P.DISC_BOLT_R, a)
            s -= xcyl(P.KEY_R, P.POD_WALL_X0 - 1, 60, y, z)
    s = side(s, sgn)
    ly, lz = P.polar(P.LOCK_R, P.LOCK_DEG)
    s -= xcyl(P.LOCK_D / 2, -40, 40, ly, lz)
    if sgn < 0:
        s -= xcyl(P.BRG_R, P.BRG_X1 - P.BRG_T, 0, ay, az)
    else:
        s -= _phase_port()
    return cut(s, pid)


def _phase_port():
    """Slot at the back of the motor pod where the three phase leads leave."""
    return box(P.POD_WALL_X0 - 4.0, P.POD_WALL_X0 + 0.01, P.AXLE_Y - P.POD_R - 2, P.AXLE_Y - 7.0, P.AXLE_Z - 11.5, P.AXLE_Z - 5.5)


def _beak():
    """Flat 2 mm plate through three photo points, drawn in its own plane."""
    t, f, r, b, c = (bd.Vector(*p) for p in P.BEAK)
    n = (f - t).cross(r - t).normalized()
    if n.X < 0:
        n = -n
    flat = [p - n * (p - t).dot(n) for p in (t, f, b, r, c)]
    face = bd.make_face(bd.Polyline(*flat, close=True))
    plate = bd.extrude(face, P.PLATE, dir=tuple(-n))
    web = yz([(30.0, 24.7), (39.0, 25.6), (39.6, 28.6), (30.0, 34.0)], P.POD_WALL_X0, 30) & _under(flat, n)
    return plate + web


def _under(flat, n):
    face = bd.make_face(bd.Polyline(*flat, close=True))
    return bd.extrude(face, 14.0, dir=(-1, 0, 0))


def cover():
    s = yz(_hump(0.0, rear=P.ARM_REAR - P.COVER_T, front=P.COVER_FRONT), -P.ARM_X1, P.ARM_X1)
    s -= yz(_hump(P.COVER_T, rear=P.ARM_REAR, front=60.0, z0=0), -50, 50)
    # slot for the disc, open to the front (the window in the photos)
    s -= box(P.DISC_X0 - P.RUN, P.WINDOW_X1, P.WINDOW_Y0, 60, 0, 80)
    s -= xcyl(P.POD_R + P.FIT, -50, 50, P.AXLE_Y, P.AXLE_Z)
    s -= xcyl(P.DISC_R + 1.2, P.DISC_X0 - P.RUN, P.DISC_X1 + P.RUN, P.AXLE_Y, P.AXLE_Z)
    # two tongues reach under the core's rear corners: hook the back, swing down, two screws in front
    for sg in (1, -1):
        xo, xi = sg * P.CORE_X, sg * (P.CORE_X - P.HOOK_W)
        s += box(xo, xi, P.ARM_REAR - P.COVER_T, P.ARM_REAR, P.CORE_Z0 + 0.1, P.ARM_Z0 + 1)
        s += box(xo, xi, P.ARM_REAR - P.COVER_T, P.CORE_Y0 + P.HOOK_L - P.FIT, P.CORE_Z0 + 0.1, P.CORE_Z0 + P.HOOK_T)
    return cut(s, "cover")


def horn(sgn):
    ys, zs = zip(*P.HORN_SCREWS)
    ty, tz = P.HORN_TIP
    s = hull_yz([(ys[1], zs[1], P.HORN_R1), (ys[0], zs[0] + 5.0, P.HORN_R0), (ty, tz, P.HORN_R1)], P.ARM_X1, P.ARM_X1 + P.HORN_T)
    s -= xcyl(P.POD_R + P.FIT, 0, 40, P.AXLE_Y, P.AXLE_Z)
    s -= xcyl(1.1, 0, 40, (ys[0] + ty) / 2, zs[0] + 8.0)
    return cut(side(s, sgn), "horn_r" if sgn > 0 else "horn_l")


def strap():
    (y0, z0), (y1, z1) = P.ARM_SCREWS
    x0, x1, r = P.ARM_X1, P.ARM_X1 + P.STRAP_T, P.STRAP_R
    ym, zm = (y0 + y1) / 2 - 2.6, z0 - 1.6
    s = hull_yz([(y0, z0, r), (ym, zm, r * 0.62)], x0, x1) + hull_yz([(ym, zm, r * 0.62), (y1, z1, r)], x0, x1)
    return cut(s, "strap")


def disc():
    """Three teeth: 77 degree arcs at full radius joined by flats, laser cut from 3 mm steel plate."""
    r, half = P.DISC_R, P.DISC_ARC / 2
    edges = []
    pt = lambda a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    n = P.DISC_TEETH
    for k in range(n):
        c = P.DISC_PHASE + 360.0 / n * k
        edges.append(bd.ThreePointArc(pt(c - half), pt(c), pt(c + half)))
        edges.append(bd.Line(pt(c + half), pt(c + 360.0 / n - half)))
    plate = bd.extrude(bd.make_face(bd.Wire(edges)), P.DISC_T)
    s = bd.Pos(P.DISC_X0, P.AXLE_Y, P.AXLE_Z) * bd.Plane.YZ.location * plate
    s -= xcyl(P.BELL_BOSS_R, -30, 30, P.AXLE_Y, P.AXLE_Z)
    for k in range(n):
        y, z = P.polar(P.LOCK_R, P.LOCK_DEG + 360.0 / n * k)
        s -= xcyl(P.LOCK_D / 2, -30, 30, y, z)
    return cut(s, "weapon")


def wshaft():
    return xcyl(P.SHAFT_R, P.WSHAFT_X0, P.WSHAFT_X1, P.AXLE_Y, P.AXLE_Z)


def wbearing():
    return xcyl(P.BRG_R, P.BRG_X1 - P.BRG_T, P.BRG_X1, P.AXLE_Y, P.AXLE_Z) - xcyl(P.SHAFT_R, -40, 40, P.AXLE_Y, P.AXLE_Z)
