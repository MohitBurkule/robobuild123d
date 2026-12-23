"""The purple-blue tub and the orange top plate."""
import math

import build123d as bd

from . import params as P
from .shapes import box, ease, mirror_x, rod_x, rod_z, side


def outline(inset=0.0):
    """T-shaped plan: wide front bay, narrower rear bay with the wheels in the notches."""
    front = bd.Pos(0, (P.FRONT_Y + P.STEP_Y) / 2) * bd.Rectangle(2 * (P.HALF_W - inset), P.FRONT_Y - P.STEP_Y - 2 * inset)
    rear_y1 = P.STEP_Y + inset + P.WALL
    rear = bd.Pos(0, (rear_y1 + P.REAR_Y + inset) / 2) * bd.Rectangle(2 * (P.HALF_WR - inset), rear_y1 - P.REAR_Y - inset)
    s = front + rear
    narrow = [v for v in s.vertices() if abs(abs(v.X) - (P.HALF_WR - inset)) < P.SNUG]
    s = bd.fillet([v for v in s.vertices() if v not in narrow], P.CORNER_R - inset)
    s = bd.fillet([v for v in s.vertices() if v.Y < P.REAR_Y + inset + P.SNUG], P.REAR_CORNER_R - inset)
    inner = [v for v in s.vertices() if abs(abs(v.X) - (P.HALF_WR - inset)) < P.SNUG and abs(v.Y - P.STEP_Y - inset) < P.SNUG]
    return bd.fillet(inner, P.BLEND) if inner else s


