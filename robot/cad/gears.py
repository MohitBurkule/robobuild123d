"""Printable gears from named numbers: `spur(...)` and `bevel(...)` with involute flanks and backlash.

Both put a tooth centre on the local +x axis (`gap=True`: a tooth gap), so a pair meshes when one member faces the mesh
line with a tooth and the other with a gap. Teeth are module `m`, addendum m, dedendum DEDENDUM x m.

spur(m, z, width)        axis z, centred on the origin; centre distance of a pair = m * (za + zb) / 2.
bevel(m, z, mate, face)  axis z, cone apex at the origin, teeth facing the apex: put both members' origins on the point
                         where the axes cross and point each member's local +z along its own shaft. Tooth form is the
                         usual back-cone (Tredgold) involute, tapering to the apex.
Declare the pair in the spec's `gears` list; robot/checks/gears.py turns them together and measures the mesh.
"""

from __future__ import annotations

import math

DEDENDUM = 1.25
PRESSURE_DEG = 20.0
FLANK_POINTS = 5
ROOT_LAP = 0.15  # mm the gear body runs past both tooth ends, so a flat tooth foot never leaves hair edges on the round body


def _inv(a):
    return math.tan(a) - a


def tooth(m, zv, backlash, root_extra):
    """Outline [(tangential, height above the pitch circle)] of one tooth of a gear with (virtual) tooth count zv."""
    rp = m * zv / 2
    al = math.radians(PRESSURE_DEG)
    rb, ra, rf = rp * math.cos(al), rp + m, rp - DEDENDUM * m
    half = math.pi / (2 * zv) - backlash / (2 * rp)  # half tooth angle at the pitch circle
    lo = max(rb, rf - ROOT_LAP)  # the bend at the foot stays below the gear body
    right = []
    for i in range(FLANK_POINTS):
        r = lo + (ra - lo) * i / (FLANK_POINTS - 1)
        t = half + _inv(al) - _inv(math.acos(min(1.0, rb / r)))
        right.append((r * math.sin(t), r * math.cos(t) - rp))
    foot = right[0][0]
    right.insert(0, (foot, -DEDENDUM * m - root_extra))
    return right + [(-x, y) for x, y in reversed(right)]


def spur(m, z, width, backlash=0.15, gap=False, bore=0.0):
    import build123d as bd

    rf = m * (z / 2 - DEDENDUM)
    pts = [(h + m * z / 2, t) for t, h in tooth(m, z, backlash, m / 2)]
    sk = bd.Sketch() + bd.Circle(rf)
    one = bd.make_face(bd.Polyline(*pts, close=True))
    turn = 180.0 / z if gap else 0.0
    sk += [bd.Rot(0, 0, turn + 360.0 * i / z) * one for i in range(z)]
    if bore:
        sk -= bd.Circle(bore / 2)
    return bd.Pos(0, 0, -width / 2) * bd.extrude(sk, width)


def pitch_angle(z, mate, shaft_deg=90.0):
    """Pitch cone half angle (radians) of the member with z teeth."""
    s = math.radians(shaft_deg)
    return math.atan2(math.sin(s), mate / z + math.cos(s))


def pitch_height(m, z, mate, shaft_deg=90.0):
    """Distance along the gear's own axis from the apex to its tooth root circle at the outer end."""
    d = pitch_angle(z, mate, shaft_deg)
    return m * z / (2 * math.tan(d)) + DEDENDUM * m * math.sin(d)


def bevel(m, z, mate, face, back=1.5, backlash=0.15, gap=False, bore=0.0, shaft_deg=90.0):
    """`m` is the module at the outer end; `face` the tooth length along the cone; `back` solid thickness behind it."""
    import build123d as bd

    d = pitch_angle(z, mate, shaft_deg)
    sd, cd = math.sin(d), math.cos(d)
    ro = m * z / (2 * sd)  # outer cone distance
    k = (ro - face) / ro
    outline = tooth(m, z / cd, backlash, m / 2)

    def at(t, h):  # back-cone plane at the outer end -> gear frame (tooth on +x)
        return bd.Vector(ro * sd + h * cd, t, ro * cd - h * sd)

    big = [at(t, h) for t, h in outline]
    faces = [bd.make_face(bd.Polyline(*[p * s for p in big], close=True)) for s in (k, 1.0)]
    one = bd.loft(faces, ruled=True)
    root = at(0, -DEDENDUM * m)
    zb = root.Z + back
    toe, heel = (root * s for s in (k - ROOT_LAP / ro, 1 + ROOT_LAP / ro))
    prof = bd.Polyline((0, 0, toe.Z), (toe.X, 0, toe.Z), (heel.X, 0, heel.Z), (heel.X, 0, zb), (0, 0, zb), close=True)
    body = bd.revolve(bd.make_face(prof), axis=bd.Axis.Z)
    turn = 180.0 / z if gap else 0.0
    out = body.fuse(*[bd.Rot(0, 0, turn + 360.0 * i / z) * one for i in range(z)])
    if bore:
        out = out - bd.Cylinder(bore / 2, 4 * ro)
    return out
