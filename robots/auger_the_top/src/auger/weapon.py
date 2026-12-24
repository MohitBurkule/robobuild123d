"""Swinging arm: two sheet plates, servo horn, motor plate, ties, the drill bit; plus the forks and the idler pin."""

import math

import build123d as bd

from . import params as P
from .geo import box, cyl, cyl_x, one, slab_x, span


def _world(points):
    return [(P.PIVOT_Y + r, P.PIVOT_Z + h) for r, h in points]


def _along(d, across=0.0):
    """Point on the plate, d along its centre line from the pivot and `across` above it."""
    c, s = P.HORN_DIR
    return P.PIVOT_Y + d * c - across * s, P.PIVOT_Z + d * s + across * c


def _flange(side, x0, x1, grow=0.0):
    """Side flange of the motor plate between two distances from the middle."""
    low = P.PIVOT_Z + P.HEAD_SCREWS[0][1] - P.HEAD_FLANGE_LOW
    past = P.FAR if grow else 0                                          # a seat runs out of the plate's front and top
    return box(side * x0, side * x1, P.PIVOT_Y + P.HEAD_BACK - grow, P.PIVOT_Y + P.HEAD_FRONT + past, low - grow,
               P.PIVOT_Z + P.HEAD_TOP + past)


def arm_plate(side):
    x0, x1 = side * P.ARM_IN, side * (P.ARM_IN + P.ARM_T)
    s = slab_x(_world(P.ARM_OUTLINE), x0, x1, fillet=P.ARM_CORNER_R)
    s = s.cut(slab_x(_world(P.FIN_HOLE), x0 - side, x1 + side, fillet=P.FIN_CORNER_R))
    s = s.cut(_flange(side, 0, P.ARM_IN + P.HEAD_SEAT, P.SEAT_GAP))      # shallow seat that keys the motor plate
    bore = P.PIN_R + P.SEAT_GAP if side > 0 else P.SERVO_ACCESS_R
    return one(s.cut(cyl_x(bore, x0 - side, x1 + side, P.PIVOT_Y, P.PIVOT_Z)))


def horn():
    """Single-arm servo horn: hub on the spline, arm screwed flat to the left plate, hub blended into the arm."""
    end, flare = P.HORN_SCREWS[-1] + P.HORN_TIP, P.HORN_HUB_R + P.ROUND
    pl = bd.Plane(origin=(-P.ARM_IN, P.PIVOT_Y, P.PIVOT_Z), x_dir=(0, *P.HORN_DIR), z_dir=(1, 0, 0))
    with bd.BuildSketch() as outline:
        bd.Circle(P.HORN_HUB_R)
        with bd.Locations((end / 2, 0)):
            bd.SlotCenterToCenter(end, P.HORN_W)
    arm = one(bd.extrude(outline.sketch, P.HORN_T))
    blend = bd.Solid.make_cylinder(flare, P.HORN_T + P.ROUND).cut(
        bd.Solid.make_torus(flare, P.ROUND).moved(bd.Location((0, 0, P.HORN_T + P.ROUND))))
    blend = blend.intersect(one(bd.extrude(outline.sketch, P.HORN_T + P.ROUND)))
    hub = bd.Solid.make_cylinder(P.HORN_HUB_R, P.SERVO_FACE_X - P.TOUCH / 2 + P.ARM_IN)
    s = one(hub.fuse(arm, *blend.solids())).moved(pl.location)
    return one(s.cut(cyl_x(P.HORN_BORE_R, -P.ARM_IN - 1, P.SERVO_FACE_X + 1, P.PIVOT_Y, P.PIVOT_Z)))


def head():
    """Mint motor plate: rounded nose over the motor, flanges down to the side screws."""
    z1 = P.PIVOT_Z + P.HEAD_TOP
    z0 = z1 - P.HEAD_T
    back, front = P.PIVOT_Y + P.HEAD_BACK, P.PIVOT_Y + P.HEAD_FRONT
    w = P.ARM_IN + P.HEAD_SEAT
    # tangent from the flange corner to the nose circle
    far, neck = P.ARM_IN, front + 2 * P.ROUND            # straight past the flange, room for its inside radius
    rise = P.MOTOR_Y - neck
    reach = math.hypot(far, rise)
    a = math.acos(P.HEAD_NOSE_R / reach) - math.atan2(rise, far)
    tx, ty = P.HEAD_NOSE_R * math.cos(a), P.MOTOR_Y + P.HEAD_NOSE_R * math.sin(a)
    with bd.BuildSketch() as sk:
        with bd.Locations((0, P.MOTOR_Y)):
            bd.Circle(P.HEAD_NOSE_R)
        with bd.BuildLine():
            bd.Polyline((-w, back), (w, back), (w, front), (far, front), (far, neck), (tx, ty), (-tx, ty),
                        (-far, neck), (-far, front), (-w, front), close=True)
        bd.make_face()
    s = one(bd.extrude(sk.sketch, P.HEAD_T)).moved(bd.Location((0, 0, z0)))
    s = s.fuse(*[_flange(side, P.ARM_IN - P.HEAD_FLANGE_T, w) for side in (1, -1)])
    # groove that lifts the phase leads clear of the spinning bell
    width, depth = P.LEAD_GROOVE
    end, roof = P.MOTOR_Y - P.HEAD_NOSE_R / 2, z0 + depth - width / 2     # round roof and end: no sharp corner to print
    s = s.cut(box(*span(0, width), back - 1, end, z0 - 1, roof), cyl(width / 2, end - back + 1, (0, back - 1, roof), (0, 1, 0)),
              cyl(width / 2, roof - z0 + 1, (0, end, z0 - 1), (0, 0, 1)), bd.Solid.make_sphere(width / 2, bd.Plane((0, end, roof)), -90, 90))
    return one(s.cut(cyl(width / 2, P.FAR, (0, P.MOTOR_Y, z0 - 1), (0, 0, 1))))


