"""Orange body: leaning side walls, sloped shoulders, wheel cut-outs, and the shelf and tray that carry the electronics."""
from math import atan2, cos, sin

from build123d import Axis, Plane, Pos, Rot, Sphere, Vector, fillet

from robot.cad.rounding import soften, somewhere

from . import params as P
from .shapes import SLOPE, below, both, box, hull_x, rod_x, rod_z, slab, total, xy

ALL = (-P.THRU, P.THRU)


def _planes():
    """(point, outward normal) of the right side wall and the right shoulder."""
    front, rear, back = Vector(*P.FRONT), Vector(*P.REAR), Vector(*P.SHOULDER)
    kink = Vector(P.KINK[0], *P.slope(P.KINK_T)[1:])
    lean = atan2(P.SOLE[0] - P.FRONT[0], P.FRONT[2] - P.SOLE[1])
    shoulder = (rear - kink).cross(back - kink).normalized()
    return (front, Vector(cos(lean), 0, sin(lean))), (rear, shoulder if shoulder.Z > 0 else -shoulder)


def _hull(inset=0.0, roof=0.0, rear=0.0, front=0.0):
    """Outer body, or its cavity when the insets are given."""
    zs = (P.SOLE[1] - (1 if inset else 0), P.DECK_Z - roof)
    solid = box((-P.THRU, P.THRU), (P.SHOULDER[1] + rear, P.SILL[1] - front), zs)
    (p1, n1), (p2, n2) = _planes()
    for sx in (1, -1):
        for p, n, d in ((p1, n1, inset), (p2, n2, roof)):
            q, m = p - n * d, Vector(sx * n.X, n.Y, n.Z)
            solid &= below((sx * q.X, q.Y, q.Z), m)
    return solid


def _door_space():
    g, mouth = P.DOOR_GAP, P.LIP_X + 2 * P.DOOR_GAP
    side = [(P.REAR[0] + g, -g), (P.KINK[0] + g, P.KINK_T), (mouth, P.KINK_T), (mouth, P.THRU)]
    outline = side + [(-x, t) for x, t in reversed(side)]
    space = SLOPE * (xy(outline, (-P.DOOR_T - g, P.THRU)) + box((-mouth, mouth), (-g, P.THRU), (-P.DOOR_PROUD, P.THRU)))
    top, low = P.DECK_Z + 1, P.DECK_Z - P.ROOF - 1
    arms = total(box((a - P.FIT, b + P.FIT), (P.HINGE[0] + P.ARM_NOTCH, P.REAR[1] + 1), (low, top)) for a, b in P.DOOR_KNUCKLES)
    return space + arms


def _wheel_wall():
    """Wall round the wheel cut-out, seen from inside."""
    return rod_x(P.RECESS_R + P.WALL, (P.WALL_X, P.THRU / 2), 0, P.AXLE_Z)


def _shelf():
    """Flat shelf over the motors, a rib, then the tray that slopes with the door."""
    shelf = box((-P.THRU, P.THRU), (P.SHOULDER[1], P.STEP[1]), (P.SHELF_Z, P.SHELF_Z + P.SHELF_T))
    tray = slab((-P.THRU, P.THRU), (0, P.TRAY_END), (P.TRAY_N - P.TRAY_T, P.TRAY_N)) & box((-P.THRU, P.THRU), (P.STEP[0], P.THRU), (0, P.THRU))
    step = box((-P.THRU, P.THRU), P.STEP, (P.slope(12, P.TRAY_N - P.TRAY_T)[2], P.SHELF_Z + P.SHELF_T))
    ribs = both(box((P.MOTOR_IN - P.RIB, P.THRU), P.STEP, (P.MOTOR_RIB_Z, P.SHELF_Z + 1)) +
                box((P.MOTOR_IN - P.RIB, P.THRU), (-P.STEP[1], -P.STEP[0]), (P.MOTOR_RIB_Z, P.SHELF_Z + 1)) +
                box((P.MOTOR_IN - P.SNUG - P.RIB, P.MOTOR_IN - P.SNUG), (-P.STEP[1], P.STEP[1]), (P.AXLE_Z + 2, P.SHELF_Z + 1)))
    return shelf + tray + step + ribs


def _posts(xs, ct, end, screw, top):
    """Two screw posts fore and aft of a part on the tray; the rear one grows out of the shelf's rib."""
    ends = (ct - screw - P.POST_R, ct - end)
    column = slab(xs, ends, (top, P.TRAY_N - P.THRU)) & box(ALL, (-P.THRU, P.STEP[1]), (P.SHELF_Z, P.THRU))
    head = slab(xs, ends, (top, P.TRAY_N - 1)) & box(ALL, ALL, (P.SHELF_Z, P.THRU))
    return column + head + slab(xs, (ct + end, ct + screw + P.POST_R), (top, P.TRAY_N - 1))


