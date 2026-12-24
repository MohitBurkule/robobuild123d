"""Orange tub (two pods, cross box, ears and plough nose in one print), the two clear lids and the bent plough."""

from __future__ import annotations

import math

import build123d as bd

from robot.cad.rounding import at_mid, blend, rounded

from . import params as P
from .shapes import convex, rod_x, rod_z, slab_x, solid, span

SIDES = (-1, 1)
OPEN_UP = 1.0      # the bulge's cavity runs out of its top


def _sx(side, a, b):
    return tuple(sorted((side * a, side * b)))


def _bulge(side, wall=0.0):
    """Armoured bulge between the wheels: upright low down, sloping in to the lid edge."""
    (ty0, ty1), (y0, y1), over = P.BULGE_TOP_Y, P.BULGE_Y, P.POD_X
    low = [(P.BULGE_ROOT_X, ty0), (over, ty0), (P.BULGE_X, y0), (P.BULGE_X, y1), (over, ty1), (P.BULGE_ROOT_X, ty1)]
    top = [(P.BULGE_ROOT_X, ty0), (P.BULGE_TOP_X, ty0), (P.BULGE_TOP_X, ty1), (P.BULGE_ROOT_X, ty1)]
    pts = [(side * x, y, z) for z in (P.Z_BELLY, P.BULGE_Z) for x, y in low] + [(side * x, y, P.Z_DECK) for x, y in top]
    return convex(pts, wall, top=-OPEN_UP, bottom=P.FLOOR)


def _pod(side):
    """Outside of one pod: wide at the rear slot, narrow beside the channel."""
    return (span(_sx(side, P.SLOT_X, P.POD_X), (P.Y_REAR, P.Y_FRONT), (P.Z_BELLY, P.Z_DECK))
            + span(_sx(side, P.CHANNEL_X, P.SLOT_X + 1), (P.STEP_Y, P.Y_FRONT), (P.Z_BELLY, P.Z_DECK)))


def _room(side):
    """Inside of one pod."""
    up = (P.Z_FLOOR, P.Z_DECK + 1)
    room = span(_sx(side, P.SLOT_X + P.WALL, P.IN_X), (P.IN_REAR, P.IN_FRONT), up)
    return room + span(_sx(side, P.CHANNEL_X + P.WALL, P.SLOT_X + P.WALL + 1), (P.STEP_Y + P.WALL, P.IN_FRONT), up)


def _bulge_rooms(side):
    """Hollow of one bulge: a room on each side of the web that holds the outer lid screw, and a passage under the web."""
    whole = _bulge(side, P.WALL)
    y = next(y for x, y in P.LID_SCREWS if y > P.REAR_Y and x > P.POD_X / 2)
    r, far = P.POST_R, P.FAR
    for ys, z1 in (((-far, y - r), far), ((y + r, far), far), ((y - 2 * r, y + 2 * r), P.WEB_Z)):
        yield rounded(whole & span((-far, far), ys, (0, z1)), P.WEB_R, skip_top=z1 == far)
    yield span(_sx(side, P.IN_X - P.WALL, P.WEB_X), (y - r - P.RUN, y + r + P.RUN), (P.Z_FLOOR, P.Z_DECK + 1))


def _corbel(side, x, y):
    """Inner lid post that leans out of the slot wall at 45 degrees, so wires fit under it; its foot is flared."""
    r, wall, tip = P.POST_R, P.SLOT_X, x + P.POST_R
    keep = bd.Wire.make_polygon([bd.Vector(side * a, y - P.FAR, z) for a, z in
                                 ((wall, P.CORBEL_Z - (tip - wall)), (tip, P.CORBEL_Z), (tip, P.Z_DECK), (wall, P.Z_DECK))], close=True)
    z = (P.Z_BELLY, P.Z_DECK)
    face, f = wall + P.WALL, P.ROOT_R
    foot = span(_sx(side, wall, face + f), (y - r - f, y + r + f), z)
    for s in SIDES:
        foot = foot - rod_z(f, side * (face + f), y + s * (r + f), *z)
    post = foot + rod_z(r, side * x, y, *z) + span(_sx(side, wall, x), (y - r, y + r), z)
    return post & bd.Solid.extrude(bd.Face(keep), bd.Vector(0, 2 * P.FAR, 0))


