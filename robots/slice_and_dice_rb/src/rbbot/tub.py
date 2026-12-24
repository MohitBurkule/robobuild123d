"""The printed box with its open slot, and the lid sunk into its rim."""
import math

import build123d as bd

from . import params as P
from .shapes import FAR, area, box, ease, in_yz, mirror_x, prism_y, rod_x, rod_z, round_notches, slab, softened

Z0 = P.FLOOR_TOP - P.SNUG            # ribs start inside the floor, so they fuse with it


def outline(inset=0.0):
    w, d, r = P.HALF_W - inset, P.HALF_D - inset, max(P.CORNER_R - inset, P.BLEND)
    return bd.RectangleRounded(2 * w, 2 * d, r)


def slot_walls():
    """Plan of the wall right of the bar and the one behind it; the passage behind joins both halves."""
    y0 = P.SLOT_REAR - P.WALL
    return area(P.SLOT_R, P.SLOT_R + P.WALL, y0, P.HALF_D) + area(P.SLOT_L, P.SLOT_R + P.WALL, y0, P.SLOT_REAR)


def wide_corner(plan, y):
    """The corner of the slot's wall and the front, rounded so wide that the rim runs into it at a flat angle."""
    at = bd.Vector(P.SLOT_R + P.WALL, y)
    return bd.fillet(min(plan.vertices(), key=lambda v: (v.center() - at).length), P.LIP_CORNER_R)


def hollow():
    """The air inside the walls, its upright and floor corners rounded."""
    plan = bd.Sketch() + outline(P.WALL) - slot_walls()
    plan = bd.Sketch() + max(plan.faces(), key=lambda f: f.area)
    plan = wide_corner(plan, P.IN_Y)
    room = slab(round_notches(round_notches(plan, P.BLEND, notch=False), P.BLEND), P.FLOOR_TOP, 2 * P.TOP)
    return room.fillet(P.BLEND, room.edges().group_by(bd.Axis.Z)[0])


def lid_posts():
    """Three of the four posts that take the lid screws stand on the floor."""
    (x, y), (u, v) = P.LID_SCREWS
    return [rod_z(P.LID_POST_R, Z0, P.LID_Z, *at) for at in ((x, y), (u, v), (-u, v))]


def switch_roof():
    """The fourth lid post stands on a block over the switch, joined to both walls of that corner."""
    x, y = P.LID_SCREWS[0]
    z0 = P.SW_Z + P.SW_W / 2 + P.SNUG / 2
    z1 = z0 + ROOF_T
    corner = area(-P.HALF_W, -x + 3 * P.BOSS_R, y - 3 * P.BOSS_R, P.HALF_D)
    walls = (bd.Sketch() + outline() - outline(P.WALL)) & corner
    e = P.BOSS_R + P.BLEND
    block = slab(round_notches(walls + (outline(P.WALL / 2) & area(-P.HALF_W, -x + e, y - e, P.HALF_D)), P.BLEND), z0, z1)
    # the post and the walls are rounded into the block one by one: the gap between them is too narrow for both at once
    parts = [softened(block + rise, pick=lambda e: abs(e.position_at(0.5).Z - z1) < P.SNUG)
             for rise in (rod_z(P.LID_POST_R, z0, P.LID_Z, -x, y), slab(walls, z0, z1 + P.POST))]
    return parts[0] + parts[1]


ROOF_T = 2.5


def slot():
    """The air of the slot in front of the wall behind the bar, open through the front wall."""
    a = area(P.SLOT_L, P.SLOT_R, P.IN_Y - P.BLEND, 2 * P.HALF_D)
    under = bd.fillet(area(P.SLOT_L, P.SLOT_R, P.FLOOR_CUT_Y, 4 * P.HALF_D).vertices().group_by(bd.Axis.Y)[0], 3 * P.BLEND)
    return slab(a, P.FLOOR_TOP, 2 * P.TOP) + slab(under, 0, 2 * P.TOP)


