"""Small drawing helpers shared by the part files (all in the body frame)."""
import math

import build123d as bd

from robot.shapes import box, for_side as side, outline, prism_x as yz, prism_z as xy, rod_x as xcyl, rod_y as ycyl, rod_z as zcyl  # noqa: F401

SPOT_LEAN = 1.05      # wall run per rise of an open spot face: the corner turns less than 45 degrees
DRAFT = 0.07           # the same for a wall above such a chamfer: both corners stay under 45 degrees
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def spot(at, axis, r, up, leg=None, draft=DRAFT):
    """Cutter for a level seat of radius `r` at `at`, open against `axis` for `up` mm. Its floor corner is a fillet of radius
    `leg` under a slightly drafted wall; without `leg` the wall leans out all the way, just flat enough not to notch."""
    if leg:
        s = leg * (1 - math.sqrt(0.5))
        rim = bd.ThreePointArc((r, 0), (r + leg - s, s), (r + leg, leg))
        top = (r + leg + (up - leg) * draft, up)
    else:
        rim, top = None, (r + up * SPOT_LEAN, up)
    foot = (r, 0) if rim is None else (r + leg, leg)
    lines = [bd.Line((0, 0), (r, 0)), bd.Line(foot, top), bd.Line(top, (0, up)), bd.Line((0, up), (0, 0))] + ([rim] if rim else [])
    face = bd.Plane.XZ * bd.make_face(bd.Curve() + lines)
    return bd.Plane(at, z_dir=tuple(-a for a in axis)) * bd.revolve(face, bd.Axis.Z)


def flare(at, axis, r, fillet, sink):
    """Filleted foot of a round boss of radius `r` standing on a plate: `at` on the plate's face, `axis` out of it. It
    reaches `sink` into both."""
    s = fillet * (1 - math.sqrt(0.5))
    lines = [bd.ThreePointArc((r + fillet, 0), (r + s, s), (r, fillet)), bd.Line((r, fillet), (r - sink, fillet)),
             bd.Line((r - sink, fillet), (r - sink, -sink)), bd.Line((r - sink, -sink), (r + fillet, -sink)), bd.Line((r + fillet, -sink), (r + fillet, 0))]
    face = bd.Plane.XZ * bd.make_face(bd.Curve() + lines)
    return bd.Plane(at, z_dir=axis) * bd.revolve(face, bd.Axis.Z)


def bore(at, axis, r, up):
    """Cutter above a countersunk head: its wall leans out a little, so it meets the head's cone at under 45 degrees."""
    face = bd.Plane.XZ * outline([(0, 0), (r, 0), (r + up * DRAFT / 2, up), (0, up)])
    return bd.Plane(at, z_dir=tuple(-a for a in axis)) * bd.revolve(face, bd.Axis.Z)


def hull_yz(circles, x0, x1):
    """Convex hull of circles [(y, z, r)] extruded along x."""
    lo, hi = sorted((x0, x1))
    sk = bd.make_hull((bd.Sketch() + [bd.Pos(y, z) * bd.Circle(r) for y, z, r in circles]).edges())
    return bd.extrude(bd.Plane.YZ.offset(lo) * sk, hi - lo)
