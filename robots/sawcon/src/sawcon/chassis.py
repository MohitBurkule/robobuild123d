"""Orange tub (two pods, cross box, ears and plough nose in one print), the two clear lids and the bent plough."""

from __future__ import annotations

import math

import build123d as bd

from . import params as P
from .shapes import blend, hull, rod_x, rod_z, round_inside_corners, rounded, slab_x, solid, span

SIDES = (-1, 1)


def _sx(side, a, b):
    return tuple(sorted((side * a, side * b)))


def _bulge(side, wall=0.0):
    """Armoured bulge between the wheels: upright low down, sloping in to the lid edge."""
    (ty0, ty1), (y0, y1), over = P.BULGE_TOP_Y, P.BULGE_Y, P.POD_X
    low = [(P.BULGE_ROOT_X, ty0), (over, ty0), (P.BULGE_X, y0), (P.BULGE_X, y1), (over, ty1), (P.BULGE_ROOT_X, ty1)]
    top = [(P.BULGE_ROOT_X, ty0), (P.BULGE_TOP_X, ty0), (P.BULGE_TOP_X, ty1), (P.BULGE_ROOT_X, ty1)]
    pts = [(side * x, y, z) for z in (P.Z_BELLY, P.BULGE_Z) for x, y in low] + [(side * x, y, P.Z_DECK) for x, y in top]
    return hull(pts, wall, open_up=1.0) if wall else hull(pts)


def _pod(side):
    """Outside of one pod: wide at the rear slot, narrow beside the channel."""
    return (span(_sx(side, P.SLOT_X, P.POD_X), (P.Y_REAR, P.Y_FRONT), (P.Z_BELLY, P.Z_DECK))
            + span(_sx(side, P.CHANNEL_X, P.SLOT_X + 1), (P.CROSS_Y[0], P.Y_FRONT), (P.Z_BELLY, P.Z_DECK)))


def _room(side):
    """Inside of one pod, with the corners of the lid-screw posts and the motor bed left standing."""
    up = (P.Z_FLOOR, P.Z_DECK + 1)
    room = span(_sx(side, P.SLOT_X + P.WALL, P.IN_X), (P.IN_REAR, P.IN_FRONT), up)
    room = room + span(_sx(side, P.CHANNEL_X + P.WALL, P.SLOT_X + P.WALL + 1), (P.CROSS_Y[0] + P.WALL, P.IN_FRONT), up)
    for x, y in P.LID_SCREWS:
        if y > P.REAR_Y:                     # the rear posts stand outside the back wall
            room = room - _post(side, x, y, P.Z_FLOOR, P.Z_DECK + 1)
    return room


def _post(side, x, y, z0, z1):
    """Round lid-screw post, squared back into the wall it grows from."""
    r = P.LUG_R
    back = {True: ((x - r, x + r), (y - r, y)), False: ((x, P.BULGE_TOP_X), (y - r, y + r))}[y < P.REAR_Y]
    if y > P.REAR_Y and x < P.POD_X / 2:
        back = ((P.SLOT_X, x), (y - r, y + r))
    post = rod_z(r, side * x, y, z0, z1)
    if y > P.REAR_Y:
        post = post + span(_sx(side, *back[0]), back[1], (z0, z1))
    return post


def _motor_bed(side):
    """Cradle for the rear gearmotor: two ribs under it and a wall in front; the lid pads press it down."""
    y0, y1 = P.REAR_Y - P.MOTOR_HALF_Y, P.REAR_Y + P.MOTOR_HALF_Y
    tail, seat = P.MOTOR_X - P.MOTOR_TAIL, P.WHEEL_R - P.MOTOR_HALF_Z - P.SEAT_GAP
    top = P.WHEEL_R + P.BED_TOP
    out = span(_sx(side, tail + P.TERMINAL_GAP, P.IN_X), (y1 + P.FIT, y1 + P.FIT + P.WALL), (P.Z_FLOOR, top))
    out = out + span(_sx(side, tail - P.FIT - P.WALL, tail - P.FIT), (y0, y0 + P.TAIL_STOP), (P.Z_FLOOR, top))
    for x in P.MOTOR_RIBS:
        out = out + span(_sx(side, tail + x, tail + x + P.WALL), (P.IN_REAR, y1 + P.FIT), (P.Z_FLOOR, seat))
    return out