def rim():
    """The thicker rim round the lid; its underside slopes so that it prints without support."""
    drop = (P.LIP_W - P.WALL) / math.tan(math.radians(P.LIP_LEAN))
    ring = slab(outline() - outline(P.LIP_W), P.TOP - P.LIP_H - drop, P.TOP)
    core = bd.extrude(bd.Pos(0, 0, P.TOP - P.LIP_H) * outline(P.LIP_W), -P.TOP, taper=-P.LIP_LEAN)
    way_in = area(P.MOTOR_X - P.MOTOR_FACE_X - P.BLEND, P.IN_X, -P.IN_Y, P.MOTOR_FRONT_Y + P.BLEND)       # the gearmotors drop in past it
    way_in = slab(bd.fillet(way_in.vertices(), P.BLEND), 0, 2 * P.TOP)
    return ring - core - way_in - mirror_x(way_in)


def motor_seat():
    """Bed, side rib and end stop of the right-hand gearmotor."""
    x_in = P.MOTOR_X - P.MOTOR_FACE_X - P.SNUG
    y0, y1 = P.WHEEL_Y - P.MOTOR_W / 2, P.MOTOR_FRONT_Y
    bed, q = P.WHEEL_R - P.MOTOR_H / 2, P.MOTOR_FACE_X / 2
    out = [box(x, x + P.RIB, -P.IN_Y - P.WALL / 2, y1 + P.RIB, Z0, bed) for x in (P.MOTOR_X - q, P.MOTOR_X + q)]
    out += [box(P.MOTOR_X - q, P.MOTOR_X + q + P.RIB, y1, y1 + P.RIB, Z0, P.WHEEL_R - P.POST)]
    out += [box(x_in - P.RIB, x_in, y0 + P.POST, y1 + P.RIB, Z0, P.WHEEL_R - P.POST)]
    return out


def shaft_slot():
    """U slot in the end wall: the gearmotor drops in from above with its shaft on (seen beside the wheels)."""
    x0, x1, r = P.HALF_W - 2 * P.LIP_W, P.HALF_W + P.WALL, P.SHAFT_HOLE_R
    return rod_x(r, x0, x1, P.WHEEL_Y, P.WHEEL_R) + box(x0, x1, P.WHEEL_Y - r, P.WHEEL_Y + r, P.WHEEL_R, 2 * P.TOP)


def bays():
    """Ribs round the battery and the weapon ESC in the right half."""
    bx, by = P.BAT_L / 2 + P.SNUG, P.BAT_W / 2 + P.SNUG
    y0, y1, mid = P.BAT_Y - by, P.BAT_Y + by, P.BAT_Z + P.BAT_H / 2
    x0, x1 = P.BAT_X - bx, P.BAT_X + bx
    ex, ew = P.ESC_X + P.ESC_L / 2 + P.SNUG, P.ESC_X - P.ESC_L / 2 - P.SNUG
    gap, em = 1.5 * P.BLEND, (P.MOTOR_FRONT_Y + P.RIB + y0 - P.RIB) / 2        # stops stand clear of the ribs, so no rounded corner touches a part
    out = [box(x0 - P.RIB, x0, y0 + gap, y0 + gap + 2 * P.POST, Z0, mid), box(x1, x1 + P.RIB, y0 + gap, y0 + gap + 2 * P.POST, Z0, mid),
           box(x0 - P.RIB, x1 + P.RIB, y0 - P.RIB, y0, Z0, mid),
           box(x0, x0 + 2 * P.POST, y1, y1 + P.RIB, Z0, mid), box(x1 - 2 * P.POST, x1, y1, y1 + P.RIB, Z0, mid),
           box(ex, ex + 2 * P.RIB, em - P.RIB, em + P.RIB, Z0, mid),
           box(ew - 2 * P.RIB, ew, em - P.RIB, em + P.RIB, Z0, P.BAT_Z + P.ESC_STOP)]
    out += [box(P.BAT_X + s * P.BAT_L / 4, P.BAT_X + s * P.BAT_L / 4 + P.RIB, P.MOTOR_FRONT_Y + P.RIB, y1 + P.RIB, Z0, P.BAT_Z) for s in (1, -1)]
    out += [box(P.SLOT_R + P.WALL / 2, P.MOTOR_X - P.MOTOR_FACE_X, P.MOTOR_FRONT_Y, P.MOTOR_FRONT_Y + P.RIB, Z0, P.WHEEL_R)]
    return out


