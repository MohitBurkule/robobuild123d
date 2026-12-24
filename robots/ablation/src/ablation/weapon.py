"""Hammer arm with its gear, servo pinion, hook disc and the printed cup that carries the disc on the motor bell."""

from functools import lru_cache
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt

import build123d as b

from . import params as P
from .shapes import box, cut, fuse, one, rod, yz


TOOTH_HALF = (0.32, 0.225, 0.10)   # tooth half width at root, pitch and tip circle, as a fraction of the pitch angle
SPLINE_R, HORN_SCREW_R, SPLINE_X = 2.4, 1.1, 0.4
FAR = 40.0


def gear_blank(phase, x0, x1):
    """Trapezoid-tooth spur gear about the x axis through the origin; a tooth points at angle `phase` (rad, from +y)."""
    n, rp = P.GEAR_N, P.GEAR_M * P.GEAR_N / 2
    rr, rt = P.GEAR_ROOT, rp + P.GEAR_M
    half = dict(zip((rr, rp, rt), TOOTH_HALF))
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


def arm(wrap=0.0):
    """Printed hammer arm; `wrap` adds the tape over the lead bundle that the later build has on its beam."""
    h, x0, x1 = P.ARM_H / 2, P.ARM_X0, P.ARM_X1
    end = -(P.ARM_L - P.HEAD_REACH)
    beam = box((x0, x1), (end, -P.BEAR_R - P.RIB / 2), (-h, h))
    beam = beam.chamfer(P.ARM_EDGE, None, beam.edges().filter_by(b.Axis.Y))
    w, hub = P.BEAR_X0 - P.RIB / 2, P.BEAR_X0 - P.ARM_GAP
    tip, gw = P.GEAR_M * (P.GEAR_N / 2 + 1) + P.SEAM, P.GEAR_W / 2
    neck = box((-w, w), (-tip - P.RIB, 0), (-h, h))
    half = P.TONGUE_H / 2 + P.FIT / 2
    pocket = box((P.HEAD_X0, x1 + 1), (end - 1, end + P.TONGUE_L + P.SEAM), (-half, half))
    parts = [cut(beam, pocket), neck]
    if wrap:
        parts.append(box((x0 + P.ARM_EDGE, P.HEAD_X0), (end, -tip - P.RIB + P.FUSE), (h - P.FUSE, h + wrap)))
    s = _tilt(fuse(*parts))
    s = fuse(s, rod(P.GEAR_ROOT, (-hub, P.ARM_Y, P.ARM_Z), (1, 0, 0), 2 * hub))
    # room for the tooth ring, which prints with the arm but is its own part (arm_gear)
    core = rod(P.GEAR_BORE_R + P.FUSE, (-gw, P.ARM_Y, P.ARM_Z), (1, 0, 0), P.GEAR_W)
    s = cut(s, cut(_tilt(box((-gw, gw), (-tip, tip), (-tip, tip))), core))
    return cut(s, rod(P.PIVOT_BORE_R, (-FAR, P.ARM_Y, P.ARM_Z), (1, 0, 0), 2 * FAR))


def arm_gear():
    """Tooth ring of the arm, one print with it."""
    g = gear_blank(MESH, -P.GEAR_W / 2, P.GEAR_W / 2).moved(b.Location((0, P.ARM_Y, P.ARM_Z)))
    return cut(g, rod(P.GEAR_BORE_R, (-FAR, P.ARM_Y, P.ARM_Z), (1, 0, 0), 2 * FAR))


def head_plate(foot=0.0):
    """Round carbon motor plate; its tongue lies in the notch of the arm and carries the safety-pin hole.
    `foot` adds the later rest foot: a shank that far below the rim with a toe to the rear."""
    x0, t = P.HEAD_X0, P.HEAD_T
    tongue = box((x0, x0 + t), (-P.ARM_L, -(P.ARM_L - P.HEAD_REACH) + P.TONGUE_L), (-P.TONGUE_H / 2, P.TONGUE_H / 2))
    s = fuse(rod(P.HEAD_R, (x0, -P.ARM_L, 0), (1, 0, 0), t), tongue)
    corners = [e for e in s.edges().filter_by(b.Axis.X) if abs(e.center().Z) < P.TONGUE_H and e.center().Y < -P.ARM_L + P.HEAD_R]
    s = s.fillet(P.TONGUE_R, corners)
    if foot:
        low, hw = P.HEAD_R + foot, P.FOOT_W / 2
        shape = [(hw, 0), (hw, -low), (-hw - P.FOOT_TOE, -low), (-hw - P.FOOT_TOE, P.FLANGE_LIP - low), (-hw, P.FLANGE_LIP - low), (-hw, 0)]
        shank = yz([(y - P.ARM_L + P.FOOT_Y, z) for y, z in shape], x0, x0 + t)
        inner = [e for e in shank.edges().filter_by(b.Axis.X) if (e.center() - b.Vector(e.center().X, -hw - P.ARM_L + P.FOOT_Y, P.FLANGE_LIP - low)).length < P.SEAM]
        s = fuse(s, shank.fillet(P.TONGUE_R, inner))
        roots = [(y - P.ARM_L, -sqrt(P.HEAD_R ** 2 - y ** 2)) for y in (P.FOOT_Y - hw, P.FOOT_Y + hw)]     # where the shank leaves the round
        s = s.fillet(P.TONGUE_R / 2, [e for e in s.edges().filter_by(b.Axis.X) if min(hypot(e.center().Y - y, e.center().Z - z) for y, z in roots) < P.SEAM])
    s = _tilt(s)
    return cut(s, rod(P.LOCK_PIN_R, (0, *P.on_arm(P.LOCK_R)), (1, 0, 0), FAR), rod(P.BASE_BORE_R, (0, *P.WPN[1:]), (1, 0, 0), FAR))


