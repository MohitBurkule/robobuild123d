"""The green print: floor, the two D-tailed side guards, motor cradles, battery and ESC fences, bulkhead, rear wall."""

from math import cos, sin

from build123d import Align, Axis, Box, Circle, Cylinder, Plane, Polyline, Pos, extrude, fillet, make_face, mirror

from . import params as P

FAR = 200.0
UP = (Align.CENTER, Align.CENTER, Align.MIN)
NORMAL = (0, sin(P.A), cos(P.A))  # square to the wedge plate

# seat of the wedge
SEAT_GAP = 0.05  # wedge plate to its seat on the guards
LUG_IN, LUG_T = 4.0, 1.8  # lug over the wedge tab: reach inboard, thickness
LUG_Y0, LUG_Y1 = P.TAB_Y0, P.TAB_Y1 - 2.0
LUG_Z = P.TAB_TOP + P.FIT

# gearmotor (catalogue body, about its own origin)
MOTOR_HALF_Y, MOTOR_HALF_Z = 6.0, 5.0
MOTOR_BACK, MOTOR_FACE = -11.25, 11.25
CAN_X = -4.5  # middle of the can
MOTOR_TOP = P.AXLE_Z + MOTOR_HALF_Z
RIB = 2.0
END_FIT = 0.12  # play along the shaft, per end
STOP_Z = P.AXLE_Z - 2.4  # end stops reach up to just under the shaft boss and the terminals

# strap over each can: hooked into the rear wall, one screw at the front
STRAP_W, STRAP_T = 5.0, 1.8
STRAP_X = P.MOTOR_X + CAN_X
STRAP_SCREW_Y = MOTOR_HALF_Y + P.FIT + 3.2
POST_R = 3.2
ARCH_W, ARCH_Z = 8.0, 5.8  # opening through the cradle ribs, under the motor

# electronics
BAT = (28.0, 18.0, 10.0)
ESC = (32.0, 19.0, 2.5)
FENCE_T, BAT_FENCE, ESC_FENCE = 1.2, 4.0, 2.4
BAT_Y = P.DECK_REAR + P.SKIRT_T + P.FIT + BAT[1] / 2
BAT_TOP = P.FLOOR_Z + BAT[2]
ESC_Y = BAT_Y + BAT[1] / 2 + 2 * P.FIT + FENCE_T + ESC[1] / 2

# rear wall, tall behind the gearbox and the can, low between [photo]
REAR_HALF = 34.0
REAR_NOTCHES = ((11.0, 15.5), (24.0, 27.5))
REAR_NOTCH = 3.0

# lightening windows in the floor, either side of the electronics
WINDOW_X = (BAT[0] / 2 + 12.5, P.GUARD_IN - 3.5)
WINDOW_Y = (P.WHEEL_R + 4.0, P.on_plate(P.SCREW_S)[0] - P.BOSS_R - 3.0)


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=UP)


def _slab(lo, hi):
    """Layer parallel to the wedge plate, from `lo` to `hi` above its top face."""
    return Plane(origin=(0, *P.on_plate(P.WALL_S, lo)), x_dir=(1, 0, 0), z_dir=NORMAL).location * Box(FAR, FAR, hi - lo, align=UP)


BOSS_HALF = P.BOSS_R + 0.4  # half the pad's length along the guard
ABOVE_SEAT = (-P.PLATE_T - SEAT_GAP, FAR)  # the wedge's space: the floor and bosses stay out of it


