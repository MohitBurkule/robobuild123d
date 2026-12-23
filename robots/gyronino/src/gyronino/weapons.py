"""The two weapons and their bevel drive. Ring and bar are flat laser-cut steel; gears are printed around the same cone."""
import build123d as bd

from robot.cad import gears

from . import params as P
from .solids import prism, rod

def _at_shaft(sk, turn=0.0):
    return bd.Pos(P.SHAFT_Y, P.SHAFT_Z) * bd.Rot(0, 0, turn) * sk


def _sheet(sk, x, turn):
    bore = bd.Circle(P.BRG_OD / 2)
    return prism(_at_shaft(sk - bore, turn), x - P.SHEET / 2, x + P.SHEET / 2)


def _rounded(shapes):
    """Union with every inside corner rounded, as a laser cuts it: grow with round corners, then shrink back."""
    r = P.SHEET / 4
    return bd.offset(bd.offset(bd.Sketch() + shapes, r, kind=bd.Kind.ARC), -r, kind=bd.Kind.ARC)


def ring():
    rim = bd.Circle(P.RING_R) - bd.Circle(P.RING_IN)
    spoke = bd.Rectangle(P.SPOKE_W, 2 * P.RING_IN + P.SHEET)
    lugs = [bd.Pos(0, s * (P.RING_R + P.RING_LUG / 2 - 0.5)) * bd.Rectangle(P.LUG_W, P.RING_LUG + 1) for s in (-1, 1)]
    between = 360 / P.HUB_BOLTS / 2          # lock pin holes, halfway between the hub screws
    pins = bd.PolarLocations(P.HUB_BOLT_R, 2, start_angle=between) * bd.Circle(P.PIN_D / 2)
    return _sheet(_rounded([rim, spoke, *lugs, bd.Circle(P.HUB_R)]) - pins, P.RING_X, P.RING_PHASE)


def _sector(r0, r1, a0, a1):
    """Piece of a ring between two radii and two angles (deg from +v, positive toward -u)."""
    mid = (a0 + a1) / 2
    ray = lambda r, a: bd.Vector(0, r).rotate(bd.Axis.Z, a)  # noqa: E731
    inner = bd.ThreePointArc(ray(r0, a1), ray(r0, mid), ray(r0, a0))
    outer = bd.ThreePointArc(ray(r1, a0), ray(r1, mid), ray(r1, a1))
    return bd.make_face([bd.Line(ray(r0, a0), ray(r1, a0)), outer, bd.Line(ray(r1, a1), ray(r0, a1)), inner])


def _tail():
    """Straight arm toward -v that flares into a fishtail with a round end."""
    w, e = P.TAIL_W / 2, P.TAIL_END_W / 2
    flare = bd.make_face(bd.Polyline((w, 0), (w, -P.TAIL_FLARE), (e, -P.TAIL_R), (0, -P.TAIL_R - e), (-e, -P.TAIL_R), (-w, -P.TAIL_FLARE), (-w, 0), close=True))
    return flare & bd.Circle(P.TAIL_R)


def _claw():
    """Hooked end toward +v: a crescent carried by an eye."""
    eye = bd.Pos(*P.EYE_AT) * bd.Circle(P.EYE_R + P.EYE_RIM)
    eye += bd.Pos(P.EYE_AT[0] / 2, P.EYE_AT[1] / 2) * bd.Rectangle(2 * P.EYE_R, P.EYE_AT[1])
    return bd.Rot(0, 0, P.CLAW_TURN) * (_sector(P.CLAW_IN, P.CLAW_R, *P.CLAW_SPAN) + eye - bd.Pos(*P.EYE_AT) * bd.Circle(P.EYE_R))