def _lug(side, x, y, z0, z1):
    """Round lid-screw lug behind the pod, joined to the pod's nearest corner by a tangent so no notch is left there."""
    corner = P.SLOT_X if x < P.POD_X / 2 else P.POD_X
    dx, dy = corner - x, P.Y_REAR - y
    d = math.hypot(dx, dy)
    turn = math.atan2(dy, dx) + math.copysign(math.acos(P.LUG_R / d), -dx)
    points = [(corner, P.Y_REAR), (x + P.LUG_R * math.cos(turn), y + P.LUG_R * math.sin(turn)), (x, y), (x, P.Y_REAR)]
    web = bd.Face(bd.Wire.make_polygon([bd.Vector(side * a, b, z0) for a, b in points], close=True))
    return rod_z(P.LUG_R, side * x, y, z0, z1) + bd.Solid.extrude(web, bd.Vector(0, 0, z1 - z0))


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
    # roomy on the pod-wall side, so its corners can be round; the wall itself and the back stop hold the servo sideways
    slot = span((ear0 - f - P.ROOT_R, ear1 + f), (e0 - f, e1 + f), (bottom, P.Z_DECK + 1))
    low = slot.edges().group_by(bd.Axis.X)[0]
    slot = slot.fillet(P.ROOT_R, [e for e in low if e.center().Z < P.Z_DECK])
    out = None
    for start, a, b in ((P.SLOT_X + f, e0 - f - w, P.STEP_Y + w), (P.CHANNEL_X + w - f, y1 + f, e1 + f + w)):
        post = span((start, ear1 + f + w), (a, b), (P.Z_FLOOR, top))
        post = post - slot
        out = post if out is None else out + post
    # round feet where the posts meet the floor
    r, z = P.ROOT_R, P.Z_FLOOR
    for y, way in ((e0 - f - w, -1), (P.STEP_Y + w, 1), (y1 + f, -1), (e1 + f + w, 1)):
        out = out + (span((P.SLOT_X + f, ear1 + f + w), (y, y + way * r), (z, z + r)) - rod_x(r, 0, P.FAR, y + way * r, z + r))
    for x in P.SERVO_RIBS:
        out = out + span((x, x + w), (y0, y1), (P.Z_FLOOR, bottom))
    back = P.SERVO_X + P.SERVO_HALF_H + f
    return out + span((back, back + w), (y0 + P.SERVO_BACK_TRIM, y1 - P.SERVO_BACK_TRIM), (P.Z_FLOOR, P.SERVO_Z))