def pinion():
    """Servo gear: pressed on the output spline, M2 horn screw through the middle."""
    g = gear_blank(MESH + pi + pi / P.GEAR_N, -P.GEAR_W / 2, P.GEAR_W / 2)
    return cut(g, rod(HORN_SCREW_R, (-FAR, 0, 0), (1, 0, 0), 2 * FAR), rod(SPLINE_R, (-FAR, 0, 0), (1, 0, 0), FAR + SPLINE_X)).moved(b.Location((0, P.PIN_Y, P.PIN_Z)))


# hook in the disc plane (u forward, v up, mm), traced from the AWS 72 and 74 photos: straight back and tip, then the
# spline down the hooked front edge; window corners
HOOK_BACK = ((-15.6, 0.0), (-15.6, 24.0), (-9.0, 27.9), (-5.4, 29.4), (-5.6, 24.0))
HOOK_FRONT = (HOOK_BACK[-1], (-2.6, 18.3), (6.0, 14.1), (12.0, 8.1))
WINDOW, WINDOW_R = ((-12.6, 14.2), (-12.6, 22.4), (-9.8, 24.4), (-6.6, 17.6)), 0.8


def _hook():
    pts, front = [b.Vector(*q) for q in HOOK_BACK], [b.Vector(*q) for q in HOOK_FRONT]
    edges = [b.Edge.make_line(p, q) for p, q in zip(pts, pts[1:])]
    edges += [b.Edge.make_spline(front), b.Edge.make_line(front[-1], b.Vector()), b.Edge.make_line(b.Vector(), pts[0])]
    return b.Face(b.Wire(edges))


def _window():
    w = b.Face(b.Wire.make_polygon([b.Vector(*q) for q in WINDOW], close=True))
    return w.fillet_2d(WINDOW_R, w.vertices())


PROBES, PROBE_R = 16, 0.05


def _notches(sheet):
    """Vertical edges at the sharp inside corners where hook and ring outlines cross."""
    out = []
    for e in sheet.edges().filter_by(b.Axis.Z):
        p = e.center()
        ring = [p + b.Vector(PROBE_R * cos(t), PROBE_R * sin(t), 0) for t in (2 * pi * k / PROBES for k in range(PROBES))]
        if sum(sheet.is_inside(q) for q in ring) > PROBES / 2 + 1:
            out.append(e)
    return out


def _blank(offset):
    """Disc sheet, lower face on the XY plane; the ring centre sits `offset` from the spin axis to counterweight the hook."""
    up = lambda f: b.Solid.extrude(f if f.normal_at().Z > 0 else -f, b.Vector(0, 0, P.DISC_T))
    ring = b.Solid.make_cylinder(P.RING_R, P.DISC_T).moved(b.Location((*offset, 0)))
    bore = b.Solid.make_cylinder(P.CUP_R + P.FORK_GAP, P.DISC_T)
    y, z = P.on_arm(P.LOCK_R)
    pin = b.Solid.make_cylinder(P.LOCK_PIN_R, P.DISC_T).moved(b.Location((y - P.WPN[1], z - P.WPN[2], 0)))
    s = one(cut(fuse(ring, up(_hook())), up(_window()), bore, pin))
    corners = _notches(s)
    return s.fillet(P.DISC_CORNER_R, corners) if corners else s


TRIES = 12


@lru_cache
def ring_offset():
    """Ring centre that puts the disc's centre of mass on the spin axis (fixed-point iteration on the moment)."""
    area = pi * P.RING_R ** 2 * P.DISC_T
    x = y = 0.0
    for _ in range(TRIES):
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


EARS, EAR_WEB = 4, 4.8
SLOT_HW = 0.7


def cup():
    y, z = P.WPN[1:]
    x0 = P.CUP_END - P.CUP_CAP
    s = rod(P.CUP_R, (x0, y, z), (1, 0, 0), P.FLANGE_X1 - x0)
    s = fuse(s, rod(P.CUP_R + P.FLANGE_LIP, (P.FLANGE_X0, y, z), (1, 0, 0), P.FLANGE_X1 - P.FLANGE_X0))
    for k in range(EARS):
        a = pi / 4 + 2 * pi * k / EARS
        c = (P.FLANGE_X0, y + P.EAR_R * cos(a), z + P.EAR_R * sin(a))
        web = box((P.FLANGE_X0, P.FLANGE_X1), (0, P.EAR_R), (-EAR_WEB / 2, EAR_WEB / 2))
        web = web.rotate(b.Axis.X, degrees(a)).moved(b.Location((0, y, z)))
        s = fuse(s, rod(P.EAR_BOSS, c, (1, 0, 0), P.FLANGE_X1 - P.FLANGE_X0), web)
    # crossed slots join the shaft hole and the cap screw holes, no slivers between them
    slot = box((x0 - 1, P.CUP_END), (-P.CAP_PCR, P.CAP_PCR), (-SLOT_HW, SLOT_HW))
    slots = [slot.rotate(b.Axis.X, degrees(t * pi / EARS)).moved(b.Location((0, y, z))) for t in (1, -1)]
    return cut(s, *slots, rod(P.CUP_IR, (P.CUP_END, y, z), (1, 0, 0), FAR))
