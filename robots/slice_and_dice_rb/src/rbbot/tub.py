"""The printed box with its open slot, and the lid sunk into its rim."""
import build123d as bd

from . import params as P
from .shapes import FAR, area, box, ease, mirror_x, prism_x, prism_y, rod_x, round_notches, slab

Z0 = P.FLOOR_TOP - P.SNUG            # ribs start inside the floor, so they fuse with it


def outline(inset=0.0):
    w, d, r = P.HALF_W - inset, P.HALF_D - inset, max(P.CORNER_R - inset, P.BLEND)
    return bd.RectangleRounded(2 * w, 2 * d, r)


def slot_walls():
    """Plan of the wall right of the bar and the one behind it; the passage behind joins both halves."""
    y0 = P.SLOT_REAR - P.WALL
    return area(P.SLOT_R, P.SLOT_R + P.WALL, y0, P.HALF_D) + area(P.SLOT_L, P.SLOT_R + P.WALL, y0, P.SLOT_REAR)


def rounded(cutter):
    """Every edge of the hollow rounded except round the open top."""
    low = [e for e in cutter.edges() if e.position_at(0.5).Z < P.TOP - P.SNUG]
    for r in (P.BLEND, 0.95, 0.88, 0.8):
        try:
            return cutter.fillet(r, low)
        except Exception:  # noqa: BLE001 - OCC refuses some radii where three blends meet
            continue
    return ease(cutter, (P.BLEND,))


def bosses():
    """Plan of the four lid bosses, joined to the walls beside them."""
    s = bd.Sketch()
    for k in (1, -1):
        for x, y in P.LID_SCREWS:
            s = s + bd.Pos(k * x, y) * bd.Circle(P.BOSS_R) + area(k * x, k * P.HALF_W, y - P.BOSS_R, y + P.BOSS_R)
        x, y = P.LID_SCREWS[0]
        s = s + area(k * x - P.BOSS_R, k * x + P.BOSS_R, y, P.HALF_D)
    return s


def under_bosses():
    """Air under the hanging bosses; the left front one starts right above the switch."""
    z, low = P.BOSS_FOOT_Z, P.FLOOR_TOP
    air = prism_y([(P.IN_X, low), (P.IN_X, z), (0, z + P.IN_X), (0, low)], -P.IN_Y, P.IN_Y)
    return air + mirror_x(air) + box(-P.IN_X, 0, 0, P.IN_Y, low, P.SW_Z + P.SW_W / 2 + P.SNUG / 2)


def hollow():
    room = slab(outline(P.WALL), P.FLOOR_TOP, 2 * P.TOP)
    room = room - slab(slot_walls(), 0, 3 * P.TOP) - (slab(bosses(), 0, 3 * P.TOP) - under_bosses())
    room = max(room.solids(), key=lambda s: s.volume)
    return rounded(room)


def slot():
    """The air of the slot in front of the wall behind the bar, open through the front wall."""
    a = area(P.SLOT_L, P.SLOT_R, P.SLOT_REAR, 2 * P.HALF_D)
    under = bd.fillet(area(P.SLOT_L, P.SLOT_R, P.FLOOR_CUT_Y, 4 * P.HALF_D).vertices().group_by(bd.Axis.Y)[0], 3 * P.BLEND)
    return slab(a, P.FLOOR_TOP, 2 * P.TOP) + slab(under, 0, 2 * P.TOP)


def rim():
    """The thicker rim round the lid; its underside slopes so that it prints without support."""
    ring = slab(outline() - outline(P.LIP_W), P.TOP - P.LIP_H - (P.LIP_W - P.WALL), P.TOP)
    core = bd.extrude(bd.Pos(0, 0, P.TOP - P.LIP_H) * outline(P.LIP_W), P.LIP_H - P.LIP_W - P.TOP, taper=-45)
    way_in = box(P.MOTOR_X - P.MOTOR_FACE_X, P.IN_X, -P.IN_Y, P.MOTOR_FRONT_Y, 0, 2 * P.TOP)      # the gearmotors drop in past it
    return ring - core - way_in - mirror_x(way_in)


def motor_seat():
    """Bed, side rib and end stop of the right-hand gearmotor."""
    x_in = P.MOTOR_X - P.MOTOR_FACE_X - P.SNUG
    y0, y1 = P.WHEEL_Y - P.MOTOR_W / 2, P.MOTOR_FRONT_Y
    bed, q = P.WHEEL_R - P.MOTOR_H / 2, P.MOTOR_FACE_X / 2
    out = [box(x, x + P.RIB, -P.IN_Y - P.WALL / 2, y1 + P.RIB, Z0, bed) for x in (P.MOTOR_X - q, P.MOTOR_X + q)]
    out += [box(P.MOTOR_X - q, P.MOTOR_X + q + P.RIB, y1, y1 + P.RIB, Z0, P.WHEEL_R)]
    out += [box(x_in - P.RIB, x_in, y0 + P.POST, y1 + P.RIB, Z0, P.WHEEL_R)]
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
    ex = P.ESC_X + P.ESC_L / 2 + P.SNUG
    out = [box(x0 - P.RIB, x0, y0 - P.RIB, y0 + 2 * P.POST, Z0, mid), box(x1, x1 + P.RIB, y0 - P.RIB, y0 + 2 * P.POST, Z0, mid),
           box(x0 - P.RIB, x1 + P.RIB, y0 - P.RIB, y0, Z0, mid),
           box(x0 - P.RIB, x0 + 2 * P.POST, y1, y1 + P.RIB, Z0, mid), box(x1 - 2 * P.POST, x1 + P.RIB, y1, y1 + P.RIB, Z0, mid),
           box(ex, ex + P.RIB, P.MOTOR_FRONT_Y, y0, Z0, mid)]
    out += [box(P.BAT_X + s * P.BAT_L / 4, P.BAT_X + s * P.BAT_L / 4 + P.RIB, P.MOTOR_FRONT_Y + P.RIB, y1 + P.RIB, Z0, P.BAT_Z) for s in (1, -1)]
    out += [box(P.SLOT_R + P.WALL / 2, P.MOTOR_X - P.MOTOR_FACE_X, P.MOTOR_FRONT_Y, P.MOTOR_FRONT_Y + P.RIB, Z0, P.WHEEL_R)]
    return out


