"""Foam between the receiver board and the battery."""
from . import params as P
from .shapes import box

HALF_X, Y0, Y1 = 8.0, P.BAT_Y - 7.0, P.BAT_Y + 7.0


def block():
    z = P.BOARD_Z0 + P.BOARD[2]
    return box(-HALF_X, HALF_X, Y0, Y1, z, z + P.FOAM_T)
