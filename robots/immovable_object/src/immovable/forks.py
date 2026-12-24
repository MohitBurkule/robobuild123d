"""Barbed steel fork plate and the pin through its tail."""

import build123d as bd

from robot.shapes import one as solid, rod_x

from . import params as P


def build_fork():
    """One laser profile: floor blade with a barb, bar, and a taller tail with the rod hole."""
    outline = bd.Polyline(
        (P.TIP_Y, P.FORK_Z0),
        (P.TIP_Y, P.FORK_Z0 + P.TIP_H),
        (P.BARB_Y, P.BARB_Z),
        (P.BARB_Y, P.BAR_Z1),
        (P.TAIL_Y1, P.BAR_Z1),
        (P.TAIL_Y1, P.TAIL_Z1),
        (P.TAIL_Y0, P.TAIL_Z1),
        (P.TAIL_Y0, P.TAIL_Z0),
        (P.BLADE_REAR_Y, P.TAIL_Z0),
        (P.BARB_Y, P.FORK_Z0),
        close=True,
    )
    sk = bd.make_face(outline)
    corners = [v for v in sk.vertices() if abs(v.Y - P.BAR_Z1) < P.SLIP]  # the two inside corners
    sk = bd.fillet(corners, P.NOTCH_R)
    sk -= bd.Pos(P.ROD_Y, P.ROD_Z) * bd.Circle(P.ROD_D / 2 + P.SLIP / 2)
    return solid(bd.extrude(yz_face_from(sk), P.FORK_T / 2, both=True))


def yz_face_from(sk):
    return bd.Plane.YZ * sk


def build_pin():
    return solid(rod_x(P.ROD_D / 2, -P.ROD_HX + P.SLIP / 2, P.ROD_HX - P.SLIP / 2, P.ROD_Y, P.ROD_Z))
