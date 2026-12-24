"""Red tub: rear bay with the drive motors, front bay between the arms, a floor lip under the floating gearbox and
the two lugs with the posts the arms turn on."""
import build123d as bd

from . import params as P
from .shapes import box, mirror_x, rod_x, rod_z, round_notches


def rect(x0, x1, y0, y1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(x1 - x0, y1 - y0)


def slab(sketch, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(sketch, z1 - z0)


def both(items):
    return items + [mirror_x(i) for i in items]


def outline(inset=0.0):
    rear = rect(-P.HALF_W + inset, P.HALF_W - inset, P.REAR_Y + inset, P.STEP_Y - inset)
    front = rect(-P.BAY_HALF + inset, P.BAY_HALF - inset, P.REAR_Y + inset, P.BAY_Y1 - inset)
    s = round_notches(rear + front, P.BLEND)
    return round_notches(s, max(P.REAR_R - inset, 0.6), notch=False)


def lugs():
    """Foot under each arm boss, joined to the floor, the bay wall and the step wall."""
    px, py = P.PIVOT
    x0 = P.BAY_HALF - P.WALL
    foot = bd.Pos(px, py) * bd.Circle(P.ARM_BOSS_R - 1.0) + rect(x0, px, py - P.ARM_BOSS_R + 1.0, py + P.ARM_BOSS_R - 1.0) \
        + rect(px - P.ARM_BOSS_R, px + 2.0, P.STEP_Y - P.WALL, py)
    return round_notches(foot, P.BLEND)


def rear_posts():
    x, y = P.REAR_SCREW
    r = P.REAR_POST_R
    return bd.Pos(x, y) * bd.Circle(r)


def rooms():
    s = outline(P.WALL)
    post = rear_posts()
    return round_notches(s - post - bd.mirror(post, bd.Plane.YZ), P.BLEND)


def motor_cradle():
    """Two cross ribs under the right motor, a stop at its brush end, a rib in front of the can."""
    x0, x1 = P.MOTOR_X - P.MOTOR_CAN - P.TOUCH, P.HALF_W - P.WALL / 2
    y0, y1 = P.REAR_Y + P.WALL / 2, P.WHEEL_Y + P.MOTOR_W / 2 + P.SNUG
    z, pad, mid = P.FLOOR_TOP - P.SNUG, P.AXLE_Z - P.MOTOR_H / 2, P.AXLE_Z
    pads = [box(x, x + P.RIB, y0, y1 + P.RIB / 2, z, pad) for x in [P.MOTOR_X + d for d in P.CRADLE_X]]
    front = [box(P.MOTOR_X + P.FRONT_RIB[0], P.MOTOR_X + P.FRONT_RIB[1], y1, y1 + P.RIB, z, mid)]
    stop = [box(x0 - P.RIB, x0, P.WHEEL_Y - P.MOTOR_TABS / 2, P.WHEEL_Y + P.MOTOR_TABS / 2, z, mid)]
    return pads + front + stop


def battery_cradle():
    """Pads and corner stops beside the receiver board."""
    lx, ly = P.BAT[0] / 2, P.BAT[1] / 2
    z = P.FLOOR_TOP - P.SNUG
    top = P.BAT_Z0 + P.BAT_STOP_UP
    xi = P.BOARD[1] / 2 + 2 * P.SNUG + 1.0
    y0, y1 = P.BAT_Y - ly - P.SNUG, P.BAT_Y + ly + P.SNUG
    pads = [box(xi, xi + P.RIB, y0, y1, z, P.BAT_Z0)]
    side = [box(lx + P.SNUG, lx + P.SNUG + P.RIB, P.BAT_Y - 1, y1, z, top)]
    ends = [box(xi, lx + P.SNUG + P.RIB, y1, y1 + P.RIB, z, top), box(xi, lx - 1.0, y0 - P.RIB, y0, z, top)]
    return pads + side + ends


def board_pads():
    x = P.BOARD[1] / 2
    ly = P.BOARD[0] / 2
    top = P.BOARD_Z0 + P.GUIDE_UP
    pads = [box(-x, x, P.BOARD_Y + d, P.BOARD_Y + d + P.RIB, P.FLOOR_TOP - P.SNUG, P.BOARD_Z0) for d in P.BOARD_RIBS]
    guides = [box(x + P.SNUG, x + P.SNUG + P.RIB, P.BOARD_Y + d - P.GUIDE_HALF, P.BOARD_Y + d + P.GUIDE_HALF, P.FLOOR_TOP - P.SNUG, top) for d in (-P.BOARD_GUIDE_Y, P.BOARD_GUIDE_Y)]
    stop = [box(-P.GUIDE_HALF, P.GUIDE_HALF, P.BOARD_Y - ly - P.SNUG - P.RIB, P.BOARD_Y - ly - P.SNUG, P.FLOOR_TOP - P.SNUG, top)]
    return pads + both(guides) + stop


def shaft_slot():
    x0, x1, r = P.HALF_W - 2 * P.WALL, P.HALF_W + P.WALL, P.SHAFT_HOLE_R
    return rod_x(r, x0, x1, P.WHEEL_Y, P.AXLE_Z) + box(x0, x1, P.WHEEL_Y - r, P.WHEEL_Y + r, P.AXLE_Z, P.LID_TOP)


def tub():
    shelf = rect(-P.BAY_HALF, P.BAY_HALF, P.BAY_Y1 - P.WALL, P.SHELF_Y)
    shelf = bd.fillet([v for v in shelf.vertices() if v.Y > P.BAY_Y1], P.REAR_R)
    pad = rect(P.COVER_X0, P.MOTOR_BLOCK_X1, P.BAY_Y1 - P.WALL, P.SHELF_Y)
    feet = lugs() + bd.mirror(lugs(), bd.Plane.YZ)
    # three layers, each with its inside corners rounded in plan
    body = slab(outline(), P.BELLY_Z, P.SEAM_Z) + slab(round_notches(outline() + feet, P.BLEND), P.BELLY_Z, P.LUG_TOP) \
        + slab(round_notches(outline() + feet + shelf, P.BLEND), P.BELLY_Z, P.FLOOR_TOP) \
        + slab(round_notches(outline() + pad, P.BLEND), P.BELLY_Z, P.BOX_Z0 - P.FREE)
    for f in rooms().faces():
        c = slab(f, P.FLOOR_TOP, P.LID_TOP)
        body = body - c.fillet(P.FLOOR_R, c.edges().group_by(bd.Axis.Z)[0])
    body = body + both(motor_cradle()) + both(battery_cradle()) + board_pads()
    body = body + both([rod_z(P.POST_R, P.LUG_TOP - 1, P.SEAM_Z, *P.PIVOT)])
    body = body - both([shaft_slot()])
    slot = box(*P.SWITCH_SLOT, P.REAR_Y - 1, P.REAR_Y + P.WALL + 0.1, P.SWITCH_Z - P.SWITCH_SLOT_H / 2, P.SWITCH_Z + P.SWITCH_SLOT_H / 2)
    body = body - slot.fillet(1.0, slot.edges().filter_by(bd.Axis.Y))
    wire = rod_y(P.CLAW_WIRE[0], P.BAY_Y1 - 2 * P.WALL, P.BAY_Y1 + 1, P.CLAW_MOTOR_Z, P.CLAW_WIRE[1])
    return body - wire


def rod_y(x, y0, y1, z, r):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, y1 - y0)