def switch_frame():
    """Two ribs that carry the switch, and one at each end of it, against the end wall; a post of the lid closes them."""
    x0, x1, y = -P.HALF_W + P.WALL / 2, -P.IN_X + P.SW_H, P.SW_L / 2 + P.SNUG / 2
    bed, t = P.SW_Z - P.SW_W / 2 - P.SNUG / 2, P.SW_Z + P.SW_W / 2
    out = [box(x0, x1, P.SW_Y + s * P.SW_L / 4 - P.RIB / 2, P.SW_Y + s * P.SW_L / 4 + P.RIB / 2, Z0, bed) for s in (1, -1)]
    corner = slab(outline(P.WALL / 2) & area(x0, x1, P.SW_Y + y, P.HALF_D), Z0, t)
    return out + [box(x0, x1, P.SW_Y - y - P.RIB, P.SW_Y - y, Z0, t), corner]


def switch_window():
    """Opening over the whole face of the switch, less a tab at each end that stops the body."""
    w, h = P.SW_L / 2 + P.SNUG, P.SW_W / 2 + P.SNUG
    s = area(-w, w, -h, h) - area(-w, P.SW_TAB_L - w, -P.SW_TAB_W / 2, P.SW_TAB_W / 2) - area(w - P.SW_TAB_L, w, -P.SW_TAB_W / 2, P.SW_TAB_W / 2)
    return bd.Pos(0, P.SW_Y, P.SW_Z) * in_yz(s, -P.HALF_W - P.WALL, -P.IN_X + P.SNUG / 2)


def foot_posts():
    """Two posts that carry the motor mount's foot."""
    return [rod_z(P.BOSS_R, Z0, P.FOOT_Z, *at) for at in P.FOOT_SCREWS]


def fork_boss(side):
    """Thick spot behind the front wall for a fork screw, rounded into the wall and the floor."""
    x, r = P.FORK_X[side] + (P.FORK_SCREW_U if side == "l" else -P.FORK_SCREW_U), P.BOSS_R
    top, y0, w = P.FORK_SCREW_Z + r, P.IN_Y - 2.2 * P.POST, 1.8 * r
    wall = area(x - w, x + w, P.IN_Y, P.HALF_D - P.WALL / 2)
    boss = slab(round_notches(wall + area(x - r, x + r, y0, P.HALF_D - P.WALL / 2), 1.25 * P.BLEND), P.CLEAR, top)
    floor = box(x - w, x + w, y0 - r, P.IN_Y, P.CLEAR, P.FLOOR_TOP)
    return softened(boss + slab(wall, P.CLEAR, top + P.POST) + floor, pick=lambda e: min(abs(e.position_at(0.5).Z - z) for z in (P.FLOOR_TOP, top)) < P.SNUG)


def footed(ribs):
    """The bare floor with these ribs on it, their feet rounded before they meet the walls."""
    floor = slab(outline(P.WALL / 2), P.CLEAR, P.FLOOR_TOP) - slot()
    return ease(floor + ribs, (0.95 * P.BLEND, P.BLEND / 2), pick=lambda e: not (e.position_at(0.5).Z > P.FLOOR_TOP + P.SNUG))


def lid_room():
    """Plan of the seat that the lid sinks into: inside the rim, less the walls of the slot, which rise as high as the rim."""
    s = bd.Sketch() + outline(P.LIP_W) - slot_walls()
    s = wide_corner(bd.Sketch() + max(s.faces(), key=lambda f: f.area), P.HALF_D - P.LIP_W)
    return round_notches(round_notches(s, P.BLEND, notch=False), P.BLEND)