def _fence(at, half, side, sides, top):
    """Low walls that box a part in on the pod floor; `sides` lists which of -x, +x, -y, +y get one."""
    (x, y, _), (hx, hy, _), f, w = at, half, P.FIT, P.WALL
    t = P.FENCE_TRIM
    walls = {"-x": ((x - hx - f - w, x - hx - f), (y - hy + t, y + hy - t)), "+x": ((x + hx + f, x + hx + f + w), (y - hy + t, y + hy - t)),
             "-x stub": ((x - hx - f - w, x - hx - f), (y - P.STUB_HALF, y + P.STUB_HALF)), "+x stub": ((x + hx + f, x + hx + f + w), (y - P.STUB_HALF, y + P.STUB_HALF)),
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

    lip = z0 + P.NOSE_LIP
    front = [(face(lip), z0), (face(lip), lip)]
    nose = slab_x([(y0, z0), *front, (face(z1), z1), (y0, P.Z_DECK)], P.CHANNEL_X, P.NOSE_X)
    # two pockets, open below, with a solid block for the screw between them
    x = P.PLOUGH_SCREW[0]
    for x0, x1 in ((P.CHANNEL_X + P.WALL, x - P.BOSS_R), (x + P.BOSS_R, P.NOSE_X - P.WALL)):
        hollow = slab_x([(P.Y_FRONT, z0 - P.WALL), (face(lip, P.WALL), z0 - P.WALL), (face(lip, P.WALL), lip), (face(z1 - P.WALL, P.WALL), z1 - P.WALL),
                         (P.Y_FRONT, P.Z_DECK - 2 * P.WALL)], x0, x1)
        nose = nose - rounded(hollow, P.ROOT_R)
    nose = nose + nose.mirror(bd.Plane.YZ)
    d, top = P.NOSE_BAR
    bar = slab_x([(face(lip) - d, z0), *front, (face(top), top), (face(top) - d, top)], -P.CHANNEL_X - P.WALL, P.CHANNEL_X + P.WALL)
    return nose + bar


def _at_pod_wall(c):
    """Upright corners where the rear lugs and the side bulge meet the pod."""
    lug = abs(c.Y - P.Y_REAR) < P.RUN and c.Z > P.Z_DECK - P.LUG_L + P.RUN
    return lug or any(abs(c.Y - y) < P.ROOT_R for y in P.BULGE_TOP_Y) and abs(c.X) > P.POD_X - P.RUN


def _ears():
    out = None
    for s in SIDES:
        x = _sx(s, P.CHANNEL_X, P.CHANNEL_X + P.EAR_T)
        ear = rod_x(P.EAR_R, *x, P.PIVOT_Y, P.PIVOT_Z) + span(x, (P.PIVOT_Y - P.EAR_R, P.Y_FRONT), (P.EAR_LEDGE_Z, P.PIVOT_Z - P.EAR_R / 2))
        ear = ear & span((-P.FAR, P.FAR), (0, P.Y_FRONT), (P.EAR_LEDGE_Z, P.FAR))
        if s > 0:                            # cut short, so the servo and its gear lift straight out
            ear = ear - span((0, P.FAR), (0, P.SERVO_Y + P.SERVO_HALF_L + P.FIT), (0, P.FAR))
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
                pod = pod + _lug(s, x, y, P.Z_DECK - P.LUG_L, P.Z_DECK)
        pod = blend(pod, P.ROOT_R, at_mid(_at_pod_wall))
        tub = pod if tub is None else tub + pod
    tub = tub + span((-P.SLOT_X, P.SLOT_X), P.CROSS_Y, (P.Z_BELLY, P.Z_DECK)) + _nose()
    tub = blend(tub, P.ROOT_R, at_mid(_at_loads))
    for s in SIDES:
        cavity = rounded(_room(s), P.ROOT_R, skip_top=True)
        tub = tub - cavity
        for x, y in P.LID_SCREWS:
            if y > P.REAR_Y and x < P.POD_X / 2:
                tub = tub + _corbel(s, x, y)
        for part in _bulge_rooms(s):
            tub = tub - part
        # shaft slot of the rear gearmotor, open to the rim so the motor drops in
        tub = tub - span(_sx(s, P.IN_X - 1, P.POD_X + 1), (P.REAR_Y - P.SHAFT_SLOT, P.REAR_Y + P.SHAFT_SLOT), (P.WHEEL_R - P.SHAFT_SLOT, P.Z_DECK + 1))
        tub = tub + _motor_bed(s) + rod_x(P.AXLE_BOSS_R, s * P.AXLE_IN, s * P.POD_X, P.FRONT_Y, P.WHEEL_R)
        tub = tub - rod_x(P.SHAFT_R, s * (P.AXLE_IN + P.AXLE_STEP), s * P.FAR, P.FRONT_Y, P.WHEEL_R)
    tub = tub + _ears()
    tub = tub - rod_x(P.PIN_R, -P.FAR, P.FAR, P.PIVOT_Y, P.PIVOT_Z)
    # only the low lane opens into the pods; the upper one hollows the box
    for lane, half in ((P.TUNNEL, P.CHANNEL_X), (P.TUNNEL_LOW, P.SLOT_X + P.WALL + 1)):
        tub = tub - rounded(span((-half, half), *lane), P.ROOT_R)
    tub = tub - rod_x(P.PINION_NECK_R + P.NECK_GAP, P.CHANNEL_X - 1, P.CHANNEL_X + P.WALL + 1, P.PINION_Y, P.SERVO_Z)
    tub = tub - span((P.CHANNEL_X - 1, P.CHANNEL_X + P.WALL + 1), [P.PINION_Y + s * (P.PINION_NECK_R + P.NECK_GAP) for s in SIDES], (P.SERVO_Z, P.Z_DECK + 1))
    hx, hz = P.LEAD_HOLE
    tub = tub - bd.Solid.make_cylinder(P.LEAD_R, 2 * P.WALL + 1, bd.Plane(origin=(hx, P.CROSS_Y[1] + 1, hz), z_dir=(0, -1, 0)))
    tub = tub + _servo_bed() + _switch_posts()
    tub = tub + _fence(P.RX_AT, P.RX_HALF, 1, ("-y", "-x stub", "+x stub"), P.FENCE_Z) + _fence(P.ESC_AT, P.ESC_HALF, 1, ("-y", "+x stub"), P.FENCE_Z)
    tub = tub + _fence(P.BAT_AT, P.BAT_HALF, -1, ("-y", "+y", "-x", "+x"), P.FENCE_Z)
    return solid(tub)


def lid_outline(side):
    """(x, y) of one lid: narrow beside the wheels, wide over the bulge, stepped round the ear."""
    x0, x1, x2 = P.SLOT_X, P.POD_X, P.BULGE_TOP_X
    (b0, b1), g = P.BULGE_TOP_Y, P.LID_INSET
    pts = [(x0, P.Y_REAR), (x1, P.Y_REAR), (x1, b0), (x2, b0), (x2, b1), (x1, b1), (x1, P.Y_FRONT - g), (P.LID_INNER_X, P.Y_FRONT - g)]
    if side > 0:                             # covers the servo right up to the thin part of the ear
        y1, x3 = P.SERVO_Y + P.SERVO_HALF_L - g, P.CHANNEL_X + P.WALL + g
        pts += [(P.LID_INNER_X, y1), (x3, y1), (x3, P.LID_EAR_Y), (x0, P.LID_EAR_Y)]
    else:
        pts += [(P.LID_INNER_X, P.LID_EAR_Y), (x0, P.LID_EAR_Y)]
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
        lid = lid + (_lug(side, x, y, P.Z_DECK, P.Z_TOP) if y < P.REAR_Y else rod_z(P.LUG_R, side * x, y, P.Z_DECK, P.Z_TOP))
    if side < 0:
        lid = lid - span(*P.LEVER_SLOT, (0, P.FAR))
    lid = blend(solid(lid), P.LID_CORNER_R, at_mid(lambda c: abs(c.Z - (P.Z_DECK + P.Z_TOP) / 2) < P.RUN))
    if side < 0:
        lid = lid - _peg()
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
    top_at, tip_at, flat = (b - a).length, rel.dot(along), reach - P.PLOUGH_TIP_CUT

    def cut(u):          # the wing keeps its full width through the bend, then tapers to the tip
        k = u / reach
        return k * tip_at, top_at + k * (tip_at - top_at)
    centre = a - n * arc
    prof = bd.Face(bd.Wire.make_polygon([a, a - n * t, b - n * t, b], close=True))
    sign = 1 if out.dot(along.cross(n)) < 0 else -1
    bend = bd.Solid.revolve(prof, math.degrees(ang), bd.Axis(centre, along * -sign))
    n2 = n * math.cos(ang) + out * math.sin(ang)
    out2 = out * math.cos(ang) - n * math.sin(ang)
    start = centre + n2 * arc
    lo, hi = cut(flat)
    corners = [start, start + along * top_at, start + out2 * flat + along * hi, start + out2 * flat + along * lo]
    wing = bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(corners, close=True)), n2 * -t) + bend
    whole = plate + wing + wing.mirror(bd.Plane.YZ)
    return solid(whole)


def _peg():
    (hx, hy), x = P.TAB_PEG, P.SWITCH_AT[0]
    peg = span((x - hx, x + hx), (P.TAB_Y - hy, P.TAB_Y + hy), (P.Z_DECK, P.Z_TOP))
    return peg.fillet(P.ROOT_R, peg.edges().filter_by(bd.Axis.Z))


def build_link():
    """Red guard pressed into the lid ahead of the switch lever, where the real robot's red link plug stands."""
    (hx, hy, h), x = P.TAB_HALF, P.SWITCH_AT[0]
    return solid(span((x - hx, x + hx), (P.TAB_Y - hy, P.TAB_Y + hy), (P.Z_TOP, P.Z_TOP + h)) + _peg())
