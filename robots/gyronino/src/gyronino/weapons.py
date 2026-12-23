"""The two weapons and their bevel drive. Ring and bar are flat laser-cut steel; gears are printed around the same cone."""
import build123d as bd

from robot.cad import gears

from . import params as P
from .solids import prism, rod

# bar outline in its own frame, fishtail toward -v, claw toward +v (traced from the photos, unit = the end radius)
TAIL = ((-0.11, 0.0), (-0.12, -0.58), (-0.28, -0.93), (0.0, -1.0), (0.26, -0.88), (0.12, -0.58), (0.11, 0.0))
CLAW = ((-0.30, 0.0), (-0.62, 0.35), (-0.56, 0.72), (-0.25, 0.97), (0.12, 0.99), (0.36, 0.93), (0.30, 0.78), (0.02, 0.74),
        (-0.14, 0.56), (-0.06, 0.38), (0.20, 0.30), (0.34, 0.0))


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
    spokes = [bd.Rot(0, 0, a) * bd.Rectangle(2 * P.RING_IN + P.SHEET, P.SPOKE_W) for a in (0, 90)]
    lugs = [bd.Pos(0, s * (P.RING_R + P.RING_LUG / 2 - 0.5)) * bd.Rectangle(P.LUG_W, P.RING_LUG + 1) for s in (-1, 1)]
    return _sheet(_rounded([rim, *spokes, *lugs, bd.Circle(P.HUB_R)]), P.RING_X, P.RING_PHASE)


def bar():
    tail = bd.make_face(bd.Polyline(*[(u * P.TAIL_R, v * P.TAIL_R) for u, v in TAIL], close=True))
    pts = [(u * P.CLAW_R, v * P.CLAW_R) for u, v in CLAW]
    claw = bd.make_face(bd.Spline(*pts) + bd.Line(pts[-1], pts[0]))
    return _sheet(_rounded([tail, claw, bd.Circle(P.HUB_R)]), P.BAR_X, P.BAR_PHASE)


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
