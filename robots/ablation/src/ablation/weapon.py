"""Hammer arm with its gear, servo pinion, hook disc and the printed cup that carries the disc on the motor bell."""

from functools import lru_cache
from math import atan2, cos, degrees, pi, radians, sin

import build123d as b

from . import params as P
from .shapes import box, cut, fuse, one, rod, yz


def gear_blank(phase, x0, x1):
    """Trapezoid-tooth spur gear about the x axis through the origin; a tooth points at angle `phase` (rad, from +y)."""
    m, n = P.GEAR_M, P.GEAR_N
    rp, rt, rr = m * n / 2, m * n / 2 + m, m * n / 2 - 1.25 * m
    half = {rr: 0.32, rp: 0.225, rt: 0.10}         # tooth half width as a fraction of the pitch angle
    step = 2 * pi / n
    pts = []
    for k in range(n):
        a = phase + k * step
        for r, s in ((rr, -1), (rp, -1), (rt, -1), (rt, 1), (rp, 1), (rr, 1)):
            t = a + s * half[r] * step
            pts.append((r * cos(t), r * sin(t)))
    return yz(pts, x0, x1)


MESH = atan2(P.PIN_Z - P.ARM_Z, P.PIN_Y - P.ARM_Y)      # direction arm axis -> pinion axis


def _tilt(s):
    """Arm frame (beam along -y through the origin) to world."""
    return s.rotate(b.Axis.X, -P.ARM_DEG).moved(b.Location((0, P.ARM_Y, P.ARM_Z)))


def arm():
    h, x0, x1 = P.ARM_H / 2, P.ARM_X0, P.ARM_X1
    end = -(P.ARM_L - P.HEAD_REACH)
    beam = box(x0, x1, end, -P.BEAR_R - 0.6, -h, h)
    beam = beam.chamfer(1.2, None, beam.edges().filter_by(b.Axis.Y))
    neck = box(-P.BEAR_X0 + 0.9, P.BEAR_X0 - 0.9, -P.BEAR_R - 2.6, 0, -h, h)
    notch = box(P.HEAD_X0, x1 + 1, end - 1, end + P.TONGUE_L + 0.2, -h - 1, h + 1)
    s = _tilt(fuse(cut(beam, notch), neck))
    root = 0.5 * P.GEAR_M * P.GEAR_N - 1.25 * P.GEAR_M
    hubw = P.BEAR_X0 - 0.3
    gear = gear_blank(MESH, -P.GEAR_W / 2, P.GEAR_W / 2).moved(b.Location((0, P.ARM_Y, P.ARM_Z)))
    s = fuse(s, rod(root, (-hubw, P.ARM_Y, P.ARM_Z), (1, 0, 0), 2 * hubw), gear)
    return cut(s, rod(1.6, (-20, P.ARM_Y, P.ARM_Z), (1, 0, 0), 40))


def head_plate():
    """Round carbon motor plate; its tongue lies in the notch of the arm and carries the safety-pin hole."""
    x0, t = P.HEAD_X0, P.HEAD_T
    tongue = box(x0, x0 + t, -P.ARM_L, -(P.ARM_L - P.HEAD_REACH) + P.TONGUE_L, -P.ARM_H / 2, P.ARM_H / 2)
    s = fuse(rod(P.HEAD_R, (x0, -P.ARM_L, 0), (1, 0, 0), t), tongue)
    corners = [e for e in s.edges().filter_by(b.Axis.X) if abs(e.center().Z) > P.ARM_H / 2 - 0.01 and e.center().Y < -P.ARM_L + P.HEAD_R]
    s = _tilt(s.fillet(2.0, corners))
    return cut(s, rod(P.LOCK_PIN_R, (x0 - 1, *P.on_arm(P.LOCK_R)), (1, 0, 0), 9), rod(2.2, (x0 - 1, *P.WPN[1:]), (1, 0, 0), 9))


def pinion():
    """Servo gear: pressed on the output spline, M2 horn screw through the middle."""
    g = gear_blank(MESH + pi + pi / P.GEAR_N, -P.GEAR_W / 2, P.GEAR_W / 2)
    return cut(g, rod(1.1, (-9, 0, 0), (1, 0, 0), 20), rod(2.4, (-9, 0, 0), (1, 0, 0), 9.4)).moved(b.Location((0, P.PIN_Y, P.PIN_Z)))