def slab(sketch, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(sketch, z1 - z0)


def scoop(r, x0, x1):
    """The disc's swept volume with clearance, open to the front and up."""
    s = rod_x(x0, x1, P.AXIS_Y, P.AXIS_Z, r)
    return s


def feet():
    root = P.FRONT_Y - P.WALL
    pts = [(root, P.CLEAR_Z), (root, P.AXLE_Z - P.BLEND), (P.FRONT_Y, P.AXLE_Z - P.BLEND),
           (P.FOOT_TIP_Y, P.SKID_Z + P.TOE_T), (P.FOOT_TIP_Y, P.SKID_Z), (P.FOOT_TIP_Y - P.FOOT_W, P.SKID_Z), (P.FRONT_Y, P.CLEAR_Z)]
    f = side(pts, P.FOOT_X - P.FOOT_W / 2, P.FOOT_X + P.FOOT_W / 2)
    return f + mirror_x(f)


def guard():
    """U loop round the bottom of the disc."""
    root = P.FRONT_Y - P.WALL
    lip = P.GUARD_TIP_Y - P.FOOT_W / 2
    top = P.AXLE_Z - P.BLEND
    pts = [(root, P.CLEAR_Z), (root, top), (P.FRONT_Y, top), (P.GUARD_IN_Y, P.PAD_TOP + P.BLEND), (lip, P.PAD_TOP),
           (P.GUARD_TIP_Y, P.GUARD_Z + P.TOE_T), (P.GUARD_TIP_Y, P.GUARD_Z), (P.GUARD_IN_Y, P.GUARD_Z), (P.FRONT_Y, P.CLEAR_Z)]
    g = side(pts, P.GUARD_XL, P.GUARD_XR)
    return g - box(P.SLOT_XL, P.SLOT_XR, 0, P.GUARD_IN_Y, 0, P.TUB_TOP)


def boss_points():
    pts = [P.CORNER_SCREW, P.STEP_SCREW]
    pts += [(-x, y) for x, y in pts] + [P.REAR_SCREW, P.DECK_SCREW, (P.PILLAR_X, P.PILLAR_Y), (P.LUG_X, P.LUG_Y), *P.BLOCK_SCREWS]
    return pts


def bosses():
    return [rod_z(x, y, P.CLEAR_Z, P.TUB_TOP, P.BOSS_R) for x, y in boss_points()]


def motor_cradle():
    """Two cross ribs under the right motor, a stop behind it and a rib in front."""
    x0, x1 = P.MOTOR_X - P.MOTOR_REAR_X, P.HALF_WR - P.WALL
    y0, y1 = P.MOTOR_Y0 - P.WALL / 2, P.MOTOR_Y1
    ribs = [box(x, x + P.RIB, y0, y1, P.FLOOR_TOP - P.SNUG, P.PAD_TOP) for x in (P.MOTOR_X - P.MOTOR_W / 2, x1 - 3 * P.RIB)]
    ribs.append(box(x0 + 2 * P.RIB, x1 + P.SNUG, y1, y1 + P.RIB, P.FLOOR_TOP - P.SNUG, P.AXLE_Z + P.SNUG))
    stop_x = x0 - P.SNUG / 2
    for y in (y0, y1 - 2 * P.RIB):
        ribs.append(box(stop_x - P.RIB, stop_x, y, y + 2 * P.RIB + P.SNUG, P.FLOOR_TOP - P.SNUG, P.AXLE_Z + 2 * P.RIB))
    return ribs


def battery_cradle():
    x0, x1 = P.BAT_X - P.BAT_L / 2 - P.SNUG, P.HALF_W - P.WALL
    y0, y1 = P.BAT_Y - P.BAT_W / 2 - P.SNUG, P.BAT_Y + P.BAT_W / 2 + P.SNUG
    z = P.FLOOR_TOP - P.SNUG
    quarter = P.BAT_L / 4
    rows = (P.BAT_X - quarter, P.BAT_X + quarter)
    pads = [box(x, x + P.RIB, y0, y1, z, P.PAD_TOP) for x in rows]
    end = [box(x0 - P.RIB, x0, P.BAT_Y - quarter / 2, P.BAT_Y + quarter / 2, z, P.AXLE_Z)]
    rear = [box(x0 + quarter, P.HALF_WR - P.WALL, y0 - P.RIB, y0, z, P.AXLE_Z)]
    front = [box(x, x + P.RIB, y1, P.FRONT_Y - P.WALL / 2, z, P.AXLE_Z) for x in rows]
    return pads + end + rear + front


def switch_post():
    """Holds the switch up against the lid."""
    return box(P.SW_X - P.RIB, P.SW_X + P.RIB, P.SW_Y - P.SW_W / 2, P.SW_Y + P.SW_W / 2, P.FLOOR_TOP - P.SNUG, P.TUB_TOP - P.SW_H - P.SNUG / 2)


def tub():
    shell = slab(outline(), P.CLEAR_Z, P.TUB_TOP) - slab(outline(P.WALL), P.FLOOR_TOP, P.PLATE_TOP)
    room = slab(outline(P.WALL / 2), P.CLEAR_Z, P.TUB_TOP)
    half = motor_cradle()
    inner = half + [mirror_x(b) for b in half] + battery_cradle() + bosses() + [switch_post()]
    wall_r, wall_l = P.SLOT_XR + P.RIB, P.SLOT_XL - P.RIB
    cheeks = scoop(P.SCOOP_R + P.RIB, wall_l, wall_r) + box(wall_l, wall_r, P.AXIS_Y, P.FRONT_Y, P.CLEAR_Z, P.TUB_TOP)
    inner.append(cheeks)
    body = shell + [b & room for b in inner] + feet() + guard()
    front = box(P.SLOT_XL, P.SLOT_XR, P.AXIS_Y, P.FRONT_Y, 0, P.PLATE_TOP)        # open below too: the photos show daylight there
    body = body - scoop(P.SCOOP_R, P.SLOT_XL, P.SLOT_XR) - front
    body = ease(body, (P.BLEND + P.SNUG, P.BLEND), keep=lambda p: pocket(p) or not loaded(p))
    slot = shaft_slot()
    return body - slot - mirror_x(slot)


def shaft_slot():
    """U slot in the side wall: the gearmotor drops in from above with its shaft on."""
    x0, x1, r = P.HALF_WR - 2 * P.WALL, P.HALF_WR + P.WALL, P.SHAFT_HOLE_R
    return rod_x(x0, x1, P.WHEEL_Y, P.AXLE_Z, r) + box(x0, x1, P.WHEEL_Y - r, P.WHEEL_Y + r, P.AXLE_Z, P.PLATE_TOP)


def loaded(p):
    """Corners a screw or the lid pulls on, and the roots of the skids and the guard."""
    near_screw = min(math.hypot(p.X - x, p.Y - y) for x, y in boss_points()) < 3 * P.BOSS_R
    return near_screw or p.Z > P.TUB_TOP - 2 * P.BOSS_R or p.Y > P.FRONT_Y - P.SNUG


def pocket(p):
    """Corners that stay square: the pockets a gearmotor or the battery drops into."""
    motor = P.MOTOR_Y0 - P.RIB < p.Y < P.MOTOR_Y1 + P.SNUG and p.Z > P.PAD_TOP - P.RIB
    battery = p.X > P.BAT_X - P.BAT_L / 2 - P.RIB and abs(p.Y - P.BAT_Y) < P.BAT_W / 2 + P.SNUG and p.Z > P.PAD_TOP - P.RIB
    return motor or battery


def top_plate():
    p = slab(outline(), P.TUB_TOP, P.PLATE_TOP)
    p = p - box(P.SLOT_XL, P.SLOT_XR, P.SLOT_Y, P.FRONT_Y + P.BLEND, P.CLEAR_Z, P.AXIS_Z)
    hole = bd.Rectangle(P.SW_L + 2 * P.SNUG, P.SW_W + 2 * P.SNUG)
    window = hole - bd.Rectangle(P.SW_L + 2, P.SW_TAB_W) + bd.Rectangle(P.SW_L - 2 * P.SW_TAB_L, P.SW_W)
    p = p - bd.Pos(P.SW_X, P.SW_Y, P.PLATE_TOP) * bd.extrude(window, P.PLATE_T, both=True)
    grow = 2 * (P.SNUG + P.RIB)
    frame = bd.Rectangle(P.SW_L + grow, P.SW_W + grow) - hole
    p = p + bd.Pos(P.SW_X, P.SW_Y, P.TUB_TOP - P.SW_FRAME_H) * bd.extrude(frame, P.SW_FRAME_H + P.PLATE_T / 2)
    p = ease(p, (P.BLEND + P.SNUG, P.BLEND), keep=lambda q: q.Z < P.TUB_TOP - P.SNUG)
    return p - rod_z(P.WM_BASE_X + 1, P.AXIS_Y, P.TUB_TOP - 1, P.PLATE_TOP + 1, P.LEAD_HOLE_R)
