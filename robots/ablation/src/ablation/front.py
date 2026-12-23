"""Bolt-on wedge blocks and the four sheet forks (right-hand geometry, mirrored for the left)."""

import build123d as b

from . import params as P
from .fasteners import fork_inner_face
from .shapes import box, common, cut, fuse, rod, yz

BIG = 60.0


def _outer(inset=0.0, back=0.0):
    """Wedge block: sloped face, slanted inner cheek. `inset` shrinks every skin, `back` opens the rear."""
    n = 1.0 / ((P.WEDGE_Z1 - P.WEDGE_Z0) ** 2 + (P.WEDGE_TOE_Y - P.WEDGE_TOP_Y) ** 2) ** 0.5
    slope = (P.WEDGE_TOE_Y - P.WEDGE_TOP_Y) / (P.WEDGE_Z1 - P.WEDGE_Z0)
    dy = inset / ((P.WEDGE_Z1 - P.WEDGE_Z0) * n) if inset else 0.0
    z0, z1 = P.WEDGE_Z0 + inset, P.WEDGE_Z1 - inset
    face = lambda z: P.WEDGE_TOE_Y - (z - P.WEDGE_Z0) * slope - dy
    pts = [(P.WEDGE_BACK - back, z0), (face(z0), z0), (max(face(z1), P.WEDGE_BACK - back + 0.01), z1), (P.WEDGE_BACK - back, z1)]
    s = yz(pts, 0, P.WEDGE_HW - inset)
    # inner cheek leans outward toward the floor
    xz = [(-1, -1), (P.WEDGE_IN_TOE + inset, P.WEDGE_Z0), (P.WEDGE_IN_TOP + inset, P.WEDGE_Z1), (-1, BIG)]
    f = b.Face(b.Wire.make_polygon([b.Vector(x, 0, z) for x, z in [(-1, P.WEDGE_Z0 - 1), (P.WEDGE_IN_TOE + inset, P.WEDGE_Z0 - 1),
                                                                    xz[1], xz[2], (P.WEDGE_IN_TOP + inset, BIG), (-1, BIG)]], close=True))
    return cut(s, b.Solid.extrude(f, b.Vector(0, 100, 0)))


def wedge():
    shell = cut(_outer(), _outer(P.WEDGE_T, 5.0))
    block = _outer()
    adds = []
    for x, z in P.FACE_SCREWS:
        adds.append(rod(3.5, (x, P.WEDGE_BACK, z), (0, 1, 0), 20))
    xo, xi = P.FORK_X
    half, top = P.FORK_T / 2, P.FORK_ROOT + 1.8
    # fork clamps: solid cheek blocks either side of each tine
    adds.append(box(xo - half - P.CLAMP_IN, P.WEDGE_HW, P.WEDGE_BACK, 40.0, 0, top))
    adds.append(box(0, xi + half + P.CLAMP_IN, P.WEDGE_BACK, 40.0, 0, top))
    s = fuse(shell, *[common(a, block) for a in adds])
    tools = [rod(P.FACE_HOLE[2] / 2, (P.FACE_HOLE[0], P.WEDGE_BACK - 1, P.FACE_HOLE[1]), (0, 1, 0), 30)]
    return cut(s, *tools, *[_slot(x) for x in (xo, xi)])


ROOT_Y0, ROOT_Y1, TINE_Y = P.WEDGE_BACK + 0.3, 37.6, 38.6


def _under(y):
    """Underside of the tine: it rests on its tip and rises toward the wedge."""
    return 0.2 + (P.FORK_TIP_Y - y) * 0.028


def _slot(x, c=0.1):
    """Clearance slot of one tine, open at the back and at the floor."""
    top = _under(TINE_Y) + P.FORK_H
    pts = [(P.WEDGE_BACK - 1, -1), (P.FORK_TIP_Y, -1), (P.FORK_TIP_Y, top + c), (TINE_Y + c, top + c),
           (ROOT_Y1 + c, P.FORK_ROOT + c), (P.WEDGE_BACK - 1, P.FORK_ROOT + c)]
    return yz(pts, x - P.FORK_T / 2 - c, x + P.FORK_T / 2 + c)


def fork(k):
    """Laser-cut tine: tall clamped root, slim beam, barbed tip ground to an edge."""
    yt, h = P.FORK_TIP_Y, P.FORK_H
    pts = [(ROOT_Y0, _under(ROOT_Y0)), (yt, 0.2), (yt - 0.2, 0.6), (yt - 7.6, 5.4), (yt - 6.2, _under(yt - 6.2) + h),
           (TINE_Y, _under(TINE_Y) + h), (ROOT_Y1, P.FORK_ROOT), (ROOT_Y0, P.FORK_ROOT)]
    x0 = P.FORK_X[k] - P.FORK_T / 2
    f = b.Face(b.Wire.make_polygon([b.Vector(x0, y, z) for y, z in pts], close=True))
    inner = [v for v in f.vertices() if any(abs(v.Y - y) < 1e-3 for y in (yt - 6.2, TINE_Y))]
    return b.Solid.extrude(f.fillet_2d(0.5, inner), b.Vector(P.FORK_T, 0, 0))


# eye outline and pupil in the plane of the sloped face, u to the viewer's right, v up (traced from the AWS 72 photo):
# corner, then a point on the arc to the next corner
EYE = ((-2.6, 6.7), (2.4, 5.4), (6.4, 2.6), (4.8, -3.2), (-0.6, -6.7), (-3.8, -5.9), (-6.4, -4.4), (-5.6, 1.4))
PUPIL = ((-2.6, 5.0), (0.9, 2.0), (1.5, -1.6), (-0.4, -3.0), (-2.6, -1.6), (-3.2, 1.8))


def eye(side, depth=P.EYE_T + P.FUSE):
    """White eye inlaid flush in the sloped face; the pupil is the black wedge showing through."""
    run, rise = P.WEDGE_TOP_Y - P.WEDGE_TOE_Y, P.WEDGE_Z1 - P.WEDGE_Z0
    x, z = P.EYE_AT
    y = P.WEDGE_TOE_Y + run * (z - P.WEDGE_Z0) / rise
    pl = b.Plane(origin=(side * x, y, z), x_dir=(-1, 0, 0), z_dir=(0, rise, -run))

    def face(pts):
        w = [pl.from_local_coords(q) for q in pts]
        return b.Face(b.Wire([b.Edge.make_three_point_arc(w[k], w[k + 1], w[(k + 2) % len(w)]) for k in range(0, len(w), 2)]))

    depth = pl.z_dir * -depth
    return cut(b.Solid.extrude(face(EYE), depth), b.Solid.extrude(face(PUPIL), depth))