def _guard():
    """Right side guard: flat bottom, top edge carrying the wedge plate, then the lug over the wedge's rear tab and a
    round tail behind the wheel."""
    pl = Plane(origin=(P.GUARD_IN, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    under, toe = -P.PLATE_T - SEAT_GAP, -P.TOE_T - SEAT_GAP
    nose, end = P.AXLE_TO_LIP - P.NOSE, P.TOE_S + P.FIT  # step up behind the wedge's thick toe
    side = Polyline((nose, P.CLEAR), (nose, P.plate_z(nose, toe)), P.on_plate(end, toe), P.on_plate(end, under),
                    (LUG_Y1, P.plate_z(LUG_Y1, under)), (LUG_Y1, LUG_Z + LUG_T), (LUG_Y0, LUG_Z + LUG_T), (P.GUARD_Y, P.GUARD_Z + P.GUARD_R),
                    (P.GUARD_Y, P.CLEAR), close=True)
    tail = Pos(P.GUARD_Y, P.GUARD_Z) * Circle(P.GUARD_R)
    return extrude(pl * (make_face(side) + tail), P.GUARD_T) & block(0, P.HALF, -FAR, FAR, P.CLEAR, FAR)


def _lug():
    return block(P.GUARD_IN - LUG_IN, P.GUARD_IN + 1, LUG_Y0, LUG_Y1, LUG_Z, LUG_Z + LUG_T)


def boss_frame():
    """(point on the plate top, unit vector down the screw) of the right front screw."""
    return (P.SCREW_X, *P.on_plate(P.SCREW_S)), tuple(-v for v in NORMAL)


def _boss():
    """Pad for the right front screw: round towards the middle of the robot, joined to the guard on the other side."""
    (x, y, z), d = boss_frame()
    y += d[1] * (z - P.FLOOR_Z) / 2  # the screw leans, so centre the pad on the middle of its length
    pad = block(x - P.BOSS_R, P.GUARD_IN + 1, y - BOSS_HALF, y + BOSS_HALF, P.CLEAR, FAR)
    pad = fillet(pad.edges().filter_by(Axis.Z).group_by(Axis.X)[0], P.BOSS_R)
    return pad - _slab(*ABOVE_SEAT)


def _cradle():
    """Seat of the right gearmotor: two U ribs, an end stop at each end, and the post for the strap screw."""
    half = MOTOR_HALF_Y + P.FIT
    low, x = P.AXLE_Z - MOTOR_HALF_Z, P.MOTOR_X
    out = None
    for x0 in (STRAP_X - RIB / 2, x + MOTOR_FACE - RIB - 1):
        x1 = x0 + RIB
        rib = block(x0, x1, P.REAR_Y, half + P.WALL, P.CLEAR, MOTOR_TOP) - block(x0, x1, -half, half, low, FAR)
        out = rib if out is None else out + rib
    for x0 in (x + MOTOR_BACK - END_FIT - P.WALL, x + MOTOR_FACE + END_FIT):
        out += block(x0, x0 + P.WALL, P.REAR_Y, half, P.CLEAR, STOP_Z)
    x_end = x + MOTOR_FACE + END_FIT + P.WALL
    out += block(STRAP_X, x_end, half, half + P.WALL, P.CLEAR, low)  # sill that ties the ribs together
    arch = ARCH_W / 2
    out -= block(STRAP_X - RIB, x_end, -arch, arch, P.FLOOR_Z, P.FLOOR_Z + ARCH_Z)
    out += block(STRAP_X - POST_R, STRAP_X + POST_R, half, STRAP_SCREW_Y, P.CLEAR, MOTOR_TOP)
    return out + Pos(STRAP_X, STRAP_SCREW_Y, P.CLEAR) * Cylinder(POST_R, MOTOR_TOP - P.CLEAR, align=UP)


def strap_slot(gap=0.0):
    """Slot in the rear wall for the strap's tongue (right side)."""
    w = STRAP_W / 2 + gap
    return block(STRAP_X - w, STRAP_X + w, P.REAR_Y - 1, P.REAR_Y + P.WALL + 1, MOTOR_TOP - gap, MOTOR_TOP + STRAP_T + gap)


def _rear_wall():
    wall = block(-REAR_HALF, REAR_HALF, P.REAR_Y, P.REAR_Y + P.WALL, P.CLEAR, MOTOR_TOP + STRAP_T + P.WALL + P.FIT)
    for x0, x1 in REAR_NOTCHES:
        notch = block(x0, x1, P.REAR_Y - 1, P.REAR_Y + P.WALL + 1, P.REAR_Z - REAR_NOTCH, FAR) + strap_slot(P.FIT)
        wall -= notch + mirror(notch, Plane.YZ)
    return wall


def _fence(cy, size, h):
    """Low printed fence round a flat component."""
    a, b = size[0] / 2 + P.FIT, size[1] / 2 + P.FIT
    return (block(-a - FENCE_T, a + FENCE_T, cy - b - FENCE_T, cy + b + FENCE_T, P.CLEAR, P.FLOOR_Z + h)
            - block(-a, a, cy - b, cy + b, P.CLEAR, FAR))


def _floor():
    """Full width under the wedge, narrow between the wheels, with a window each side of the electronics."""
    r = P.WHEEL_R + P.RUN_GAP
    out = block(-P.GUARD_IN - 1, P.GUARD_IN + 1, r, P.FLOOR_FRONT, P.CLEAR, P.FLOOR_Z)
    out += block(-REAR_HALF, REAR_HALF, P.REAR_Y, r, P.CLEAR, P.FLOOR_Z)
    toe = block(P.TOE_IN, P.GUARD_IN + 1, r, P.TOE_FRONT, P.CLEAR, P.FLOOR_Z)
    out += toe + mirror(toe, Plane.YZ)
    window = block(*WINDOW_X, *WINDOW_Y, 0, FAR)
    window = fillet(window.edges().filter_by(Axis.Z), 3 * P.FILLET)
    return out - window - mirror(window, Plane.YZ) - _slab(*ABOVE_SEAT)


def _front():
    """Right guard and screw pad standing on the floor, with every inside corner between them rounded."""
    x, y0, tiny = P.GUARD_IN, P.WHEEL_R + P.RUN_GAP, P.FIT / 10
    body = _floor() + _guard() + _boss()

    def pad_side(e):
        c = e.center()
        return abs(c.X - x) < tiny and c.Z > P.FLOOR_Z and c.Y > WINDOW_Y[1] and c.Y < P.TOE_FRONT - P.FIT
    body = fillet(body.edges().filter_by(Axis.Z).filter_by(pad_side), 1.5 * P.FILLET)  # larger than the floor fillet it meets

    def root(e):
        c = e.center()
        flat = all(abs(v.Z - P.FLOOR_Z) < tiny for v in e.vertices())
        on_guard = abs(c.X - x) < tiny
        on_pad = P.SCREW_X - 1.1 * P.BOSS_R < c.X < x and c.Y > WINDOW_Y[1] + tiny
        return flat and (on_guard or on_pad) and y0 < c.Y < P.TOE_FRONT - P.FIT
    return fillet(body.edges().filter_by(root), P.FILLET)


def chassis():
    half = _front() + _lug() + _cradle()
    body = half + mirror(half, Plane.YZ)
    return body + _rear_wall() + _fence(BAT_Y, BAT, BAT_FENCE) + _fence(ESC_Y, ESC, ESC_FENCE)


def strap():
    """Flat clamp over the right motor can; the tongue slides into the rear wall, the front end is screwed down."""
    y1 = STRAP_SCREW_Y + POST_R
    w = STRAP_W / 2
    bar = block(STRAP_X - w, STRAP_X + w, P.REAR_Y, y1, MOTOR_TOP, MOTOR_TOP + STRAP_T)
    return fillet(bar.edges().filter_by(Axis.Z).group_by(Axis.Y)[-1], w - P.FIT)


def strap_screw():
    return STRAP_X, STRAP_SCREW_Y, MOTOR_TOP + STRAP_T