def eye_dip():
    """The wall behind the bar runs down to the lid's seat where the ring of the left eye passes over it."""
    x, h = P.EYES["l"][0] + P.EYE_R + P.INK_W + P.SNUG, 2 * P.LID_T
    return prism_y([(P.SLOT_L - P.BLEND, P.LID_Z), (x, P.LID_Z), (x + h / math.tan(math.radians(P.DIP_SLOPE)), P.LID_Z + h), (P.SLOT_L - P.BLEND, P.LID_Z + h)],
                   P.SLOT_REAR - P.WALL - P.SNUG, P.SLOT_REAR + P.SNUG)


def tub():
    body = slab(outline(), P.CLEAR, P.TOP) - hollow() + switch_roof() + rim() - slot()
    body = body - slab(lid_room(), P.LID_Z, 2 * P.TOP) - eye_dip()
    seat = footed(motor_seat())
    body = body + seat + mirror_x(seat) + footed(bays()) + footed(switch_frame() + foot_posts()) + fork_boss("r") + fork_boss("l") + footed(lid_posts())
    cut = shaft_slot()
    return body - cut - mirror_x(cut) - switch_window() - slab(area(-FAR, FAR, -FAR, FAR), -FAR, P.CLEAR)


# ------------------------------------------------------------------------------------------------ lid
def lid_plan():
    s = bd.offset(lid_room(), -P.SNUG, kind=bd.Kind.INTERSECTION)
    s = s - area(P.LID_EDGE_L, P.SLOT_L, P.LID_STEP_Y, P.HALF_D) - area(P.SLOT_L - P.POST, P.SLOT_R + P.WALL - P.BLEND, P.SLOT_REAR - P.WALL - P.SNUG, P.HALF_D)
    return round_notches(s, P.BLEND)


def eye_plan(side):
    """(white crescent, black ring with the pupil) of one eye."""
    at, disc = bd.Pos(*P.EYES[side]), bd.Circle(P.EYE_R)
    white = at * disc - bd.Pos(*P.PUPILS[side]) * bd.Circle(P.PUPIL_R)
    white = max(white.faces(), key=lambda f: f.area)
    white = bd.fillet(white.vertices(), P.HORN_R) if white.vertices() and not white.inner_wires() else white
    return white, at * bd.Circle(P.EYE_R + P.INK_W) - white


def eye(side, ink):
    white, black = eye_plan(side)
    return slab(bd.Sketch() + (black if ink else bd.offset(white, P.INK_LAP)), P.LID_Z, P.TOP)


def posts():
    """Posts under the lid that keep the gearmotors, the weapon ESC and the switch in place."""
    top, r = P.LID_Z + P.LID_T / 2, P.RIB
    motor_z = P.WHEEL_R + P.MOTOR_H / 2 + P.SNUG / 2
    out = [box(s * P.MOTOR_X - r, s * P.MOTOR_X + r, P.WHEEL_Y - P.POST, P.WHEEL_Y + P.POST, motor_z, top) for s in (1, -1)]
    esc_x = P.ESC_X + P.ESC_L / 2 - P.POST                  # beside the eye
    esc_z = P.FLOOR_TOP + P.BLEND + P.SNUG + P.ESC_W + P.SNUG / 2
    out += [box(esc_x - r, esc_x + P.POST, P.ESC_Y - r, P.ESC_Y + r, esc_z, top)]
    x, y1 = -P.IN_X + P.SW_H + P.SNUG / 2, P.LID_SCREWS[0][1] - P.BOSS_R - P.POST
    out += [box(x, x + 2 * r, y1 - 2 * P.POST, y1, P.SW_Z, top)]
    return out


def lid():
    p = slab(lid_plan(), P.LID_Z, P.TOP) + posts()
    p = ease(p, (0.95 * P.BLEND, P.BLEND / 2), pick=lambda e: e.position_at(0.5).Z > P.LID_Z - P.SNUG)
    holes = [bd.Pos(*c) * bd.Circle(P.EYE_R + P.INK_W - P.INK_LAP) for c in P.EYES.values()]
    return p - slab(bd.Sketch() + holes, P.LID_Z, 2 * P.TOP)
