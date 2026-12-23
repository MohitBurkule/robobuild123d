"""Swinging arm: two sheet plates, servo horn, motor plate, ties, the drill bit; plus the forks and the idler pin."""

import build123d as bd

from . import params as P
from .geo import box, cyl, cyl_x, one, slab_x


def _world(points):
    return [(P.PIVOT_Y + r, P.PIVOT_Z + h) for r, h in points]


def _along(d):
    """Point on the plate's centre line, d from the pivot."""
    return P.PIVOT_Y + d * P.HORN_DIR[0], P.PIVOT_Z + d * P.HORN_DIR[1]


def arm_plate(side):
    x0, x1 = side * P.ARM_IN, side * (P.ARM_IN + P.ARM_T)
    s = slab_x(_world(P.ARM_OUTLINE), x0, x1, fillet=1.5)
    s = s.cut(slab_x(_world(P.FIN_HOLE), x0 - side, x1 + side, fillet=1.1))
    bore = P.PIN_R + 0.1 if side > 0 else 2.6          # idler pin / access to the servo's horn screw
    return one(s.cut(cyl_x(bore, x0 - side, x1 + side, P.PIVOT_Y, P.PIVOT_Z)))


def horn():
    """Single-arm servo horn: hub on the spline, arm screwed flat to the left plate."""
    x_plate = -P.ARM_IN
    arm_t = 3.6
    s = cyl_x(3.6, x_plate, P.SERVO_FACE_X - 0.05, P.PIVOT_Y, P.PIVOT_Z)
    end = P.HORN_SCREWS[-1] + 0.5
    a = bd.Solid.make_box(end, 6.0, arm_t).moved(bd.Location((0, -3.0, 0)))
    a = a.fuse(bd.Solid.make_cylinder(3.0, arm_t).moved(bd.Location((end, 0, 0))))
    pl = bd.Plane(origin=(x_plate, P.PIVOT_Y, P.PIVOT_Z), x_dir=(0, *P.HORN_DIR), z_dir=(1, 0, 0))
    s = s.fuse(a.moved(pl.location))
    return one(s.cut(cyl_x(1.1, x_plate - 1, P.SERVO_FACE_X + 1, P.PIVOT_Y, P.PIVOT_Z)))


def head():
    """Mint motor plate: guitar-pick plan, flanges down to the side screws."""
    z1 = P.PIVOT_Z + P.HEAD_TOP
    z0 = z1 - P.HEAD_T
    y_back, y_flange = P.PIVOT_Y + 58.0, P.PIVOT_Y + 72.0
    r = 11.0
    w = P.ARM_IN
    with bd.BuildSketch() as sk:
        with bd.Locations((0, P.MOTOR_Y)):
            bd.Circle(r)
        with bd.BuildLine():
            bd.Polyline((-w, y_back), (w, y_back), (w, y_flange), (r * 0.82, P.MOTOR_Y + r * 0.6),
                        (-r * 0.82, P.MOTOR_Y + r * 0.6), (-w, y_flange), close=True)
        bd.make_face()
    s = one(bd.extrude(sk.sketch, P.HEAD_T)).moved(bd.Location((0, 0, z0)))
    screw_z = P.PIVOT_Z + P.HEAD_SCREWS[0][1]
    for side in (1, -1):
        s = s.fuse(box(side * w, side * (w - 6.0), y_back, y_flange, screw_z - 3.2, z1))
    # groove that lifts the phase leads clear of the spinning bell
    s = s.cut(box(-1.6, 1.6, y_back - 1, P.MOTOR_Y - P.STATOR_PCR - 2.2, z0 - 1, z0 + 2.4))
    return one(s.cut(cyl(1.6, 20, (0, P.MOTOR_Y, z0 - 5), (0, 0, 1))))


def tie(i):
    """Yellow tie round the left plate, holding the phase leads to its inner face."""
    y, z = _along(P.TIES[i])
    lead, t = 4.0, 1.0
    bar = 0.5 * 19.0
    def ring(grow):
        return bd.Solid.make_box(P.ARM_T + lead + 2 * grow, 3.0 if grow else 5.0, 2 * (bar + grow)).moved(
            bd.Location((-(P.ARM_T + lead) / 2 - grow, -1.5 if grow else -2.5, -(bar + grow))))
    s = ring(t).cut(ring(0.0))
    pl = bd.Plane(origin=(-(P.ARM_IN + P.ARM_T - (P.ARM_T + lead) / 2), y, z), x_dir=(1, 0, 0),
                  z_dir=(0, -P.HORN_DIR[1], P.HORN_DIR[0]))
    return one(s.moved(pl.location))


def bit():
    """Turned steel bit: bored for the motor's 1.5 mm shaft, stepped, ground to a point. Local axis z, tip at -z."""
    r, l, tip = P.BIT_R, P.BIT_L, P.BIT_TIP
    prof = [(0, -l), (0.3, -l), (r - 0.3, -l + tip), (r - 0.3, -l + tip + 4), (r, -l + tip + 4.5), (r, 0), (0.75, 0),
            (0.75, -P.SHAFT_L - 0.2), (0, -P.SHAFT_L - 0.2)]
    face = bd.make_face(bd.Polyline(*[(a, 0, b) for a, b in prof], close=True)).faces()[0]
    return one(bd.Solid.revolve(face, 360, bd.Axis.Z))


def fork(x):
    """Harpoon fork, cut from sheet: shank on the floor, barbed head, tab bolted in the boss slot."""
    tip, barb = P.FORK_TIP_Y, P.FORK_BARB_Y
    y0 = P.Y_FRONT + 0.7
    def low(y):
        return 0.2 + 3.2 * (tip - y) / (tip - y0)
    front = P.BOSS_Y + 4.2
    pts = [(y0, low(y0)), (tip, 0.2), (tip - 0.3, 0.8), (barb, low(barb) + P.FORK_BARB), (barb - 1.6, low(barb) + P.FORK_BARB),
           (barb - 0.8, low(barb) + P.FORK_SHANK), (front + 3.0, low(front) + P.FORK_SHANK), (front, P.BOSS_Z + 2.5),
           (front - 1.5, P.FORK_SLOT_ROOF - 0.2), (P.BOSS_Y - 4.0, P.FORK_SLOT_ROOF - 0.2), (P.BOSS_Y - 5.5, 7.5), (y0, 7.0)]
    return one(slab_x(pts, x - P.FORK_T / 2, x + P.FORK_T / 2, fillet=0.4, inside_only=True))


def idler_pin():
    return cyl_x(P.PIN_R, P.BOX_X1 - P.BOX_WALL - 2.8, P.ARM_IN + P.ARM_T + 1.5, P.PIVOT_Y, P.PIVOT_Z)
