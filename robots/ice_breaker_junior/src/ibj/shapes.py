"""Small drawing helpers shared by the part files (all in the body frame)."""
import math

import build123d as bd

SPOT_LEAN = 1.05      # wall run per rise of an open spot face: the corner turns less than 45 degrees
DRAFT = 0.07           # the same for a wall above such a chamfer: both corners stay under 45 degrees
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def footed(x0, x1, y0, y1, z0, z1, leg, *walls):
    """Box that stands on `walls` ("-z": on the plane z0, "+x": on the plane x1, ...) with a 45 degree foot all round."""
    lo, hi = [min(x0, x1), min(y0, y1), min(z0, z1)], [max(x0, x1), max(y0, y1), max(z0, z1)]
    s = box(x0, x1, y0, y1, z0, z1)
    for w in walls:
        k = "xyz".index(w[1])
        at, inward = (lo[k], 1) if w[0] == "-" else (hi[k], -1)
        s += bd.loft([_rect(lo, hi, k, at, leg), _rect(lo, hi, k, at + inward * leg, 0)])
    return s


def _rect(lo, hi, k, at, grow):
    """The box's cross-section on axis `k` at `at`, larger by `grow` all round."""
    i, j = (n for n in range(3) if n != k)
    corners = []
    for a, b in ((lo[i] - grow, lo[j] - grow), (hi[i] + grow, lo[j] - grow), (hi[i] + grow, hi[j] + grow), (lo[i] - grow, hi[j] + grow)):
        p = [0.0, 0.0, 0.0]
        p[i], p[j], p[k] = a, b, at
        corners.append(tuple(p))
    return bd.make_face(bd.Polyline(*corners, close=True))


def _face(points):
    return bd.make_face(bd.Polyline(*points, close=True))


def yz(points, x0, x1):
    """Prism: outline [(y, z)] extruded from x0 to x1."""
    lo, hi = sorted((x0, x1))
    return bd.extrude(bd.Plane.YZ.offset(lo) * _face(points), hi - lo)


def xy(points, z0, z1):
    return bd.extrude(bd.Plane.XY.offset(z0) * _face(points), z1 - z0)


def xcyl(r, x0, x1, y, z):
    lo, hi = sorted((x0, x1))
    return bd.Pos(lo, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, hi - lo, align=MIN)


def ycyl(r, y0, y1, x, z):
    return bd.Pos(x, y1, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, y1 - y0, align=MIN)


def zcyl(r, z0, z1, x, y):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=MIN)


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
    face = bd.Plane.XZ * _face([(0, 0), (r, 0), (r + up * DRAFT / 2, up), (0, up)])
    return bd.Plane(at, z_dir=tuple(-a for a in axis)) * bd.revolve(face, bd.Axis.Z)


def hull_yz(circles, x0, x1):
    """Convex hull of circles [(y, z, r)] extruded along x."""
    lo, hi = sorted((x0, x1))
    sk = bd.make_hull((bd.Sketch() + [bd.Pos(y, z) * bd.Circle(r) for y, z, r in circles]).edges())
    return bd.extrude(bd.Plane.YZ.offset(lo) * sk, hi - lo)


def mirror_x(s):
    return s.mirror(bd.Plane.YZ)


def side(part, sgn):
    """Parts are drawn for the right side; sgn = -1 gives the left one."""
    return part if sgn > 0 else mirror_x(part)
