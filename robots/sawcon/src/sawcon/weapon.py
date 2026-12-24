"""Swinging arm with its gear, servo pinion, pivot stud, loop blade, blade washer and blade lock."""

from __future__ import annotations

import math

import build123d as bd

from robot.cad.gears import spur
from robot.cad.rounding import at_mid, blend

from . import params as P
from .shapes import rod_x, slab_x, solid, span


def gear_x(teeth, x0, x1, y, z, toward_deg, gap):
    """Spur gear about a +x axis at (y, z) with a tooth (or a gap) facing `toward_deg` in the y-z plane."""
    g = spur(P.GEAR_M, teeth, x1 - x0, gap=gap)
    at = bd.Plane(origin=((x0 + x1) / 2, y, z), x_dir=(0, math.cos(math.radians(toward_deg)), math.sin(math.radians(toward_deg))),
                  z_dir=(1, 0, 0))
    return at.location * g


def _mesh_deg():
    """Direction from the arm pivot to the pinion."""
    return math.degrees(math.atan2(P.SERVO_Z - P.PIVOT_Z, P.PINION_Y - P.PIVOT_Y))


def _lead_channel():
    """Open channel in the arm's inner face from its window into the motor cup, for the motor leads."""
    width, (y0, z0), (y1, z1) = P.ARM_LEAD
    n = math.hypot(y1 - y0, z1 - z0)
    u, v = (y1 - y0) / n * width / 2, (z1 - z0) / n * width / 2
    return slab_x([(y0 - v, z0 + u), (y0 + v, z0 - u), (y1 + v, z1 - u), (y1 - v, z1 + u)], P.ARM_X[0] - 1, P.ARM_X[1] - P.ARM_WEB)


def build_arm():
    x0, x1 = P.ARM_X
    py, pz, hy, hz = P.PIVOT_Y, P.PIVOT_Z, P.HUB_Y, P.HUB_Z
    root = P.GEAR_M * P.ARM_TEETH / 2 - 1.25 * P.GEAR_M
    beam = slab_x(P.ARM_TOP + [(py, pz + root), (py, pz), (py - root / 2, pz - root / 2)] + P.ARM_BOTTOM, x0, x1)
    arm = beam + rod_x(P.HEAD_R, x0, P.HEAD_X1, hy, hz)
    arm = blend(arm, 3.0, at_mid(lambda c: math.hypot(c.Y - hy, c.Z - hz) < P.HEAD_R + 1 and c.X < x1))
    window = slab_x(P.ARM_WINDOW, x0 - 1, x1 - P.ARM_WEB, fillet=P.ROOT_R)
    arm = arm - window - _lead_channel() - rod_x(P.CUP_R, x0 - 1, P.HEAD_X1 - P.CUP_FLOOR, hy, hz)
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


def blade_plan():
    """Blade outline round the spin axis: the photo's loop with a tab from its front rim to the hub.

    The tab's half-width and direction are solved so the mass centre lands on the spin axis."""
    from scipy.optimize import least_squares
    from shapely.geometry import LineString, Point, Polygon, box

    pts = [(a + P.BLADE_SHIFT[0], b + P.BLADE_SHIFT[1]) for a, b in P.BLADE_OUT]
    raw = Polygon(pts)
    out = raw.buffer(-P.BLADE_ROUND).buffer(2 * P.BLADE_ROUND).buffer(-P.BLADE_ROUND) | (raw & Point(pts[P.BLADE_TOOTH]).buffer(P.BLADE_RIM))
    rear = box(-P.FAR, -P.FAR, P.BLADE_REAR_Y, P.FAR)
    window = out.buffer(-P.BLADE_RIM) | (out.buffer(-P.BLADE_RIM_REAR) & rear)
    window = window.buffer(P.BLADE_BLEND).buffer(-P.BLADE_BLEND)      # smooths the step between the two rim widths

    def plan(v):
        half, ang = v
        tab = LineString([(0, 0), (P.FAR * math.cos(ang), P.FAR * math.sin(ang))]).buffer(half)
        return out - (window - tab).buffer(-P.BLADE_BLEND).buffer(P.BLADE_BLEND)

    def off(v):
        c = plan(v).centroid
        return c.x, c.y
    fit = least_squares(off, P.BLADE_TAB_GUESS, bounds=P.BLADE_TAB_RANGE, diff_step=1e-3)
    if math.hypot(*fit.fun) > P.BLADE_BALANCE:
        raise ValueError(f"blade does not balance: mass centre {math.hypot(*fit.fun):.3f} mm off the axis")
    return plan(fit.x), fit.x


def lock_finger():
    """(y, z) from the spin axis of the lock's finger, moved from its rough place until it just clears the blade."""
    from shapely.geometry import Point
    from shapely.ops import nearest_points

    rough = Point(P.LOCK_FINGER)
    edge, _ = nearest_points(blade_plan()[0], rough)
    k = (P.LOCK_R + P.FIT) / edge.distance(rough)
    return edge.x + (rough.x - edge.x) * k, edge.y + (rough.y - edge.y) * k


def build_blade():
    """3 mm steel plate; built with its origin on the spin axis, then moved there."""
    shape, _ = blade_plan()
    shape = shape.simplify(P.BLADE_TOL)

    def face(ring):
        return bd.Face(bd.Wire.make_polygon([bd.Vector(0, a, b) for a, b in list(ring.coords)[:-1]], close=True))
    body = bd.Solid.extrude(face(shape.exterior), bd.Vector(P.BLADE_T, 0, 0))
    for window in shape.interiors:
        body = body - bd.Solid.extrude(face(window), bd.Vector(P.BLADE_T, 0, 0))
    return solid(body - rod_x(P.WM_SHAFT_R, -1, P.BLADE_T + 1, 0, 0)).moved(bd.Location((P.BLADE_X0, P.HUB_Y, P.HUB_Z)))


def build_cap():
    x1 = P.BLADE_X0
    return solid(rod_x(P.CAP_R, x1 - P.CAP_T, x1, P.HUB_Y, P.HUB_Z) - rod_x(P.WM_SHAFT_R, -P.FAR, 0, P.HUB_Y, P.HUB_Z))


def build_lock():
    """Post through the arm, link outside the blade, finger back through the blade's window."""
    (py, pz), (fy, fz) = [(P.HUB_Y + a, P.HUB_Z + b) for a, b in (P.LOCK_POST, lock_finger())]
    link1 = P.BLADE_X0 - P.LOCK_GAP
    link0, w = link1 - P.LOCK_T, P.LOCK_LINK_HALF
    n = math.hypot(fy - py, fz - pz)
    u, v = (fy - py) / n * w, (fz - pz) / n * w
    bar = slab_x([(py - v, pz + u), (py + v, pz - u), (fy + v, fz - u), (fy - v, fz + u)], link0, link1)
    out = bar + rod_x(w, link0, link1, py, pz) + rod_x(w, link0, link1, fy, fz)
    out = out + rod_x(P.LOCK_R, link0, P.ARM_X[1] + P.LOCK_OUT, py, pz) + rod_x(P.LOCK_R, link0, P.BLADE_X1 + P.LOCK_OUT, fy, fz)
    return solid(out)
