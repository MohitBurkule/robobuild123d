"""Bolt-on wedge blocks, their eye badges and the four sheet forks (right-hand geometry, mirrored for the left)."""

import build123d as b

from . import params as P
from .shapes import box, common, cut, fuse, rod, yz

BIG = 100.0


def _block(n, inset=0.0, back=0.0):
    """Wedge block: sloped face, slanted inner cheek. `inset` shrinks every skin, `back` opens the rear."""
    steep = (1 + P.SLOPE ** 2) ** 0.5
    z0, z1, y0 = P.WEDGE_Z0 + inset, P.WEDGE_Z1 - inset, P.WEDGE_BACK - back
    s = yz([(y0, z0), (P.face_y(z0) - inset * steep, z0), (P.face_y(z1) - inset * steep, z1), (y0, z1)], 0, n.hw - inset)
    inner = [(-1, -1), (n.cheek_x(-1) + inset, -1), (n.cheek_x(BIG) + inset, BIG), (-BIG, BIG)]
    f = b.Face(b.Wire.make_polygon([b.Vector(x, 0, z) for x, z in inner], close=True))
    return cut(s, b.Solid.extrude(f, b.Vector(0, BIG, 0)))


def wedge(n):
    block, shell = _block(n), cut(_block(n), _block(n, P.WEDGE_T, P.WALL))
    xo, xi = (x - s * t / 2 for x, t, s in zip(n.fork_x, n.fork_t, (1, -1)))   # faces the clamps bear on
    top = P.FORK_ROOT + P.FORK_COVER
    bosses = [rod(P.FACE_BOSS_R, (x, P.WEDGE_BACK, z), (0, 1, 0), P.WEDGE_TOE_Y - P.WEDGE_BACK) for x, z in P.FACE_SCREWS]
    # solid cheek blocks either side of each tine
    clamps = [box((xo - P.CLAMP_IN, n.hw), (P.WEDGE_BACK, P.CLAMP_Y), (0, top)),
              box((0, xi + P.CLAMP_IN), (P.WEDGE_BACK, P.CLAMP_Y), (0, top))]
    s = fuse(shell, *[common(a, block) for a in bosses + clamps])
    hole = rod(P.FACE_HOLE_R, (P.FACE_HOLE_X, P.WEDGE_BACK - 1, P.FACE_HOLE_Z), (0, 1, 0), BIG)
    return cut(s, hole, _slot(n, 0), _slot(n, 1))


TIP_LOW, REST = 0.2, 0.028         # height of the ground tip, slope of the tine
ROOT_Y0, ROOT_Y1, TINE_Y = P.WEDGE_BACK + 0.3, 37.6, 38.6
# barb outline behind the tip: (back from the tip, z)
BARB = ((0.5, 0.9), (7.2, 5.5), (7.8, 5.2))
PRINTED_NOSE = ((0.0, 1.5), (0.8, 1.9))          # a printed tine needs a blunter nose than laser-cut plate
BARB_FOOT, FORK_FILLET = 6.4, 0.5


def _under(y, tip):
    """Underside of the tine: it rests on its tip and rises toward the wedge."""
    return TIP_LOW + (tip - y) * REST


def _slot(n, k, c=P.FORK_GAP):
    """Clearance slot of one tine, open at the back and at the floor."""
    x, half, tip = n.fork_x[k], n.fork_t[k] / 2, n.fork_tip[k]
    top = _under(TINE_Y, tip) + P.FORK_H
    pts = [(P.WEDGE_BACK - 1, -1), (tip, -1), (tip, top + c), (TINE_Y + c, top + c),
           (ROOT_Y1 + c, P.FORK_ROOT + c), (P.WEDGE_BACK - 1, P.FORK_ROOT + c)]
    return yz(pts, x - half - c, x + half + c)


def fork(n, k):
    """Laser-cut tine: tall clamped root, slim beam, barbed tip."""
    yt, foot = n.fork_tip[k], n.fork_tip[k] - BARB_FOOT
    nose = [(0, 2 * TIP_LOW + P.FUSE), BARB[0]] if n.fork_t[k] == P.PLATE_FORK else PRINTED_NOSE
    pts = [(ROOT_Y0, _under(ROOT_Y0, yt)), (yt, TIP_LOW)] + [(yt - d, z) for d, z in (*nose, *BARB[1:])]
    pts += [(foot, _under(foot, yt) + P.FORK_H), (TINE_Y, _under(TINE_Y, yt) + P.FORK_H), (ROOT_Y1, P.FORK_ROOT), (ROOT_Y0, P.FORK_ROOT)]
    x0 = n.fork_x[k] - n.fork_t[k] / 2
    f = b.Face(b.Wire.make_polygon([b.Vector(x0, y, z) for y, z in pts], close=True))
    inner = [v for v in f.vertices() if min(abs(v.Y - foot), abs(v.Y - TINE_Y)) < P.SEAM / 2]
    return b.Solid.extrude(f.fillet_2d(FORK_FILLET, inner), b.Vector(n.fork_t[k], 0, 0))


# eye outline and pupil in the plane of the sloped face, u to the viewer's right, v up (traced from the AWS 72 photo):
# corner, then a point on the arc to the next corner
EYE = ((-2.4, 6.2), (2.2, 5.0), (5.9, 2.4), (4.4, -2.9), (-0.6, -6.2), (-3.5, -5.4), (-5.9, -4.1), (-5.2, 1.3))
PUPIL = ((-2.4, 4.6), (0.8, 1.9), (1.4, -1.5), (-0.4, -2.8), (-2.4, -1.5), (-2.9, 1.7))


def eye(side, depth=P.EYE_T + P.FUSE):
    """White eye inlaid flush in the sloped face; the pupil is the black wedge showing through."""
    x, z = P.EYE_AT
    pl = b.Plane(origin=(side * x, P.face_y(z), z), x_dir=(-1, 0, 0), z_dir=(0, 1, P.SLOPE))

    def face(pts):
        w = [pl.from_local_coords(q) for q in pts]
        return b.Face(b.Wire([b.Edge.make_three_point_arc(w[k], w[k + 1], w[(k + 2) % len(w)]) for k in range(0, len(w), 2)]))

    into = pl.z_dir * -depth
    return cut(b.Solid.extrude(face(EYE), into), b.Solid.extrude(face(PUPIL), into))