def _servo_mount():
    posts = _posts(P.EAR_POST_X, P.SERVO_CT, P.SERVO_L / 2 + P.PLAY, P.SERVO_SCREW, P.SERVO_TOP - P.SNUG / 2)
    x, r = sum(P.EAR_X) / 2, (P.EAR_X[1] - P.EAR_X[0]) / 2 + P.EAR_SLACK
    half, ns = P.EAR_HALF + P.TOE - r, (P.TRAY_N, P.THRU)
    slot = box((x - r, x + r), (P.SERVO_CT - half, P.SERVO_CT + half), ns) + total(rod_z(r, ns, x, P.SERVO_CT + s * half) for s in (1, -1))
    return posts, SLOPE * slot                                 # round slot ends


def _battery_mount():
    x, hx = P.BATTERY_CX, P.BATTERY_W / 2 + 2 * P.SNUG
    out = _posts((x - P.POST_R, x + P.POST_R), P.BATTERY_CT, P.BATTERY_L / 2 + P.PLAY, P.BATTERY_SCREW, P.BATTERY_TOP - P.SNUG / 2)
    for side, (n, ts) in zip((1, -1), P.RAILS):
        out += slab((x + side * hx, x + side * (hx + P.RIB)), ts, (P.TRAY_N - 1, P.TRAY_N + n))
    return out


def _esc_stops():
    ribs = total(box((x, x + P.RIB), P.ESC_STOP_Y, (P.ESC_TOP + P.SNUG, P.SHELF_Z)) for x in P.ESC_STOPS)
    return ribs & slab(ALL, ALL, (P.TRAY_N - 1, -P.THRU))


def _base_posts():
    x, y = P.REAR_POST
    out = both(rod_z(P.POST_R, (P.PAD_TOP, P.SHELF_Z + 1), x, y) + box((x - P.POST_R, x + P.POST_R), (P.SHOULDER[1] + 1, y), (P.PAD_TOP, P.SHELF_Z + 1)))
    z0 = P.PAD_TOP + P.BRASS_T
    top = P.FRONT_POST_TOP
    for x, y in P.FRONT_POSTS:
        out += both(rod_z(P.POST_R, (z0, top), x, y) + box((x, P.THRU / 2), (y - P.POST_R, y + P.POST_R), (z0, top)))
    return out


def _bore():
    """Insert bore down from z = 0 with a round end."""
    return rod_z(P.INSERT_R, (-P.INSERT_BORE, P.THRU / 2), 0, 0) + Pos(0, 0, -P.INSERT_BORE) * Sphere(P.INSERT_R)


def _bores():
    up = Rot(180, 0, 0) * _bore()
    out = both(Pos(*P.REAR_POST, P.PAD_TOP) * up)
    z = P.PAD_TOP + P.BRASS_T
    out += both(total(rod_z(P.INSERT_R, (z - 1, P.FRONT_POST_TOP), x, y) for x, y in P.FRONT_POSTS))
    for s in (1, -1):
        out += SLOPE * Pos(sum(P.EAR_X) / 2, P.SERVO_CT + s * P.SERVO_SCREW, P.SERVO_TOP) * _bore()
        out += SLOPE * Pos(P.BATTERY_CX, P.BATTERY_CT + s * P.BATTERY_SCREW, P.BATTERY_TOP) * _bore()
    return out


def _knuckles():
    y, z = P.HINGE
    half, r = P.KNUCKLE_FOOT
    foot = P.DECK_Z - P.ROOF / 2
    return total(hull_x([(y, z, P.BARREL_R), (y - half, foot, r), (y + half, foot, r)], xs) for xs in P.BODY_KNUCKLES)


def side_face(sx):
    """Plane on a side wall, x axis toward the reader's right, for the lettering."""
    (p, n), _ = _planes()
    return Plane(origin=(sx * p.X, P.TEXT_Y, p.Z), x_dir=(0, sx, 0), z_dir=Vector(sx * n.X, n.Y, n.Z))


def _round_hole(xs, ts, ns):
    hole = box(xs, ts, ns)
    return SLOPE * fillet(hole.edges().filter_by(Axis.Z), P.EASE)


