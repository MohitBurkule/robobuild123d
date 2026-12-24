"""Arms with their claws, the tubes, the leadscrew and the crab eyes. Drawn for the right side, mirrored for the left."""
import build123d as bd

from . import params as P
from .shapes import box, ease, mirror_x, rod_x, rod_z
from .tub import slab

BIG = 100.0


def _spline_face(points_a, points_b, plane):
    """Face between two smooth curves that share no ends, closed with straight lines."""
    a, b = bd.Spline(*points_a), bd.Spline(*points_b)
    wire = bd.Curve() + [a, bd.Line(points_a[-1], points_b[0]), b, bd.Line(points_b[-1], points_a[0])]
    return plane * bd.make_face(wire)


def claw():
    """Front view (x, z) crossed with the plan (x, y)."""
    top = (P.CLAW_INNER[0], *P.CLAW_TOP)
    bottom = (*reversed(P.CLAW_BOTTOM), P.CLAW_INNER[-1])
    inner = tuple(reversed(P.CLAW_INNER))
    front = bd.Curve() + [bd.Spline(*top), bd.Line(top[-1], bottom[0]), bd.Spline(*bottom), bd.Spline(*inner)]
    # the XZ plane looks along -y, so extrude both ways
    seen = bd.extrude(bd.Plane.XZ * bd.make_face(front), BIG, both=True)
    plan = _spline_face(P.CLAW_FRONT, tuple(reversed(P.CLAW_BACK)), bd.Plane.XY)
    return seen & bd.extrude(plan, BIG)


def arm():
    px, py = P.PIVOT
    r = P.ARM_BOSS_R
    pts = [P.ARM_ELBOW, P.ARM_WRIST, (P.ARM_FRONT_IN, P.ARM_FRONT_Y), (P.ARM_FRONT_OUT, P.ARM_FRONT_Y),
           (P.ARM_OUT, P.TUBE_Y), (px + r, py), (px - r, py)]
    s = bd.make_face(bd.Polyline(*pts, close=True))
    corner = min(s.vertices(), key=lambda v: (v.X - P.ARM_FRONT_OUT) ** 2 + (v.Y - P.ARM_FRONT_Y) ** 2)
    s = bd.fillet([corner], P.ARM_CORNER_R) + bd.Pos(px, py) * bd.Circle(r)
    return slab(s, P.ARM_BOTTOM, P.ARM_TOP)


def claw_right():
    body = arm() + claw()
    half = P.TUBE_R + P.TUBE_SWING
    # the clamp screw pulls the tube against the roof of its slot; the slot is wider, for the swing of the arm
    slot = box(P.ARM_IN - P.WALL, P.TUBE_OUT + P.BLEND, P.TUBE_Y - half, P.TUBE_Y + half, P.TUBE_Z - P.TUBE_R - P.SNUG, P.TUBE_Z + P.TUBE_R)
    slot = slot.fillet(P.TUBE_R, slot.edges().filter_by(bd.Axis.X))
    slot = slot.fillet(P.BLEND, slot.edges().group_by(bd.Axis.X)[-1])
    body = ease(body, (1.0, 0.6))
    return body - slot - rod_z(P.CLAMP_HOLE_R, P.TUBE_Z, P.ARM_TOP, *P.CLAMP) - rod_z(P.POST_R + P.SHAFT_FIT, 0, BIG, *P.PIVOT)


def tube_right(inner=P.TUBE_IN_R):
    t = rod_x(P.TUBE_R, inner, P.TUBE_OUT, P.TUBE_Y, P.TUBE_Z)
    return t - rod_x(P.SCREW_R, inner - 1, P.TUBE_BORE_END, P.TUBE_Y, P.TUBE_Z)


def tube_left():
    return mirror_x(tube_right(P.TUBE_IN_L))


def leadscrew():
    rod = rod_x(P.SCREW_R, -P.SCREW_HALF, P.SCREW_HALF, P.TUBE_Y, P.TUBE_Z)
    flat = box(P.GEAR_X0, P.GEAR_X1, P.TUBE_Y + 2.0, P.TUBE_Y + 5, P.TUBE_Z - 5, P.TUBE_Z + 5)
    return rod - flat


def _eye_frame(side):
    x, lean, up = P.EYES[side]
    return bd.Pos(x, P.TUBE_Y, P.TUBE_Z) * bd.Rot(-lean, 0, 0), up


def eye_clip(side):
    """Ring on the tube, a stalk and the round seat for the eye, drawn upright and leaned forward."""
    frame, up = _eye_frame(side)
    w = P.EYE_W
    ring = bd.Rot(0, 90, 0) * bd.Cylinder(P.TUBE_R + 1.6, w)
    seat = bd.Pos(0, 1.0, up) * bd.Rot(90, 0, 0) * bd.Cylinder(P.EYE_R + 0.6, 2.0)
    stalk = bd.Pos(0, 1.0, up / 2) * bd.Box(w, 2.0, up)
    s = ring + seat + stalk - bd.Rot(0, 90, 0) * bd.Cylinder(P.TUBE_R + 0.05, 2 * w)
    return frame * s


def eye(side):
    frame, up = _eye_frame(side)
    e = bd.Pos(0, 2.0 + P.EYE_T / 2, up) * bd.Rot(-90, 0, 0) * bd.Cylinder(P.EYE_R, P.EYE_T)
    return frame * e.fillet(1.4, e.edges().group_by(bd.Axis.Y)[-1])
