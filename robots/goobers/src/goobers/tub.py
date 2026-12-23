"""The lower red print: floor, flared side walls with the visible rim, front band, motor bays, battery and ESC fences."""

from build123d import Align, Axis, Cylinder, Plane, Pos, Rectangle, Rot, Torus, fillet, mirror

from . import params as P
from .base import FAR, UP, block, both, plan, post, prism, room, side, corner_post

OUTLINE = [(P.LIP_X, P.LIP_Y), (P.BEND_X, P.BEND_Y), (P.OUTER_X, P.OUTER_Y), (P.REAR_X, P.REAR_Y)]

# gearmotor standing on its narrow side (catalogue body turned 90 deg about its shaft)
MOTOR_Y, MOTOR_Z = 5.0, 6.0
MOTOR_BACK, MOTOR_FACE = -11.25, 11.25
CAN_X = -6.0  # where the inner rib holds the can
MOTOR_LOW, MOTOR_TOP = P.AXLE_Z - MOTOR_Z, P.AXLE_Z + MOTOR_Z
END_FIT = 0.12
BAY_WALL = 2.1
SHAFT_SLOT = 2.5  # half width of the slot the shaft boss drops through
RIB = 3.0
GEARS_X = P.SCREW_X - P.BOSS_R + RIB / 2 - P.MOTOR_X  # outer rib: its side runs flush into the screw post
BACK_STOP_Z = P.AXLE_Z - 4.4  # below the terminals

BAT, BAT_Y = (28.0, 18.0, 10.0), 9.6
ESC, ESC_Y = (32.0, 19.0, 2.5), 30.4
FENCE_T, BAT_FENCE, ESC_FENCE = 1.2, 4.0, 2.2

TOE_POST_Z, TOE_GRIP = 4.2, 1.5  # hidden front screws: pad height on the floor, plastic under the head


def _under():
    """Side view of the tub: flat bottom that drops to the lip, front band, level rim."""
    toe = (P.LIP_Y - P.TOE, P.CLEAR)
    return side([(P.LIP_Y, P.LIP_GAP), (P.LIP_Y, P.LIP_EDGE), (P.BEND_Y, P.RIM_Z), (-FAR, P.RIM_Z), (-FAR, P.CLEAR), toe], toe, FAR / 10)


TIP_H = 2.7  # the cavity under the front band ends where it gets this low


def _cavity():
    """Inside of the tub: open to the top behind the lid's front edge, under the front band's plate ahead of it."""
    tip = P.LIP_Y - (P.FLOOR_Z + P.BAND_T + TIP_H - P.LIP_EDGE) / P.TUB_SLOPE
    ledge = P.FRONT_Y - P.WALL_T  # the lid's front edge stands on the band plate
    corner = corner_post(P.SCREW_X, P.SCREW_Y, P.BOSS_R)
    posts = [corner, mirror(corner, Plane.YZ)]

    def ahead(y):
        return Pos(0, y) * Rectangle(FAR, FAR, align=(Align.CENTER, Align.MIN))
    long, mid = prism(room(OUTLINE, P.WALL_T, [*posts, ahead(tip)], P.CORNER)), P.FLOOR_Z + P.FILLET
    pan = long & block(-FAR, FAR, -FAR, FAR, P.FLOOR_Z, mid + P.FIT)
    pan = fillet(pan.edges().group_by(Axis.Z)[0], P.FILLET)
    back = ledge - TIP_H
    nose = long & side([(tip + 1, mid), (tip + 1, P.tub_z(tip + 1) - P.BAND_T), (back, P.tub_z(back) - P.BAND_T), (back, mid)])
    nose = fillet(nose.edges().filter_by(lambda e: abs(e.center().Z - P.tub_z(e.center().Y) + P.BAND_T) < P.FIT and e.center().Y > back + P.FIT),
                  P.FILLET)
    high = prism(room(OUTLINE, P.WALL_T, [*posts, ahead(ledge)], P.CORNER)) & block(-FAR, FAR, -FAR, FAR, mid, FAR)
    return pan + nose + high


def _motor_bay():
    """Right gearmotor seat: two low walls along the body, a sill under it, an inboard end stop."""
    x0, y = P.MOTOR_X + MOTOR_BACK, MOTOR_Y + P.FIT
    out = None
    for mid in (P.MOTOR_X + CAN_X, P.MOTOR_X + GEARS_X):
        lo, hi = mid - RIB / 2, mid + RIB / 2
        rib = block(lo, hi, -y - BAY_WALL, y + BAY_WALL, P.CLEAR, P.RIM_Z) - block(lo, hi, -y, y, MOTOR_LOW, FAR)
        out = rib if out is None else out + rib
    stop = x0 - END_FIT
    out += block(stop - BAY_WALL, stop, -y - BAY_WALL, y + BAY_WALL, P.CLEAR, BACK_STOP_Z)
    return out


def _relief():
    """Round grooves along the bottom corners of the right motor pocket."""
    y, x0, x1 = MOTOR_Y + P.FIT, P.MOTOR_X + MOTOR_BACK, P.MOTOR_X + MOTOR_FACE
    groove = Pos((x0 + x1) / 2, y, MOTOR_LOW) * Rot(0, 90, 0) * Cylinder(P.RELIEF_R, x1 - x0)
    return groove + mirror(groove, Plane.XZ)


def _fence(cy, size, h):
    a, b = size[0] / 2 + P.FIT, size[1] / 2 + P.FIT
    t = FENCE_T
    return block(-a - t, a + t, cy - b - t, cy + b + t, P.CLEAR, P.FLOOR_Z + h) - block(-a, a, cy - b, cy + b, P.FLOOR_Z, FAR)


def _flare(r, f):
    """Ring that rounds the foot of a post of radius `r` into the floor with radius `f`."""
    ring = Cylinder(r + f, f, align=UP) - Pos(0, 0, f) * Torus(r + f, f)
    return ring


def _toe_pad():
    """Pad on the floor for a hidden front screw. The rear posts are left standing by the cavity."""
    toe = post(P.TOE_SCREW_X, P.TOE_SCREW_Y, P.BOSS_R, P.CLEAR, TOE_POST_Z)
    toe += Pos(P.TOE_SCREW_X, P.TOE_SCREW_Y, P.FLOOR_Z) * _flare(P.BOSS_R, P.FILLET)
    return toe


def _shaft_slot():
    """Open-topped slot in the right wall, so motor and shaft drop straight in."""
    x = P.MOTOR_X + MOTOR_FACE
    return block(x, FAR, -SHAFT_SLOT, SHAFT_SLOT, P.AXLE_Z, FAR) + Pos(x, 0, P.AXLE_Z) * Rot(0, 90, 0) * Cylinder(SHAFT_SLOT, FAR, align=UP)


def tub():
    outer = prism(plan(OUTLINE)) & _under()
    shell = outer - _cavity()
    inside = both(_motor_bay() + _toe_pad()) + _fence(BAT_Y, BAT, BAT_FENCE) + _fence(ESC_Y, ESC, ESC_FENCE)
    return shell + (inside & outer) - both(_shaft_slot() + _relief())