def _servo_bed():
    """Slotted end posts for the servo ears and ribs under the body; the lid closes the slots."""
    f, w = P.FIT, P.WALL
    ear0, ear1 = P.SERVO_X - P.SERVO_EAR_Z[1], P.SERVO_X - P.SERVO_EAR_Z[0]
    y0, y1 = P.SERVO_Y - P.SERVO_HALF_L, P.SERVO_Y + P.SERVO_HALF_L
    e0, e1 = P.SERVO_Y - P.SERVO_EAR, P.SERVO_Y + P.SERVO_EAR
    bottom, top = P.SERVO_Z - P.SERVO_HALF_T - P.SEAT_GAP, P.Z_DECK - P.POST_DROP
    out = None
    for a, b in ((e0 - f - w, y0 - f), (y1 + f, e1 + f + w)):
        post = span((ear0 - f - w, ear1 + f + w), (a, b), (P.Z_FLOOR, top))
        post = post - span((ear0 - f, ear1 + f), (e0 - f, e1 + f), (bottom, P.Z_DECK + 1))
        out = post if out is None else out + post
    for x in P.SERVO_RIBS:
        out = out + span((x, x + w), (y0, y1), (P.Z_FLOOR, bottom))
    back = P.SERVO_X + P.SERVO_HALF_H + f
    return out + span((back, back + w), (y0 + P.SERVO_BACK_TRIM, y1 - P.SERVO_BACK_TRIM), (P.Z_FLOOR, P.SERVO_Z))


def _fence(at, half, side, sides, top):
    """Low walls that box a part in on the pod floor; `sides` lists which of -x, +x, -y, +y get one."""
    (x, y, _), (hx, hy, _), f, w = at, half, P.FIT, P.WALL
    t = P.FENCE_TRIM
    walls = {"-x": ((x - hx - f - w, x - hx - f), (y - hy + t, y + hy - t)), "+x": ((x + hx + f, x + hx + f + w), (y - hy + t, y + hy - t)),
             "-y": ((x - hx + t, x + hx - t), (y - hy - f - w, y - hy - f)), "+y": ((x - hx + t, x + hx - t), (y + hy + f, y + hy + f + w))}
    out = None
    for k in sides:
        b = span(*walls[k], (P.Z_FLOOR - P.SEAT_GAP, top))
        out = b if out is None else out + b
    return out


def _switch_posts():
    x, y, z = P.SWITCH_AT
    out = None
    for s in SIDES:
        yp, h = y + s * P.SWITCH_PITCH, P.SWITCH_POST_HALF
        post = span((x - h, x + h), (yp - s * P.SWITCH_POST_IN, yp + s * h), (P.Z_FLOOR, z + P.SWITCH_EAR_Z - P.SWITCH_EAR_T))
        out = post if out is None else out + post
    return out


def _nose():
    """Wedge ahead of the pods whose sloping face carries the plough, open below, with a boss round each screw."""
    y0 = P.Y_FRONT - P.WALL
    back = P.PLOUGH_T + P.SEAT_GAP
    n = P.PLOUGH_N

    def face(z, depth=0.0):
        return P.plough_y(z) - (back + depth) / n[1]
    z0, z1 = P.Z_BELLY, P.NOSE_TOP_Z

    def wedge(depth):
        return [(y0, z0), (face(z0, depth), z0), (face(z1, depth), z1), (y0, P.Z_DECK - depth)]
    nose = slab_x(wedge(0), P.CHANNEL_X, P.NOSE_X)
    hollow = slab_x([(P.Y_FRONT, z0 - 1), (face(z0 - 1, P.WALL), z0 - 1), (face(z1 - P.WALL, P.WALL), z1 - P.WALL),
                     (P.Y_FRONT, P.Z_DECK - 2 * P.WALL)], P.CHANNEL_X + P.WALL, P.NOSE_X - P.WALL)
    nose = nose - rounded(hollow, P.ROOT_R)
    x, z = P.PLOUGH_SCREW
    at = bd.Vector(x, P.plough_y(z), z) - bd.Vector(*n) * back
    boss = bd.Solid.make_cylinder(P.BOSS_R, P.BOSS_L, bd.Plane(origin=at, z_dir=(-n[0], -n[1], -n[2])))
    keep = slab_x([(y0, P.NOSE_LOW_Z), (face(P.NOSE_LOW_Z), P.NOSE_LOW_Z), (face(z1), z1), (y0, P.Z_DECK)], P.CHANNEL_X, P.NOSE_X)
    nose = nose + (boss & keep) + (span((x - P.WALL / 2, x + P.WALL / 2), (y0, P.FAR), (z0, z1)) & slab_x(wedge(0), P.CHANNEL_X, P.NOSE_X))
    nose = nose + nose.mirror(bd.Plane.YZ)
    d, top = P.NOSE_BAR
    bar = slab_x([(face(z0) - d, z0), (face(z0), z0), (face(top), top), (face(top) - d, top)], -P.CHANNEL_X - P.WALL, P.CHANNEL_X + P.WALL)
    return nose + bar


