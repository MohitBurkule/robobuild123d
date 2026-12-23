"""The purple-blue tub and the orange top plate."""
import build123d as bd

from . import params as P
from .shapes import box, mirror_x, rod_x, rod_z, side


def outline(inset=0.0):
    """T-shaped plan: wide front bay, narrower rear bay with the wheels in the notches."""
    front = bd.Pos(0, (P.FRONT_Y + P.STEP_Y) / 2) * bd.Rectangle(2 * (P.HALF_W - inset), P.FRONT_Y - P.STEP_Y - 2 * inset)
    rear_y1 = P.STEP_Y + inset + P.WALL
    rear = bd.Pos(0, (rear_y1 + P.REAR_Y + inset) / 2) * bd.Rectangle(2 * (P.HALF_WR - inset), rear_y1 - P.REAR_Y - inset)
    s = front + rear
    r = P.CORNER_R - inset
    inner = [v for v in s.vertices() if abs(abs(v.X) - (P.HALF_WR - inset)) < P.SNUG and v.Y > P.REAR_Y + P.WALL + inset]
    outer = [v for v in s.vertices() if v not in inner]
    s = bd.fillet(outer, r)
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
           (P.FOOT_TIP_Y - P.BLEND, P.CLEAR_Z), (P.FOOT_TIP_Y, P.SKID_Z), (P.FOOT_TIP_Y - P.FOOT_W, P.SKID_Z)]
    f = side(pts, P.FOOT_X - P.FOOT_W / 2, P.FOOT_X + P.FOOT_W / 2)
    return f + mirror_x(f)


def guard():
    """U loop round the bottom of the disc."""
    root = P.FRONT_Y - P.WALL
    lip = P.GUARD_TIP_Y - P.FOOT_W / 2
    top = P.AXLE_Z - P.BLEND
    pts = [(root, P.CLEAR_Z), (root, top), (P.FRONT_Y, top), (P.GUARD_IN_Y, P.PAD_TOP + P.BLEND), (lip, P.PAD_TOP),
           (P.GUARD_TIP_Y, P.GUARD_Z), (P.GUARD_IN_Y, P.GUARD_Z)]
    g = side(pts, P.GUARD_XL, P.GUARD_XR)
    return g - box(P.SLOT_XL, P.SLOT_XR, 0, P.GUARD_IN_Y, 0, P.TUB_TOP)


def bosses():
    pts = [P.CORNER_SCREW, P.STEP_SCREW]
    pts += [(-x, y) for x, y in pts] + [P.REAR_SCREW, P.DECK_SCREW, (P.PILLAR_X, P.PILLAR_Y), *P.BLOCK_SCREWS]
    out = [rod_z(x, y, P.CLEAR_Z, P.TUB_TOP, P.BOSS_R) for x, y in pts]
    r = P.BOSS_R
    out.append(box(P.SKIRT_SCREW_X - r, P.SKIRT_SCREW_X + r, P.FRONT_Y - 3 * r, P.FRONT_Y - P.WALL / 2, P.CLEAR_Z, P.TUB_TOP))
    return out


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
    pads = [box(x, x + P.RIB, y0, y1, z, P.PAD_TOP) for x in (P.BAT_X - P.BAT_L / 4, P.BAT_X + P.BAT_L / 4)]
    end = [box(x0 - P.RIB, x0, y0 + P.BAT_W / 4, y1 - P.BAT_W / 4, z, P.AXLE_Z)]
    rear = [box(x0 + P.BAT_L / 4, P.HALF_WR - P.WALL, y0 - P.RIB, y0, z, P.AXLE_Z)]
    # one rib splits the bay: battery behind it, weapon ESC in front
    split = [box(x0 + P.BAT_L / 4, x1 - P.BAT_L / 4, y1, P.ESC_Y - P.ESC_T / 2 - P.SNUG, z, P.AXLE_Z)]
    return pads + end + rear + split


def esc_cradle():
    """The weapon ESC stands on edge against the front wall."""
    y0, y1 = P.ESC_Y - P.ESC_T / 2 - P.SNUG, P.FRONT_Y - P.WALL / 2
    z = P.FLOOR_TOP - P.SNUG
    out = [box(x - P.RIB, x + P.RIB, y0 - P.SNUG, y1, z, P.ESC_PAD) for x in (P.ESC_X - P.ESC_L / 4, P.ESC_X + P.ESC_L / 4)]
    x = P.ESC_X + P.ESC_L / 2 + P.SNUG
    return out + [box(x, x + P.RIB, y1 - P.RIB - P.WALL, y1, z, P.AXLE_Z)]


def switch_post():
    """Holds the switch up against the lid."""
    return box(P.SW_X - P.RIB, P.SW_X + P.RIB, P.SW_Y - P.SW_W / 2, P.SW_Y + P.SW_W / 2, P.FLOOR_TOP - P.SNUG, P.TUB_TOP - P.SW_H - P.SNUG / 2)


def tub():
    shell = slab(outline(), P.CLEAR_Z, P.TUB_TOP) - slab(outline(P.WALL), P.FLOOR_TOP, P.PLATE_TOP)
    room = slab(outline(P.WALL / 2), P.CLEAR_Z, P.TUB_TOP)
    half = motor_cradle()
    inner = half + [mirror_x(b) for b in half] + battery_cradle() + esc_cradle() + bosses() + [switch_post()]
    wall_r, wall_l = P.SLOT_XR + P.RIB, P.SLOT_XL - P.RIB
    cheeks = scoop(P.SCOOP_R + P.RIB, wall_l, wall_r) + box(wall_l, wall_r, P.AXIS_Y, P.FRONT_Y, P.CLEAR_Z, P.TUB_TOP)
    inner.append(cheeks)
    body = shell + [b & room for b in inner] + feet() + guard()
    front = box(P.SLOT_XL, P.SLOT_XR, P.AXIS_Y, P.FRONT_Y + P.BLEND, P.FLOOR_TOP, P.PLATE_TOP)
    body = body - scoop(P.SCOOP_R, P.SLOT_XL, P.SLOT_XR) - front
    for s in (-1, 1):
        body = body - rod_x(*sorted((s * (P.HALF_WR - 2 * P.WALL), s * (P.HALF_WR + P.WALL))), P.WHEEL_Y, P.AXLE_Z, P.SHAFT_HOLE_R)
    return body


def top_plate():
    p = slab(outline(), P.TUB_TOP, P.PLATE_TOP)
    p = p - scoop(P.SCOOP_R, P.SLOT_XL, P.SLOT_XR)
    p = p - box(P.SLOT_XL, P.SLOT_XR, P.AXIS_Y, P.FRONT_Y + P.BLEND, P.CLEAR_Z, P.AXIS_Z)
    p = p - bd.Pos(P.SW_X, P.SW_Y, P.PLATE_TOP) * bd.extrude(bd.SlotOverall(P.SW_LEVER_L, P.SW_LEVER_W), P.PLATE_T, both=True)
    grow = 2 * (P.SNUG + P.RIB)
    frame = bd.Rectangle(P.SW_L + grow, P.SW_W + grow) - bd.Rectangle(P.SW_L + 2 * P.SNUG, P.SW_W + 2 * P.SNUG)
    p = p + bd.Pos(P.SW_X, P.SW_Y, P.TUB_TOP - P.SW_FRAME_H) * bd.extrude(frame, P.SW_FRAME_H + P.PLATE_T / 2)
    return p - rod_z(P.WM_BASE_X + 1, P.AXIS_Y, P.TUB_TOP - 1, P.PLATE_TOP + 1, P.LEAD_HOLE_R)