def tie(i):
    """Yellow tie round the left plate, holding the phase leads to its inner face."""
    inner = P.ARM_T + P.TIE_LEAD
    y, z = _along(P.TIES[i], P.TIE_UP)
    pl = bd.Plane(origin=(-(P.ARM_IN + P.ARM_T - inner / 2), y, z), x_dir=(1, 0, 0), z_dir=(0, *P.HORN_DIR))
    with bd.BuildPart() as ring:
        with bd.BuildSketch(pl):
            bd.RectangleRounded(inner + 2 * P.TIE_T, P.TIE_L + 2 * P.TIE_T, P.TIE_T)
            bd.Rectangle(inner, P.TIE_L, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=P.TIE_W / 2, both=True)
    return one(ring.part)


def bit():
    """Turned steel bit: bored for the motor's 1.5 mm shaft, stepped, ground to a point. Local axis z, tip at -z."""
    r, bottom, bore = P.BIT_R, -P.BIT_L, P.SHAFT_BORE_R
    waist, cone = r - P.BIT_WAIST, bottom + P.BIT_TIP
    neck, floor = cone + P.BIT_STEP, -P.SHAFT_L - P.SHAFT_CLEAR
    prof = [(0, bottom), (P.BIT_POINT_R, bottom), (waist, cone), (waist, neck), (r, neck + 2 * P.BIT_WAIST), (r, 0), (bore, 0),
            (bore, floor), (0, floor)]
    face = bd.make_face(bd.Polyline(*[(a, 0, b) for a, b in prof], close=True)).faces()[0]
    return one(bd.Solid.revolve(face, 360, bd.Axis.Z))


def fork(x):
    """Harpoon fork, cut from sheet: shank on the floor, barbed head, tab bolted in the boss slot."""
    tip, barb, y0 = P.FORK_TIP_Y, P.FORK_BARB_Y, P.FORK_SLOT_Y + P.FIT

    def low(y):
        return P.FORK_GROUND + P.FORK_RISE * (tip - y) / (tip - y0)

    ahead, shoulder, corner, top_back, rear_back = P.FORK_TAB
    front, roof = P.BOSS_Y + ahead, P.FORK_SLOT_ROOF - P.SNUG
    (chisel, edge), (hook, dip), (heel, heel_low) = P.FORK_TIP, P.BARB_BACK, P.FORK_HEEL
    pts = [(y0, low(y0)), (tip, P.FORK_GROUND), (tip - chisel, edge), (barb, low(barb) + P.FORK_BARB),
           (barb - hook, low(barb) + P.FORK_BARB), (barb - dip, low(barb) + P.FORK_SHANK),
           (front + P.FORK_NECK_L, low(front) + P.FORK_SHANK), (front, P.BOSS_Z + shoulder), (front - corner, roof),
           (P.BOSS_Y - top_back, roof), (P.BOSS_Y - rear_back, heel), (y0, heel_low)]
    s = slab_x(pts, x - P.FORK_T / 2, x + P.FORK_T / 2, fillet=P.FORK_CORNER_R, inside_only=True)
    hole, height = P.FORK_HOLE
    return one(s.cut(cyl_x(hole, x - P.FORK_T, x + P.FORK_T, P.BOSS_Y, height)))


def lead_path():
    """Points of the phase leads: out of the servo box, up the inside of the left plate, into the motor plate's groove."""
    groove = (0, P.PIVOT_Y + P.HEAD_BACK - 1, P.HEAD_BOT_Z + P.LEAD_GROOVE[1] / 2 - P.SNUG)
    return [*P.LEAD_EXIT, *[(P.LEAD_X, *_along(*d)) for d in P.LEAD_RUN], groove]


def idler_pin():
    return cyl_x(P.PIN_R, P.BOX_X1 - P.BOX_WALL - P.PIN_DEPTH, P.ARM_IN + P.ARM_T + P.PIN_HEAD, P.PIVOT_Y, P.PIVOT_Z)
