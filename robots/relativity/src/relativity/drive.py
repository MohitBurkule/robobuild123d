"""Shuffle drive: one printed camshaft per side on the N10's D-shaft, three feet per camshaft, a screw as their guide."""
import math

import build123d as bd

from . import params as P
from .shapes import box, cyl_x, mirrored


def camshaft(side):
    """Camshaft in world coordinates, built on the right with the bank's own phases, mirrored for the left bank."""
    s = cyl_x(P.FLANGE_R, P.CAM_Y, P.CAM_Z, P.FLANGE_X0, P.FLANGE_X0 + P.FLANGE_T)
    s += cyl_x(P.CAM_R - P.ECC, P.CAM_Y, P.CAM_Z, P.FLANGE_X0, P.CAM_X1)
    for i in range(P.FOOT_N):
        dy, dz, _ = P.foot_pose(i, side)
        x0 = P.FOOT_X0 + i * P.FOOT_PITCH - P.FOOT_GAP / 2
        s += cyl_x(P.CAM_R, P.CAM_Y + dy, P.CAM_Z + dz, x0, x0 + P.FOOT_PITCH)
    shaft_r = 1.5
    d_bore = cyl_x(shaft_r, P.CAM_Y, P.CAM_Z, P.FLANGE_X0, P.MOTOR_SHAFT_END + 0.1)
    d_bore &= box(P.FLANGE_X0, P.CAM_X1, P.CAM_Y - shaft_r, P.CAM_Y + shaft_r, P.CAM_Z - shaft_r, P.CAM_Z + 1.0)
    axle = cyl_x(shaft_r + 0.15, P.CAM_Y, P.CAM_Z, P.MOTOR_SHAFT_END + 0.7, P.CAM_X1)
    s = s - d_bore - axle
    return s if side > 0 else mirrored(s)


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
    return bd.extrude(plane * sk, t)