def switch_frame():
    """Two ribs that carry the switch, and one at each end of it, against the end wall; a post of the lid closes them."""
    x0, x1, y = -P.HALF_W + P.WALL / 2, -P.IN_X + P.SW_H, P.SW_L / 2 + P.SNUG / 2
    bed, t = P.SW_Z - P.SW_W / 2 - P.SNUG / 2, P.SW_Z + P.SW_W / 2
    out = [box(x0, x1, P.SW_Y + s * P.SW_L / 4 - P.RIB / 2, P.SW_Y + s * P.SW_L / 4 + P.RIB / 2, Z0, bed) for s in (1, -1)]
    return out + [box(x0, x1, P.SW_Y - y - P.RIB, P.SW_Y - y, Z0, t), box(x0, x1, P.SW_Y + y, P.IN_Y + P.WALL / 2, Z0, t)]


def switch_window():
    return box(-P.HALF_W - P.WALL, -P.IN_X + P.SNUG, P.SW_Y - P.SW_TAB_L / 2, P.SW_Y + P.SW_TAB_L / 2, P.SW_Z - P.SW_TAB_W / 2, P.SW_Z + P.SW_TAB_W / 2)


def foot_posts():
    """Two posts that carry the motor mount's foot, and the groove that its plate stands in."""
    r, y0, y1 = P.BOSS_R, P.AXIS_Y - P.MOUNT_R + P.POST, P.FOOT_Y1
    groove = [box(x, x + P.RIB, y0, y1, Z0, P.FOOT_Z - P.POST) for x in (P.MOUNT_X - P.SNUG / 2 - P.RIB, P.BASE_X + P.SNUG / 2)]
    return groove + [box(x - r, x + r, y - r, y + r, Z0, P.FOOT_Z) for x, y in P.FOOT_SCREWS]


def fork_bosses():
    """Thick spots behind the front wall for the fork screws."""
    out = []
    for side, s in (("r", -1), ("l", 1)):
        x, r = P.FORK_X[side] + s * P.FORK_SCREW_U, P.BOSS_R
        y0 = P.IN_Y - 2.2 * P.POST
        out.append(prism_x([(P.HALF_D - P.WALL / 2, Z0), (y0, Z0), (y0, P.FORK_SCREW_Z + r), (P.HALF_D - P.WALL / 2, P.FORK_SCREW_Z + r)], x - r, x + r))
    return out


def footed(ribs):
    """The bare floor with these ribs on it, their feet rounded before they meet the walls."""
    floor = slab(outline(P.WALL / 2), P.CLEAR, P.FLOOR_TOP) - slot()
    return ease(floor + ribs, (0.95 * P.BLEND, P.BLEND / 2), pick=lambda e: not (e.position_at(0.5).Z > P.FLOOR_TOP + P.SNUG))


def tub():
    body = slab(outline(), P.CLEAR, P.TOP) - hollow() + rim() - slot()
    body = body + slab(slot_walls() & outline(P.WALL / 2), Z0, P.LID_Z)
    lid_room = slab(outline(P.LIP_W), P.LID_Z, 2 * P.TOP)
    body = body - lid_room
    seat = footed(motor_seat())
    body = body + seat + mirror_x(seat) + footed(bays()) + footed(switch_frame() + foot_posts() + fork_bosses())
    cut = shaft_slot()
    return body - cut - mirror_x(cut) - switch_window() - slab(area(-FAR, FAR, -FAR, FAR), -FAR, P.CLEAR)


# ------------------------------------------------------------------------------------------------ lid
def lid_plan():
    s = outline(P.LIP_W + P.SNUG)
    s = s - area(P.LID_EDGE_L, P.SLOT_L, P.LID_STEP_Y, P.HALF_D) - area(P.SLOT_L, P.SLOT_R, P.SLOT_REAR, P.HALF_D)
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
    esc_x = P.ESC_X + P.ESC_L / 2 - 1.5 * P.POST            # beside the eye
    esc_z = P.FLOOR_TOP + P.BLEND + P.SNUG + P.ESC_W + P.SNUG / 2
    out += [box(esc_x - P.POST, esc_x + P.POST, P.ESC_Y - r, P.ESC_Y + r, esc_z, top)]
    x, y1 = -P.IN_X + P.SW_H + P.SNUG / 2, P.LID_SCREWS[0][1] - P.BOSS_R - P.SNUG
    out += [box(x, x + 2 * r, y1 - 2 * P.POST, y1, P.SW_Z, top)]
    return out


def lid():
    p = slab(lid_plan(), P.LID_Z, P.TOP) + posts()
    p = ease(p, (0.95 * P.BLEND, P.BLEND / 2), pick=lambda e: e.position_at(0.5).Z > P.LID_Z - P.SNUG)
    holes = [bd.Pos(*c) * bd.Circle(P.EYE_R + P.INK_W - P.INK_LAP) for c in P.EYES.values()]
    return p - slab(bd.Sketch() + holes, P.LID_Z, 2 * P.TOP)