def _ears():
    out = None
    for s in SIDES:
        x = _sx(s, P.CHANNEL_X, P.CHANNEL_X + P.EAR_T)
        ear = rod_x(P.EAR_R, *x, P.PIVOT_Y, P.PIVOT_Z) + span(x, (P.PIVOT_Y - P.EAR_R, P.Y_FRONT), (P.EAR_LEDGE_Z, P.PIVOT_Z - P.EAR_R / 2))
        ear = ear & span((-P.FAR, P.FAR), (0, P.Y_FRONT), (P.EAR_LEDGE_Z, P.FAR))
        out = ear if out is None else out + ear
    return out


def _at_loads(c):
    """Corners that carry the plough, the pivot ears and the cross box."""
    near = lambda v, w: abs(v - w) < P.RUN  # noqa: E731
    cross = near(abs(c.X), P.SLOT_X) and near(c.Y, P.CROSS_Y[0]) or near(abs(c.X), P.CHANNEL_X) and near(c.Y, P.CROSS_Y[1])
    bar = near(abs(c.X), P.CHANNEL_X) and c.Y > P.Y_FRONT
    nose = near(c.Y, P.Y_FRONT) and near(abs(c.X), P.NOSE_X)
    return cross or bar or nose


def build_tub():
    tub = None
    for s in SIDES:
        pod = _pod(s) + _bulge(s)
        for x, y in P.LID_SCREWS:
            if y < P.REAR_Y:
                pod = pod + _post(s, x, y, P.Z_DECK - P.LUG_L, P.Z_DECK)
        tub = pod if tub is None else tub + pod
    tub = tub + span((-P.SLOT_X, P.SLOT_X), P.CROSS_Y, (P.Z_BELLY, P.Z_DECK)) + _nose()
    tub = blend(tub, P.ROOT_R, _at_loads)
    for s in SIDES:
        cavity = rounded(_room(s), P.ROOT_R, skip_top=True)
        tub = tub - cavity
        bulge = _bulge(s, P.WALL)
        for x, y in P.LID_SCREWS:
            bulge = bulge - _post(s, x, y, P.Z_BELLY, P.Z_DECK + 2)
        tub = tub - bulge
        # shaft slot of the rear gearmotor, open to the rim so the motor drops in
        tub = tub - span(_sx(s, P.IN_X - 1, P.POD_X + 1), (P.REAR_Y - P.SHAFT_SLOT, P.REAR_Y + P.SHAFT_SLOT), (P.WHEEL_R - P.SHAFT_SLOT, P.Z_DECK + 1))
        tub = tub + _motor_bed(s) + rod_x(P.AXLE_BOSS_R, s * P.AXLE_IN, s * P.POD_X, P.FRONT_Y, P.WHEEL_R)
        tub = tub - rod_x(P.SHAFT_R, s * (P.AXLE_IN + P.AXLE_STEP), s * P.FAR, P.FRONT_Y, P.WHEEL_R)
    tub = tub + _ears()
    tub = tub - rod_x(P.PIN_R, -P.FAR, P.FAR, P.PIVOT_Y, P.PIVOT_Z)
    tub = tub - rounded(span((-P.SLOT_X - P.WALL - 1, P.SLOT_X + P.WALL + 1), *P.TUNNEL), P.ROOT_R)
    tub = tub - rod_x(P.PINION_NECK_R + P.NECK_GAP, P.CHANNEL_X - 1, P.CHANNEL_X + P.WALL + 1, P.PINION_Y, P.SERVO_Z)
    tub = tub - span((P.CHANNEL_X - 1, P.CHANNEL_X + P.WALL + 1), [P.PINION_Y + s * (P.PINION_NECK_R + P.NECK_GAP) for s in SIDES], (P.SERVO_Z, P.Z_DECK + 1))
    hx, hy, hz = P.LEAD_HOLE
    tub = tub - span((hx - P.LEAD_HALF, hx + P.LEAD_HALF), (hy - P.LEAD_HALF, hy + P.LEAD_HALF), (hz, P.Z_DECK + 1))
    tub = tub + _servo_bed() + _switch_posts()
    tub = tub + _fence(P.RX_AT, P.RX_HALF, 1, ("-y", "-x", "+x"), P.FENCE_Z) + _fence(P.ESC_AT, P.ESC_HALF, 1, ("-y", "-x", "+x"), P.FENCE_Z)
    tub = tub + _fence(P.BAT_AT, P.BAT_HALF, -1, ("-y", "+y", "-x", "+x"), P.FENCE_Z)
    return solid(tub)


