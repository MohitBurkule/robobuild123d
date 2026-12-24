"""Red printed plough: a hollow scoop with an arched top, slotted for the forks."""

import build123d as bd

from robot.shapes import box as bx, one as solid, pair as both, rod_x, yz_face

from . import fasteners as F, params as P


def _arch(inset):
    """D-shaped front elevation, extruded along y over the whole plough."""
    a, b = P.PL_HX - inset, P.PL_TOP - P.PL_ARCH_Z - inset
    d = bd.Ellipse(a, b) & bd.Pos(0, b) * bd.Rectangle(2 * a, 2 * b)
    d = bd.Pos(0, P.PL_ARCH_Z) * d + bd.Pos(0, P.PL_ARCH_Z / 2) * bd.Rectangle(2 * a, P.PL_ARCH_Z)
    front = bd.Plane.XZ * d
    return bd.extrude(front, -P.TIP_Y)


def _swept(face, half):
    """The side profile carried straight across the front, then back along both flanks."""
    mid = bd.extrude(face, half, both=True)
    flank_x = P.PL_HX - P.PL_FRONT_HX
    k = 1 + P.EPS / flank_x
    flank = bd.Pos(half, 0, 0) * bd.Solid.extrude(face.face(), bd.Vector(flank_x * k, -P.PL_FLANK_DY * k, 0))
    return mid + both(flank)


def outer():
    back, top = (P.PL_Y0, P.PL_Z0), (P.PL_Y0, P.FACE[-1][1])
    lip = (P.LIP_Y, P.PL_Z0)
    face = yz_face(
        [
            bd.Polyline(top, back, lip, (P.LIP_Y, P.PL_Z0 + P.LIP_T), P.FACE[0]),
            bd.Spline(*P.FACE),
            bd.Line(P.FACE[-1], top),
        ]
    )
    body = _swept(face, P.PL_FRONT_HX) & _arch(0)
    return body & bx(-P.PL_HX, P.PL_HX, P.PL_Y0, P.TIP_Y, P.PL_Z0, P.PL_TOP)


def _hollow():
    y0, low = P.PL_Y0 - P.EPS, P.PL_Z0 - P.EPS
    inner = [(y - P.PL_T, z) for y, z in P.FACE]
    roof = P.PL_ROOF_Z + P.EPS
    face = yz_face(
        [bd.Polyline(inner[-1], (y0, inner[-1][1]), (y0, low), (inner[0][0], low), inner[0]), bd.Spline(*inner)]
    )
    core = _swept(face, P.PL_FRONT_HX - P.PL_T / 2) & _arch(P.PL_T)
    under = yz_face(
        bd.Polyline(
            (y0, low), (P.TIP_Y, low), (P.TIP_Y, roof - P.PL_ROOF_SLOPE * (P.TIP_Y - y0)), (y0, roof), close=True
        )
    )
    core = core & bd.extrude(under, P.PL_HX, both=True)
    open_back = bx(-P.BODY_HX, P.BODY_HX, y0, P.TIP_Y, low, P.PL_TOP)
    behind_wall = bx(-P.PL_HX, P.PL_HX, P.PL_Y0 + P.PL_T, P.TIP_Y, low, P.PL_TOP)
    return core & (open_back + behind_wall)


def _ribs():
    """Two webs per fork, the central screw post and the two posts over the tub tongues."""
    post_top = P.PL_SCREW_Z[1] + P.PL_BOSS_HX
    out = [bx(-P.PL_BOSS_HX, P.PL_BOSS_HX, P.PL_Y0, P.TIP_Y, P.PL_SCREW_Z[0] - P.PL_BOSS_HX, post_top)]
    out.append(bx(-P.PL_RIB_T, P.PL_RIB_T, P.PL_Y0, P.TIP_Y, P.PL_Z0, P.PL_SCREW_Z[0]))  # web under the post
    half = P.FORK_T / 2 + P.SLIP
    for x in P.FORK_X:
        for s in (-1, 1):
            out.append(
                bx(x + s * half, x + s * (half + 2 * P.PL_RIB_T), P.PL_Y0, P.TIP_Y, P.PL_Z0, P.POCKET_TOP + P.PL_T)
            )
    z0 = P.BODY_Z0 + P.TONGUE_T  # screw posts standing on the tub tongues
    out += both(bx(P.TONGUE_X - P.TONGUE_HX, P.TONGUE_X + P.TONGUE_HX, P.PL_Y0, P.TIP_Y, z0, P.PL_SCREW_Z[0]))
    return out


def build():
    skin = outer()
    p = skin - _hollow()
    p = p + [r & skin for r in _ribs()]
    half = P.FORK_T / 2 + P.SLIP
    for x in P.FORK_X:  # arched slot, open to the floor and the back: the fork slides in from behind
        p -= bx(x - half, x + half, P.PL_Y0 - P.EPS, P.TIP_Y, P.PL_Z0 - P.EPS, P.SLOT_TOP)
        p -= bx(x - half, x + half, P.PL_Y0 - P.EPS, P.TAIL_Y1 + P.GAP, P.PL_Z0, P.POCKET_TOP)
        r = P.ROD_D / 2 + P.SLIP / 2
        p -= rod_x(r, x - P.ROD_HX, x + P.ROD_HX, P.ROD_Y, P.ROD_Z)
        p -= bx(x - P.ROD_HX, x + P.ROD_HX, P.PL_Y0 - P.EPS, P.ROD_Y, P.ROD_Z - r, P.ROD_Z + r)
    return solid(F.cut("plough", p))
