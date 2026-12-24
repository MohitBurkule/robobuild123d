"""The two printed forks and the steel tines in them. Drawn round the fork's own centre line; `side` places them."""
import build123d as bd

from . import params as P
from .shapes import FAR, area, box, ease, in_yz, poly, prism_x, rod_x, rod_y

FIT = 0.1
PEG_R, PEG_L = 1.5, 0.8


def tine_plan(grow=0.0):
    s = poly(*P.TINE)
    return bd.offset(s, grow, kind=bd.Kind.INTERSECTION) if grow else s


def fork(side):
    """Ramp with a slot for the tine, and a flange towards the middle of the robot. The tine sits off centre on the same
    side in both forks, as in the photo, so only the outside is mirrored."""
    w, y0 = P.FORK_W / 2, P.HALF_D
    y1 = y0 + P.FLANGE_T
    ramp = prism_x([(y0, P.FORK_BOT), (y0, P.FORK_TOP), (y1, P.FORK_TOP), (P.FORK_TIP_Y, P.FORK_TIP_TOP),
                    (P.FORK_TIP_Y - 1, P.FORK_TIP_BOT), (P.FORK_TIP_Y - 2 * P.POST, P.FORK_BOT)], -w, w)
    flange = box(-w - P.FLANGE_W, P.WALL - w, y0, y1, *P.FLANGE_Z)
    f = ease(ramp + flange, (P.BLEND, P.BLEND / 2)) + [rod_y(PEG_R, y0 - PEG_L, y0 + P.WALL, x, z) for x, z in PEGS]
    f = bd.mirror(f, bd.Plane.YZ) if side == "l" else f
    t = P.TINE_T / 2 + FIT
    x0, x1 = P.TINE_U - t, P.TINE_U + t
    root = tine_plan(FIT) + area(P.TINE[0][0] - FIT, FAR, -1, P.TINE[0][1])                 # open below, so the tine goes in from there
    return f - in_yz(area(P.TINE_SLOT_Y, FAR, P.FORK_BOT, FAR), x0, x1) - in_yz(root, x0, x1)


PEGS = ((P.FORK_W / 4, P.FORK_BOT + 2 * P.POST), (-P.FORK_W / 4, P.FORK_TOP - 1.5 * P.POST))


def tine():
    return in_yz(tine_plan(), P.TINE_U - P.TINE_T / 2, P.TINE_U + P.TINE_T / 2)


def at(side, shape):
    return bd.Pos(P.FORK_X[side], 0, 0) * shape


def peg_holes(side):
    k = -1 if side == "l" else 1
    return [rod_y(PEG_R + FIT, P.IN_Y - 1, P.HALF_D + 1, P.FORK_X[side] + k * x, z) for x, z in PEGS]
