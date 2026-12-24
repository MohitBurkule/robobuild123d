"""Geared arm, pinion and axle."""
import math

import build123d as bd

from robot.cad.parts_lib import hull_yz, one, polar_at, rod_x
from robot.cad.rounding import closed_mesh, ease_many
from robot.cad.servo_lifter import FAR

from . import params as P
from .planes import C


def toothed(teeth, shift, phase):
    """Involute gear in the YZ plane, centred on the origin, GEAR_W thick round GEAR_X; `phase` is the angle of one tooth."""
    m, pa = P.MODULE, math.radians(P.PRESSURE)
    pitch = m * teeth / 2
    base, tip, root = pitch * math.cos(pa), pitch + m * (P.ADDENDUM + shift), pitch - m * (1.2 - shift)
    half = (math.pi / 2 + 2 * shift * math.tan(pa) - P.BACKLASH / m) / teeth + math.tan(pa) - pa
    start = max(base, root + P.PRESS)
    flank = []
    for k in range(5):
        r = start + (tip - start) * k / 4
        a = math.acos(min(1.0, base / r))
        flank.append((r, half - math.tan(a) + a))
    pts = []
    for k in range(teeth):
        mid = math.radians(phase) + 2 * math.pi * k / teeth
        for r, a in [(root, -flank[0][1]), *((r, -a) for r, a in flank), *reversed(flank), (root, flank[0][1])]:
            pts.append((r * math.cos(mid + a), r * math.sin(mid + a)))
    x0 = P.GEAR_X - P.GEAR_W / 2
    return bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), P.GEAR_W)


def mesh_line():
    """Direction from the gear to the pinion, degrees."""
    return math.degrees(math.atan2(P.PINION_Z - P.AXLE_Z, P.PINION_Y - P.AXLE_Y))


def arm():
    """White arm in one print with its gear; the T head strikes in front of the plough."""
    y, z = P.AXLE_Y, P.AXLE_Z
    x0, x1 = P.GEAR_X - P.GEAR_W / 2, P.GEAR_X + P.GEAR_W / 2
    gear = bd.Pos(0, y, z) * toothed(P.TEETH_GEAR, -P.SHIFT, mesh_line())
    (r0, r1), (half, thick) = P.ARM_W, P.HEAD
    root, elbow = (polar_at(y, z, d, P.REST) for d in (P.GEAR_R - 2 * r0, P.ELBOW))
    tip = polar_at(*elbow, P.BAR_L, P.BEND)
    bar = hull_yz([(*root, r0), (*elbow, r0)], x0, x1) + hull_yz([(*elbow, r0), (*tip, r1)], x0, x1) + rod_x(thick, P.GEAR_X - half, P.GEAR_X + half, *tip)
    body = ease_many(one(bar + gear), (P.BLEND, C.blend_min), pick=lambda e: (e @ 0.5 - bd.Vector(P.GEAR_X, y, z)).length > P.GEAR_R + 2, checks=(closed_mesh(),))
    return one(body - rod_x(P.AXLE_D / 2 + P.PLAY, -FAR, FAR, y, z))


def pinion():
    """Pinion on the servo's splined hub."""
    gap = mesh_line() + 180 + 180 / P.TEETH_PINION
    return one(bd.Pos(0, P.PINION_Y, P.PINION_Z) * toothed(P.TEETH_PINION, P.SHIFT, gap))


def axle():
    reach = P.GEAR_W / 2 + P.SIDE_GAP + P.CHEEK_T
    return rod_x(P.AXLE_D / 2, P.GEAR_X - reach, P.GEAR_X + reach, P.AXLE_Y, P.AXLE_Z)
