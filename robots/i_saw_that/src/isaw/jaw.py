"""The black printed jaw and its two barbed steel forks."""

from __future__ import annotations

from . import params as P
from .shapes import both, rod_x, slab_x, slab_z, solid, span
from .soften import soften

VALLEYS = [i for i, p in enumerate(P.JAW_SIDE) if 2 < i < len(P.JAW_SIDE) - 4 and P.JAW_SIDE[i - 1][1] > p[1] < P.JAW_SIDE[i + 1][1]]


def build_jaw():
    z0 = P.FOOT_Z
    wall_in = P.JAW_HALF - P.JAW_T
    side = slab_x(P.JAW_SIDE, wall_in, P.JAW_HALF, 0.55, only=VALLEYS)
    post = [(0, z0), (P.POST_Y, z0), (P.POST_Y, P.JAW_SIDE[-2][1]), (P.JAW_FRONT_T, P.POST_Z), (0, P.POST_Z)]
    corner = slab_x(post, P.POST_X, P.JAW_HALF)
    c = P.POST_CHAMFER
    corner = corner - _wedge(c)
    side = side + corner
    # fork tail sits in a slot between the outer pad and the inner block, on a ledge
    side = side + span((P.BLOCK_X0, wall_in + 0.1), P.BLOCK_Y, (z0, P.BLOCK_Z))
    jaw = span((-wall_in - 0.1, wall_in + 0.1), (0, P.JAW_FRONT_T), (z0, P.JAW_FRONT_Z))
    jaw = jaw + span((-P.JAW_FLOOR_X, P.JAW_FLOOR_X), (0, P.JAW_FLOOR_Y), (z0, z0 + P.JAW_FLOOR_T))
    jaw = jaw + span((-wall_in - 0.1, wall_in + 0.1), (0, P.BLOCK_Y[1]), (z0, z0 + P.JAW_FLOOR_T))
    jaw = soften(solid(jaw + both(side)), P.ROOT_R, lambda p: p.Y < P.BLOCK_Y[1] + 0.5).solids()[0]
    # the fork tail's own outline, open at the top
    y0, z_tail = P.FORK[6][0], P.FORK[6][1]
    cut = span((P.FORK_X0 - P.TOUCH, P.FORK_X1 + P.TOUCH), (y0 - P.TOUCH, P.JAW_FLOOR_Y), (z_tail - P.TOUCH, P.FAR))
    jaw = jaw - both(cut)
    jaw = jaw - span(P.SLOT_X, (-1, P.JAW_FRONT_T + 1), (P.SLOT_Z, P.FAR))
    return solid(jaw)


def _wedge(c):
    """Takes the outer top edge of the corner post down to the side wall."""
    import build123d as bd
    x, z, low = P.JAW_HALF, P.POST_Z, P.JAW_SIDE[-1][1]
    pts = [bd.Vector(x + 0.01, -1, low), bd.Vector(x + 0.01, -1, z + 0.01), bd.Vector(x - c, -1, z + 0.01)]
    return bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(pts, close=True)), bd.Vector(0, P.POST_Y + 2, 0))


def build_fork(side):
    pts = P.FORK
    f = slab_x(pts, P.FORK_X0, P.FORK_X1, 0.5, only=(2, 3, 4, 5, 6, 7))
    return solid(f if side > 0 else both(f).solids().sort_by(lambda s: s.center().X)[0])