def _openings(cavity):
    """Cuts that need no rounding: door, wheels, link, leads."""
    tray = (P.TRAY_N - P.TRAY_T - 1, P.TRAY_N + 1)
    under = box(ALL, (P.STEP[1], P.SILL[0]), (0, P.TRAY_Z)) & cavity & slab(ALL, (0, P.TRAY_END + 1), (P.TRAY_N - P.POST_R, P.TRAY_N + P.POST_R))
    (x0, x1), ts = P.LINK_SLOT
    slot = _round_hole((x0, x1), ts, (tray[0], P.TRAY_N + P.FIT / P.THRU))
    foot = (P.RECESS_R ** 2 - (P.AXLE_Z - P.RECESS_FOOT) ** 2) ** 0.5
    out = (P.RECESS_X, P.THRU)
    wheel = rod_x(P.RECESS_R, out, 0, P.AXLE_Z) + box(out, (-P.THRU, 0), (0, P.AXLE_Z)) + box(out, (-P.THRU, foot), (0, P.RECESS_FOOT))
    return _door_space() + under + slot + both(wheel) + total(_round_hole(*hole, tray) for hole in P.TRAY_HOLES)


def _motor_space():
    """The motor with its fit, and the slot its shaft drops through."""
    wall = (P.WALL_X - 1, P.RECESS_X + 1)
    half, r = P.MOTOR_W / 2 + P.SNUG, P.SHAFT_SLOT_R
    motor = box((P.MOTOR_IN - P.SNUG, P.WALL_X), (-half, half), (-P.THRU, P.SHELF_Z))
    return both(motor + rod_x(r, wall, 0, P.AXLE_Z) + box(wall, (-r, r), (-P.THRU, P.AXLE_Z)))


def _toes():
    """Undercut at the feet of the posts, so that their rounded corners stay clear of the servo and the battery."""
    ns = (P.TRAY_N, P.TRAY_N + P.TOE)
    ear = P.EAR_HALF + P.TOE
    x, half = P.BATTERY_CX, P.BATTERY_L / 2 + P.TOE
    return slab(P.EAR_POST_X, (P.SERVO_CT - P.SERVO_L / 2 - P.TOE, P.SERVO_CT + P.SERVO_L / 2 + P.TOE), ns) + \
        slab((P.EAR_X[0] - P.TOE, P.EAR_X[1] + P.TOE), (P.SERVO_CT - ear, P.SERVO_CT + ear), ns) + \
        slab((x - P.POST_R, x + P.POST_R), (P.BATTERY_CT - half, P.BATTERY_CT + half), ns)


def body():
    outer = _hull()
    cavity = _hull(P.WALL, P.ROOF, P.REAR_WALL, P.SILL[1] - P.SILL[0])
    mount, ears = _servo_mount()
    inside = _shelf() + _base_posts() + _battery_mount() + _esc_stops() + mount
    guards = total(slab(xs, ts, (P.TRAY_N - 1, top)) for xs, ts, top in P.LEAD_GUARDS)
    b = outer - (cavity - both(_wheel_wall())) + (inside + guards & outer)
    b = b - _openings(cavity) - _toes() + _knuckles()
    b -= ears + rod_x(P.PIN_R + P.PIN_FIT, ALL, *P.HINGE)
    b = soften(b - _motor_space(), P.EASE, somewhere(_loaded), refind=True)
    return b - _motor_space() - _bores()


def _loaded(p):
    """Where a load comes in: round the servo and battery posts, along the base joint, along the shelf's rear edge."""
    t, n = P.unslope(p.Y, p.Z)
    if P.STEP[0] - P.EASE < p.Y < P.STEP[1] + P.EASE and p.Z > P.AXLE_Z:
        return False                                            # crowded corner at the rib, away from every screw
    reach = P.POST_R + P.EASE_REACH / 2
    posts = ((sum(P.EAR_X) / 2, P.SERVO_CT, P.SERVO_SCREW), (P.BATTERY_CX, P.BATTERY_CT, P.BATTERY_SCREW))
    if n > P.TRAY_N - P.SNUG and any(abs(p.X - x) < reach and abs(abs(t - ct) - screw) < 2 * reach for x, ct, screw in posts):
        return p.Z < P.DECK_Z - P.EASE_REACH
    (x0, x1), (t0, t1), _ = P.LEAD_GUARDS[0]
    if x0 < p.X < x1 + P.EASE and t0 - P.SNUG < t < t1 + P.SNUG and n < P.TRAY_N + P.SNUG:
        return True
    well = P.RECESS_R + P.WALL
    if abs(p.Y - well) < 1 and abs(p.X) > P.WALL_X - 1 and abs(p.Z - P.AXLE_Z) < P.EASE_REACH:
        return True
    rear = p.Y < P.SHOULDER[1] + P.REAR_WALL + P.EASE and p.Z < P.SHELF_Z + P.SNUG
    return rear or p.Z < P.PAD_TOP + P.EASE_REACH