def _balanced(ends):
    """Adds a disc to the hub and pushes it off centre until the bar balances on the shaft (it hides behind the gear)."""
    at = bd.Vector(0, 0)
    area = bd.Circle(P.BAR_HUB_R).area
    for _ in range(P.BALANCE_STEPS):
        whole = _rounded([*ends, bd.Circle(P.HUB_R), bd.Pos(at.X, at.Y) * bd.Circle(P.BAR_HUB_R)])
        at -= whole.center(bd.CenterOf.MASS) * (whole.area / area)
    return whole


def bar(turned=False):
    """`turned`: put on the shaft the other way round, hook facing back, as in the AWS 72 photo."""
    outline = _balanced([_tail(), _claw()])
    if turned:
        outline = bd.mirror(outline, about=bd.Plane.YZ)
    return _sheet(outline, P.BAR_X, P.BAR_PHASE_72 if turned else P.BAR_PHASE)


def _bevel(z, mate, **kw):
    return gears.bevel(P.MODULE, z, mate, P.FACE, back=P.WEB, backlash=P.BACKLASH, **kw)


def _big_gear(side):
    """Bevel gear on the shaft, `side` +1 right / -1 left of the motor, teeth toward the motor, a tooth gap straight down."""
    solid = bd.Rot(0, 0, 0) * _bevel(P.Z_GEAR, P.Z_PINION, gap=True)
    solid = bd.Pos(P.MOTOR_X, P.SHAFT_Y, P.SHAFT_Z) * bd.Rot(0, 90 * side, 0) * solid
    return solid


def _seat(x0, x1):
    return rod(P.BRG_OD / 2, x0, x1, P.SHAFT_Y, P.SHAFT_Z)


def _relief(x0, x1):
    return rod(P.SPACER_R + P.BACKLASH * 2, x0, x1, P.SHAFT_Y, P.SHAFT_Z)


def gear_ring():
    front = P.MOTOR_X + P.GEAR_FRONT
    return _big_gear(1) - _relief(front - 1, P.RING_X) - _seat(front - 1, front + P.BRG_W)


def gear_bar():
    front, back = P.MOTOR_X - P.GEAR_FRONT, P.BAR_X + P.SHEET / 2
    hub = rod(P.HUB_R, back, P.MOTOR_X - P.GEAR_HEEL, P.SHAFT_Y, P.SHAFT_Z)
    return _big_gear(-1) + hub - _relief(P.BAR_X, front + 1) - _seat(front - P.BRG_W, front + 1)


def pinion():
    """Upside-down gear on the bell: teeth up toward the shaft, a tooth facing each big gear."""
    solid = bd.Pos(P.MOTOR_X, P.SHAFT_Y, P.SHAFT_Z) * bd.Rot(180, 0, 0) * _bevel(P.Z_PINION, P.Z_GEAR)
    heel = P.SHAFT_Z - gears.pitch_height(P.MODULE, P.Z_PINION, P.Z_GEAR) - P.WEB
    solid += bd.Pos(P.MOTOR_X, P.SHAFT_Y, (P.BELL_TOP + heel + 1) / 2) * bd.Cylinder(P.PINION_HUB_R, heel + 1 - P.BELL_TOP)
    return solid - motor_shaft()


def motor_shaft():
    """The motor's own 2 mm shaft, long enough to carry the pinion, with a flat that drives it."""
    r = P.MOTOR_SHAFT_D / 2
    z0 = P.MOTOR_Z - P.MOTOR_BASE
    rod_z = bd.Pos(P.MOTOR_X, P.SHAFT_Y, (z0 + P.PINION_TOP_Z) / 2) * bd.Cylinder(r, P.PINION_TOP_Z - z0)
    flat = bd.Pos(P.MOTOR_X + r + P.SHAFT_FLAT, P.SHAFT_Y, P.BELL_TOP + P.SHAFT_Z / 2) * bd.Box(2 * r, 2 * r, P.SHAFT_Z)
    return rod_z - flat


PARTS = {f.__name__: f for f in (ring, bar, gear_ring, gear_bar, pinion, motor_shaft)}