def lid_outline(side):
    """(x, y) of one lid: narrow beside the wheels, wide over the bulge, stepped round the ear."""
    x0, x1, x2 = P.SLOT_X, P.POD_X, P.BULGE_TOP_X
    (b0, b1), g = P.BULGE_TOP_Y, P.LID_INSET
    pts = [(x0, P.Y_REAR), (x1, P.Y_REAR), (x1, b0), (x2, b0), (x2, b1), (x1, b1), (x1, P.Y_FRONT - g), (P.LID_INNER_X, P.Y_FRONT - g),
           (P.LID_INNER_X, P.LID_EAR_Y), (x0, P.LID_EAR_Y)]
    return [(side * x, y) for x, y in pts]


def _pads():
    """Ribs under the lids that press the loose parts down: (side, x range, y range, height they reach down to)."""
    r = P.PAD_T
    motor_top = P.WHEEL_R + P.MOTOR_HALF_Z + P.SEAT_GAP
    out = [(s, (P.MOTOR_X + dx, P.MOTOR_X + dx + r), (P.REAR_Y - P.PAD_HALF, P.REAR_Y + P.PAD_HALF), motor_top) for s in SIDES for dx in P.MOTOR_PADS]
    out += [(1, (P.SERVO_X + dx, P.SERVO_X + dx + r), (P.SERVO_Y - P.PAD_HALF, P.SERVO_Y + P.PAD_HALF), P.SERVO_Z + P.SERVO_HALF_T + P.SEAT_GAP) for dx in P.SERVO_PADS]
    for at, half in ((P.RX_AT, P.RX_HALF), (P.ESC_AT, P.ESC_HALF), (P.BAT_AT, P.BAT_HALF)):
        s = 1 if at[0] > 0 else -1
        out.append((s, (abs(at[0]) - r / 2, abs(at[0]) + r / 2), (at[1] - P.PAD_HALF, at[1] + P.PAD_HALF), at[2] + half[2] + P.SEAT_GAP))
    return out


def build_lid(side):
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, P.Z_DECK) for x, y in lid_outline(side)], close=True))
    lid = bd.Solid.extrude(face, bd.Vector(0, 0, P.LID_T))
    for x, y in P.LID_SCREWS:
        lid = lid + rod_z(P.LUG_R, side * x, y, P.Z_DECK, P.Z_TOP)
    if side < 0:
        lid = lid - span(*P.LINK_SLOT, (0, P.FAR))
        for s in SIDES:
            lid = lid - rod_z(P.DRIVER_R, P.SWITCH_AT[0], P.SWITCH_AT[1] + s * P.SWITCH_PITCH, 0, P.FAR)
    lid = round_inside_corners(solid(lid), P.LID_CORNER_R)
    for s, x, y, z in _pads():
        if s == side:
            lid = lid + span(_sx(s, *x), y, (z, P.Z_DECK))
    return solid(lid)


