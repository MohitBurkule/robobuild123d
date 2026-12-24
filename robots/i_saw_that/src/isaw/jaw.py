"""The black printed jaw and its two barbed steel forks."""

from __future__ import annotations

import build123d as bd

from robot.cad.rounding import at_mid, soften

from . import params as P
from .shapes import both, mirrored, slab_x, slot_y, solid, span

VALLEYS = [i for i, p in enumerate(P.JAW_SIDE[:-1]) if i > 0 and P.JAW_SIDE[i - 1][1] > p[1] < P.JAW_SIDE[i + 1][1] and p[0] < P.JAW_SIDE[4][0]]


def _chamfer():
    """Takes the outer top edge of the corner post down to the side wall."""
    x, z, e = P.JAW_HALF, P.POST_Z, P.EMBED
    low = P.JAW_SIDE[-1][1]
    pts = [bd.Vector(x + e, -e, low), bd.Vector(x + e, -e, z + e), bd.Vector(x - P.POST_CHAMFER, -e, z + e), bd.Vector(x - P.POST_CHAMFER, -e, z), bd.Vector(x, -e, low)]
    return bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(pts, close=True)), bd.Vector(0, P.POST_Y + P.OVER, 0))


def _half():
    """Right half, up to x = 0."""
    z0, e = P.FOOT_Z, P.EMBED
    wall_in = P.JAW_HALF - P.JAW_T
    side = slab_x(P.JAW_SIDE, wall_in, P.JAW_HALF, P.VALLEY_R, only=VALLEYS)
    post = [(0, z0), (P.POST_Y, z0), (P.POST_Y, P.JAW_SIDE[-2][1]), (P.JAW_FRONT_T, P.POST_Z), (0, P.POST_Z)]
    side = side + (slab_x(post, P.POST_X, P.JAW_HALF) - _chamfer())
    side = side + span((P.BLOCK_X0, wall_in + e), P.BLOCK_Y, (z0, P.BLOCK_Z))            # holds the fork tail
    floor = (z0, z0 + P.JAW_FLOOR_T)
    half = side + span((0, wall_in + e), (0, P.JAW_FRONT_T), (z0, P.POST_Z))
    half = half + span((0, P.JAW_FLOOR_X), (0, P.JAW_FLOOR_Y), floor) + span((0, wall_in + e), (0, P.BLOCK_Y[1]), floor)
    return soften(solid(half), P.ROOT_R, at_mid(lambda p: p.Y < P.BLOCK_Y[1] + P.OVER), passes=3).solids()[0]


def build_jaw():
    jaw = both(_half())
    # slot for the fork tail, open at the top and to the front
    y0, z_tail = P.FORK[-3]
    cut = span((P.FORK_X0 - P.TOUCH, P.FORK_X1 + P.TOUCH), (y0 - P.TOUCH, P.JAW_FLOOR_Y), (z_tail - P.TOUCH, P.FAR))
    jaw = jaw - both(cut)
    return solid(jaw - slot_y(P.SLOT_X, (-P.OVER, P.JAW_FRONT_T + P.ROOT_R), P.SLOT_Z, P.FAR, P.ROOT_R))


def build_fork(side):
    f = slab_x(P.FORK, P.FORK_X0, P.FORK_X1, P.FORK_CORNER_R, only=[i for i in range(len(P.FORK)) if i not in P.FORK_TIPS])
    tips = [e for e in f.edges().filter_by(bd.Axis.X) if any((e.center() - bd.Vector(e.center().X, *P.FORK[i])).length < P.TOUCH for i in P.FORK_TIPS)]
    return mirrored(solid(f.fillet(P.FORK_TIP_R, tips)), side)
