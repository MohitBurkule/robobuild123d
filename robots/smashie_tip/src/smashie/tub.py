"""The purple-blue tub and the orange top plate."""
import build123d as bd

from . import params as P
from .shapes import box, ease, mirror_x, rod_x, rod_z, round_notches, side, touches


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


def block():
    """The outside: a solid block with the skids and the guard, their roots rounded into the front wall."""
    b = slab(outline(), P.CLEAR_Z, P.TUB_TOP) + feet() + guard()
    return ease(b, (P.BLEND + P.SNUG, P.BLEND), keep=lambda e: e.position_at(0.5).Y < P.FRONT_Y - P.SNUG)


def slot_plan(grow=0.0):
    x0, x1, y0 = P.SLOT_XL - grow, P.SLOT_XR + grow, P.SLOT_Y - grow
    y1 = P.FRONT_Y + P.CORNER_R        # runs out through the front wall
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(x1 - x0, y1 - y0)


def rooms():
    """Plan of the bays: what the outer wall, the slot cheeks and the screw bosses leave, corners rounded."""
    s = outline(P.WALL) - slot_plan(P.RIB)
    for x, y in boss_points():
        s = s - bd.Pos(x, y) * bd.Circle(P.BOSS_R)
    for x0, x1, y0, y1 in _fillers():
        s = s - bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(x1 - x0, y1 - y0)
    s = bd.Sketch() + [f for f in s.faces() if f.area > P.BAT_W]        # slivers behind the corner bosses stay solid
    return round_notches(round_notches(s, P.PLAN_R, notch=False), P.BLEND)


def _fillers():
    """Blocks that join a boss to the wall beside it, so no thin gap is left between them."""
    r, (x, y) = P.BOSS_R, P.STEP_SCREW
    step = (x - r, P.HALF_WR, y - r, P.STEP_Y + P.WALL)
    cx, cy = P.CORNER_SCREW
    corner = (cx - r, P.HALF_W, cy - r, P.FRONT_Y)
    left = [(-x1, -x0, y0, y1) for x0, x1, y0, y1 in (step, corner)]
    return [step, corner, *left, (P.LUG_X - r, P.SLOT_XL, P.SLOT_Y - P.RIB, P.LUG_Y)]


def bowl(sketch):
    """Cutter for a bay: its floor corners are rounded."""
    c = slab(sketch, P.FLOOR_TOP, P.PLATE_TOP)
    return c.fillet(P.BLEND, c.edges().group_by(bd.Axis.Z)[0])


def motor_cradle():
    """Two cross ribs under the right motor, stops behind it and a rib in front."""
    x0, x1 = P.MOTOR_X - P.MOTOR_REAR_X, P.HALF_WR - P.WALL
    y0, y1, z = P.MOTOR_Y0 - P.WALL / 2, P.MOTOR_Y1, P.FLOOR_TOP - P.SNUG
    out = [box(x, x + P.RIB, y0, y1, z, P.PAD_TOP) for x in (P.MOTOR_X - P.MOTOR_W / 2, x1 - 3 * P.RIB)]
    out.append(box(P.MOTOR_X - 3 * P.RIB, P.MOTOR_X + 3 * P.RIB, y1, y1 + P.RIB, z, P.AXLE_Z))
    out.append(box(P.MOTOR_X - 3 * P.RIB, P.MOTOR_X + 3 * P.RIB, P.REAR_Y + P.WALL / 2, P.MOTOR_Y0, z, P.AXLE_Z))
    stop = x0 - P.SNUG
    return out + [box(stop - P.RIB, stop, y0, P.WHEEL_Y, z, P.AXLE_Z + 2 * P.RIB)]


