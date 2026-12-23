"""Swinging arm with its gear, servo pinion, pivot stud, loop blade, blade washer and blade lock."""

from __future__ import annotations

import math

import build123d as bd

from robot.cad.gears import spur

from . import params as P
from .shapes import blend, rod_x, slab_x, solid, span


def gear_x(teeth, x0, x1, y, z, toward_deg, gap):
    """Spur gear about a +x axis at (y, z) with a tooth (or a gap) facing `toward_deg` in the y-z plane."""
    g = spur(P.GEAR_M, teeth, x1 - x0, gap=gap)
    at = bd.Plane(origin=((x0 + x1) / 2, y, z), x_dir=(0, math.cos(math.radians(toward_deg)), math.sin(math.radians(toward_deg))),
                  z_dir=(1, 0, 0))
    return at.location * g


def _mesh_deg():
    """Direction from the arm pivot to the pinion."""
    return math.degrees(math.atan2(P.SERVO_Z - P.PIVOT_Z, P.PINION_Y - P.PIVOT_Y))


def build_arm():
    x0, x1 = P.ARM_X
    py, pz, hy, hz = P.PIVOT_Y, P.PIVOT_Z, P.HUB_Y, P.HUB_Z
    root = P.GEAR_M * P.ARM_TEETH / 2 - 1.25 * P.GEAR_M
    beam = slab_x(P.ARM_TOP + [(py, pz + root)] + [(py, pz - root)] + P.ARM_BOTTOM, x0, x1)
    arm = beam + rod_x(P.HEAD_R, x0, P.HEAD_X1, hy, hz)
    arm = blend(arm, 3.0, lambda c: math.hypot(c.Y - hy, c.Z - hz) < P.HEAD_R + 1 and c.X < x1)
    window = slab_x(P.ARM_WINDOW, x0 - 1, x1 - P.ARM_WEB, fillet=P.ROOT_R)
    arm = arm - window - rod_x(P.CUP_R, x0 - 1, P.HEAD_X1 - P.CUP_FLOOR, hy, hz)
    arm = arm + solid(gear_x(P.ARM_TEETH, x0, x1, py, pz, _mesh_deg(), False)) + rod_x(P.SPOOL_R, P.SPOOL_X0, x0, py, pz)
    arm = arm - rod_x(P.PIN_R + P.RUN, -P.FAR, P.FAR, py, pz) - rod_x(P.WM_SHAFT_R, 0, P.FAR, hy, hz)
    ly, lz = P.LOCK_POST
    return solid(arm - rod_x(P.LOCK_R + P.FIT, x0 - 1, P.FAR, hy + ly, hz + lz))


def build_pinion():
    y, z = P.PINION_Y, P.SERVO_Z
    x0, x1 = P.PINION_X
    g = gear_x(P.PINION_TEETH, x0, P.PINION_TOOTH_X1, y, z, _mesh_deg() + 180, True)
    return solid(g + rod_x(P.PINION_NECK_R, P.PINION_TOOTH_X1, x1, y, z))


def build_stud():
    return rod_x(P.PIN_R, -P.PIN_END, P.PIN_END, P.PIVOT_Y, P.PIVOT_Z)


def build_blade():
    """Loop of 3 mm steel; built with its origin on the spin axis."""
    from shapely.geometry import LineString, Point, Polygon

    out = Polygon(P.BLADE_OUT).buffer(-P.BLADE_ROUND).buffer(P.BLADE_ROUND)
    tooth = Polygon(P.BLADE_OUT) & Point(P.BLADE_OUT[12]).buffer(P.BLADE_RIM)
    ring = (out | tooth) - out.buffer(-P.BLADE_RIM)
    tab = LineString([(0, 0), P.BLADE_TAB]).buffer(P.CAP_R) & out
    shape = (ring | tab).buffer(P.BLADE_BLEND).buffer(-2 * P.BLADE_BLEND + P.BLADE_BLEND) | tooth
    shape = shape.simplify(P.SEAT_GAP)

    def face(ring_):
        return bd.Face(bd.Wire.make_polygon([bd.Vector(0, a, b) for a, b in list(ring_.coords)[:-1]], close=True))
    body = bd.Solid.extrude(face(shape.exterior), bd.Vector(P.BLADE_T, 0, 0))
    for hole in shape.interiors:
        body = body - bd.Solid.extrude(face(hole), bd.Vector(P.BLADE_T, 0, 0))
    return solid(body - rod_x(P.WM_SHAFT_R, -1, P.BLADE_T + 1, 0, 0)).moved(bd.Location((P.BLADE_X0, P.HUB_Y, P.HUB_Z)))


def build_cap():
    x1 = P.BLADE_X0
    return solid(rod_x(P.CAP_R, x1 - P.CAP_T, x1, P.HUB_Y, P.HUB_Z) - rod_x(P.WM_SHAFT_R, -P.FAR, 0, P.HUB_Y, P.HUB_Z))


def build_lock():
    """Post through the arm, link outside the blade, finger back through the blade's window."""
    (py, pz), (fy, fz) = [(P.HUB_Y + a, P.HUB_Z + b) for a, b in (P.LOCK_POST, P.LOCK_FINGER)]
    link1 = P.BLADE_X0 - P.LOCK_GAP
    link0, w = link1 - P.LOCK_T, P.LOCK_LINK_HALF
    n = math.hypot(fy - py, fz - pz)
    u, v = (fy - py) / n * w, (fz - pz) / n * w
    bar = slab_x([(py - v, pz + u), (py + v, pz - u), (fy + v, fz - u), (fy - v, fz + u)], link0, link1)
    out = bar + rod_x(w, link0, link1, py, pz) + rod_x(w, link0, link1, fy, fz)
    out = out + rod_x(P.LOCK_R, link0, P.ARM_X[1] + P.LOCK_OUT, py, pz) + rod_x(P.LOCK_R, link0, P.BLADE_X1 + P.LOCK_OUT, fy, fz)
    return solid(out)
