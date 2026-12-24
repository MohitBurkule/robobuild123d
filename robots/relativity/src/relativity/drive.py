"""Shuffle drive: three printed eccentrics per side stacked on the N10's D-shaft, a foot on each, a screw as their guide."""
import math

import build123d as bd

from . import params as P
from .shapes import box, mirrored, rod_x, soften


def eccentric(i, side):
    """Disc under foot i, world frame: D-bore on the gearmotor shaft."""
    dy, dz, _ = P.foot_pose(i)
    x0 = P.CAM_X0 + i * P.FOOT_PITCH
    x1 = x0 + P.FOOT_PITCH
    r = P.SHAFT_D_R
    disc = rod_x(P.CAM_R, x0, x1, P.CAM_Y + dy, P.CAM_Z + dz)
    d_bore = rod_x(r, x0, x1, P.CAM_Y, P.CAM_Z)
    d_bore &= box(x0, x1, P.CAM_Y - r, P.CAM_Y + r, P.CAM_Z - r, P.CAM_Z + P.SHAFT_FLAT)
    disc -= d_bore
    return disc if side > 0 else mirrored(disc)


def foot():
    """One foot in its own frame: ring centre at the origin, plate from x = 0 to FOOT_T, sole rolling about the guide."""
    t = P.FOOT_T
    plane = bd.Plane.YZ
    centre = bd.Pos(0, -P.GUIDE_DROP)
    half = P.LEG_W / 2
    a = math.radians(P.SOLE_HALF_DEG)
    heel = (P.SOLE_R * math.sin(a), -P.GUIDE_DROP - P.SOLE_R * math.cos(a))
    toe_rise = 4.0
    sole = bd.make_face(bd.ThreePointArc((-heel[0], heel[1]), (0, -P.GUIDE_DROP - P.SOLE_R), heel)
                        + bd.Polyline(heel, (heel[0], heel[1] + toe_rise / 2), (half, heel[1] + 2 * toe_rise),
                                      (-half, heel[1] + 2 * toe_rise), (-heel[0], heel[1] + toe_rise / 2),
                                      (-heel[0], heel[1])))
    leg = bd.Pos(0, heel[1] / 2) * bd.Rectangle(P.LEG_W, -heel[1])
    sk = bd.Circle(P.RING_R) + leg + sole
    sk -= bd.Circle(P.CAM_R + P.RING_CLR)
    sk -= centre * bd.Rot(0, 0, 90) * bd.SlotCenterToCenter(2 * (P.ECC + P.RING_CLR), P.SLOT_W)
    return soften(bd.extrude(plane * sk, t))