def battery_cradle():
    quarter, rows = P.BAT_L / 4, (P.BAT_X - P.BAT_L / 4, P.BAT_X + P.BAT_L / 5)
    x0 = P.BAT_X - P.BAT_L / 2 - P.SNUG
    y0, y1 = P.BAT_Y - P.BAT_W / 2 - P.SNUG, P.BAT_Y + P.BAT_W / 2 + P.SNUG
    z = P.FLOOR_TOP - P.SNUG
    pads = [box(x, x + P.RIB, y0, y1, z, P.PAD_TOP) for x in rows]
    end = [box(x0 - P.RIB, x0, P.BAT_Y - 2 * P.RIB, P.BAT_Y + 2 * P.RIB, z, P.AXLE_Z)]
    rear = [box(x0 + quarter, P.BAT_X - P.RIB, y0 - P.RIB, y0, z, P.AXLE_Z)]
    front = [box(x, x + P.RIB, y1, P.FRONT_Y - P.WALL / 2, z, P.AXLE_Z) for x in rows]
    x1 = P.BAT_X + P.BAT_L / 2 + P.SNUG
    end.append(box(x1, P.HALF_W - P.WALL / 2, P.BAT_Y - P.RIB, P.BAT_Y + P.RIB, z, P.AXLE_Z))
    return pads + end + rear + front


def board_pads():
    y0, y1 = P.RX_Y - P.RX_W / 2, P.RX_Y + P.RX_W / 2
    return [box(x, x + P.RIB, y0, y1, P.FLOOR_TOP - P.SNUG, P.RX_Z) for x in (P.RX_X - P.RX_L / 4, P.RX_X + P.RX_L / 4)]


def switch_post():
    """Holds the switch up against the lid."""
    return box(P.SW_X - P.RIB, P.SW_X + P.RIB, P.SW_Y - P.SW_W / 2, P.SW_Y + P.SW_W / 2, P.FLOOR_TOP - P.SNUG, P.TUB_TOP - P.SW_H - P.SNUG / 2)


def shaft_slot():
    """U slot in the side wall: the gearmotor drops in from above with its shaft on."""
    x0, x1, r = P.HALF_WR - 2 * P.WALL, P.HALF_WR + P.WALL, P.SHAFT_HOLE_R
    return rod_x(x0, x1, P.WHEEL_Y, P.AXLE_Z, r) + box(x0, x1, P.WHEEL_Y - r, P.WHEEL_Y + r, P.AXLE_Z, P.PLATE_TOP)


def tub():
    slot = round_notches(slot_plan(), P.PLAN_R, notch=False)
    front = round_notches(slot & bd.Pos(0, P.AXIS_Y + P.HALF_W) * bd.Rectangle(P.HALF_W, 2 * P.HALF_W), P.PLAN_R, notch=False)
    body = block() - [bowl(f) for f in rooms().faces()] - bowl(slot)
    body = body - slab(front, 0, P.PLATE_TOP)              # open below too: the photos show daylight there
    half = motor_cradle()
    body = body + half + [mirror_x(b) for b in half] + battery_cradle() + board_pads() + [switch_post()]
    cut = shaft_slot()
    return body - cut - mirror_x(cut)


def _inside_frame(edge):
    return touches(edge, (P.SW_X, P.SW_Y, P.TUB_TOP), (P.SW_L, P.SW_W, P.SW_H), 2 * P.SNUG)


def top_plate():
    p = slab(outline(), P.TUB_TOP, P.PLATE_TOP)
    p = p - slab(round_notches(slot_plan(), P.PLAN_R, notch=False), P.CLEAR_Z, P.AXIS_Z)
    hole = bd.Rectangle(P.SW_L + 2 * P.SNUG, P.SW_W + 2 * P.SNUG)
    window = hole - bd.Rectangle(P.SW_L + 2, P.SW_TAB_W) + bd.Rectangle(P.SW_L - 2 * P.SW_TAB_L, P.SW_W)
    p = p - bd.Pos(P.SW_X, P.SW_Y, P.PLATE_TOP) * bd.extrude(window, P.PLATE_T, both=True)
    grow = 2 * (P.SNUG + P.RIB)
    frame = bd.Rectangle(P.SW_L + grow, P.SW_W + grow) - hole
    p = p + bd.Pos(P.SW_X, P.SW_Y, P.TUB_TOP - P.SW_FRAME_H) * bd.extrude(frame, P.SW_FRAME_H + P.PLATE_T / 2)
    p = ease(p, (P.BLEND + P.SNUG, P.BLEND), keep=lambda e: _inside_frame(e) or e.position_at(0.5).Z < P.TUB_TOP - P.SNUG)
    return p - rod_z(P.WM_BASE_X + 1, P.AXIS_Y, P.TUB_TOP - 1, P.PLATE_TOP + 1, P.LEAD_HOLE_R)