def _hook():
    """Hook outline in the disc plane (u = forward, v = up), axis at the origin."""
    v, t, back = b.Vector, P.TIP_R, -15.6
    pts = [v(back, 0), v(back, 0.80 * t), v(-9.0, 0.93 * t), v(-5.4, t - 0.6), v(-5.6, 0.80 * t)]
    nose = [pts[-1], v(-2.6, 0.61 * t), v(6.0, 0.47 * t), v(12.0, 0.27 * t)]
    edges = [b.Edge.make_line(p, q) for p, q in zip(pts, pts[1:])]
    edges += [b.Edge.make_spline(nose), b.Edge.make_line(nose[-1], v(0, 0)), b.Edge.make_line(v(0, 0), pts[0])]
    return b.Face(b.Wire(edges))


def _window():
    w = b.Face(b.Wire.make_polygon([b.Vector(*q) for q in ((-12.6, 14.2), (-12.6, 22.4), (-9.8, 24.4), (-6.6, 17.6))], close=True))
    return w.fillet_2d(0.8, w.vertices())


def _notches(sheet):
    """Vertical edges at the sharp inside corners where hook and ring outlines cross."""
    out = []
    for e in sheet.edges().filter_by(b.Axis.Z):
        p = e.center()
        ring = [p + b.Vector(0.05 * cos(t), 0.05 * sin(t), 0) for t in (k * pi / 8 for k in range(16))]
        if sum(sheet.is_inside(q) for q in ring) > 9:
            out.append(e)
    return out


def _blank(offset):
    """Disc sheet, lower face on the XY plane; the ring centre sits `offset` from the spin axis to counterweight the hook."""
    up = lambda f: b.Solid.extrude(f if f.normal_at().Z > 0 else -f, b.Vector(0, 0, P.DISC_T))
    ring = b.Solid.make_cylinder(P.RING_R, P.DISC_T).moved(b.Location((*offset, 0)))
    bore = b.Solid.make_cylinder(P.CUP_R + 0.1, P.DISC_T)
    y, z = P.on_arm(P.LOCK_R)
    pin = b.Solid.make_cylinder(P.LOCK_PIN_R, P.DISC_T).moved(b.Location((y - P.WPN[1], z - P.WPN[2], 0)))
    s = one(cut(fuse(ring, up(_hook())), up(_window()), bore, pin))
    corners = _notches(s)
    return s.fillet(0.6, corners) if corners else s


@lru_cache
def ring_offset():
    """Ring centre that puts the disc's centre of mass on the spin axis (fixed-point iteration on the moment)."""
    area = pi * P.RING_R ** 2 * P.DISC_T
    x = y = 0.0
    for _ in range(12):
        s = _blank((x, y))
        c = s.center(b.CenterOf.MASS) * s.volume
        if c.length < 1.0:
            break
        x, y = x - c.X / area, y - c.Y / area
    return x, y


def disc():
    s = _blank(ring_offset())
    # plane (u, v) -> world (y, z), thickness along +x
    return s.moved(b.Location(b.Plane(origin=(P.FLANGE_X0 - P.DISC_T, *P.WPN[1:]), x_dir=(0, 1, 0), z_dir=(1, 0, 0))))


def cup():
    y, z = P.WPN[1:]
    x0 = P.CUP_END - P.CUP_CAP
    s = rod(P.CUP_R, (x0, y, z), (1, 0, 0), P.FLANGE_X1 - x0)
    s = fuse(s, rod(P.CUP_R + P.FLANGE_LIP, (P.FLANGE_X0, y, z), (1, 0, 0), P.FLANGE_X1 - P.FLANGE_X0))
    for k in range(4):
        a = pi / 4 + k * pi / 2
        c = (P.FLANGE_X0, y + P.EAR_R * cos(a), z + P.EAR_R * sin(a))
        web = box(P.FLANGE_X0, P.FLANGE_X1, 0, P.EAR_R, -P.EAR_BOSS * 0.9, P.EAR_BOSS * 0.9)
        web = web.rotate(b.Axis.X, degrees(a)).moved(b.Location((0, y, z)))
        s = fuse(s, rod(P.EAR_BOSS, c, (1, 0, 0), P.FLANGE_X1 - P.FLANGE_X0), web)
    s = cut(s, rod(P.SHAFT_R + 0.2, (x0 - 1, y, z), (1, 0, 0), 9))
    return cut(s, rod(P.CUP_IR, (P.CUP_END, y, z), (1, 0, 0), 30))