def _plough_flat():
    """Flat middle of the plough between its creases, then a wing swept back from each crease."""
    n = bd.Vector(*P.PLOUGH_N)

    def front(x, z):
        return bd.Vector(x, P.plough_y(z), z)
    low, top = P.PLOUGH_LOW[1], P.PLOUGH_TOP[1]
    cx, cz = P.PLOUGH_CREASE_TOP
    half = [front(P.PLOUGH_NOTCH_X, P.PLOUGH_NOTCH_Z), front(P.PLOUGH_NOTCH_X, top), front(P.PLOUGH_SHOULDER_X, top - P.PLOUGH_SHOULDER_DROP),
            front(cx, cz), front(P.PLOUGH_BOTTOM_X, low)]
    pts = [bd.Vector(-p.X, p.Y, p.Z) for p in half[::-1]] + half
    return pts, n


def build_plough():
    pts, n = _plough_flat()
    t = P.PLOUGH_T
    plate = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(pts, close=True)), n * -t)
    if P.PLOUGH_BEND_R:
        return _with_wings(plate, pts, n)
    return solid(plate)


def _with_wings(plate, pts, n):
    """Roll each wing back about its crease with a true bend radius."""
    t, r = P.PLOUGH_T, P.PLOUGH_BEND_R
    a, b = pts[-1], pts[-2]                      # crease, bottom to top, on the right
    along = (b - a).normalized()
    out = along.cross(n).normalized()            # in the plate, away from the middle
    if out.X < 0:
        out = out * -1
    tip = bd.Vector(P.PLOUGH_TIP_X, P.PLOUGH_TIP_Y, P.PLOUGH_TIP_Z)
    rel = tip - a
    ang = math.atan2(-rel.dot(n), rel.dot(out))
    arc = r + t
    reach = math.hypot(rel.dot(n), rel.dot(out)) - arc * ang
    # the wing in the flat: (along the crease, away from it)
    top_at, tip_at, length = (b - a).dot(along), rel.dot(along), (b - a).length
    flat = arc * ang

    def cut(u):          # width of the wing at distance u from the crease
        k = u / (reach + flat)
        return k * tip_at, top_at + k * (tip_at - top_at)
    centre = a - n * arc
    lo0, hi0 = 0.0, length
    lo1, hi1 = cut(flat)
    axis = bd.Axis(centre, along)
    # bend: a sector of a tube, trimmed by the wing's two sloping edges
    prof = bd.Face(bd.Wire.make_polygon([a, a - n * t, b - n * t, b], close=True))
    sign = 1 if bd.Vector(out).dot(along.cross(n * 1.0)) < 0 else -1
    bend = bd.Solid.revolve(prof, math.degrees(ang), bd.Axis(centre, along * -sign))
    n2 = n * math.cos(ang) + out * math.sin(ang)
    out2 = out * math.cos(ang) - n * math.sin(ang)
    start = centre + n2 * arc
    p = [start + along * lo1, start + along * hi1, start + out2 * (reach - P.PLOUGH_TIP_CUT) + along * cut(flat + reach - P.PLOUGH_TIP_CUT)[1],
         start + out2 * (reach - P.PLOUGH_TIP_CUT) + along * cut(flat + reach - P.PLOUGH_TIP_CUT)[0]]
    wing = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(p, close=True)), n2 * -t)
    # trim the bend to the sloping edges
    far, run = P.FAR, arc * math.sin(ang)
    keep_pts = [a + along * lo0, b, b + (along * (hi1 - hi0) + out * run), a + along * lo1 + out * run]
    prism = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon([q + n * far for q in keep_pts], close=True)), n * (-2 * far))
    wing = wing + (bend & prism)
    whole = plate + wing + wing.mirror(bd.Plane.YZ)
    return solid(whole)


def build_link():
    """Red pull tab pushed on the switch lever; it stands where the real robot's red link plug does."""
    x, y, z = P.SWITCH_AT[0], P.SWITCH_AT[1] - P.LEVER_Y * P.LEVER_SIGN, P.SWITCH_AT[2]
    hx, hy, h = P.TAB_HALF
    z0 = z + P.TAB_Z0
    tab = span((x - hx, x + hx), (y - hy, y + hy), (z0, z0 + h))
    lx, ly = P.LEVER_HALF
    return solid(tab - span((x - lx, x + lx), (y - ly, y + ly), (z0 - 1, z + P.LEVER_TOP + P.SEAT_GAP)))
