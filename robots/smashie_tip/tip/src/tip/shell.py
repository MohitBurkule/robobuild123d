"""The blue shell (cheeks, deck, prongs, hooks, wheel wells in one print), its floor and the black rear strap."""
import build123d as bd

from smashie.shapes import box, ease, mirror_x, prism_x, rod_x, rod_z, round_notches, touches

from robot.cad.parts_lib import both as _both, rect as _rect

from . import params as P

BACK_IN = P.REAR_Y + P.RIB
XI = P.HALF_W - P.WALL                              # inside of the cheeks
MOTOR_Y0, MOTOR_Y1 = (P.HOUSE_Y + s * (P.MOTOR_W / 2 + P.MOTOR_GAP) for s in (-1, 1))

LOW_TOP = P.SERVO_TOP + P.EASY + P.RIB               # roof over the servo's back half and the receiver
SLIDER_WINDOW = 2 / 3                                # of the switch body, the rest stands on the floor


def _cheek():
    """Side view: straight bottom and top edges, round wheel housing."""
    front = [(P.BAR_Y, P.CLEAR_Z), (P.BAR_Y, P.BAR_Z), (P.LIP_Y, P.deck_z(P.LIP_Y)), (P.LIP_Y - P.LIP, P.lip_z(P.LIP_Y - P.LIP))]
    house = bd.Pos(P.HOUSE_Y, P.HOUSE_Z) * bd.Circle(P.HOUSE_R)
    rear = [(P.DECK_BACK, P.lip_z(P.DECK_BACK)), (P.HOUSE_Y, P.HOUSE_Z + P.HOUSE_R), (P.HOUSE_Y, P.HOUSE_Z - P.HOUSE_R), (P.WELL_Y, P.CLEAR_Z)]
    slot = bd.Pos(P.HOUSE_Y, P.HOUSE_Z - P.RUN) * bd.Rectangle(P.SLOT_W, P.SLOT_H)
    return prism_x(bd.make_face(bd.Polyline(*front, *rear, close=True)) + house - bd.fillet(slot.vertices(), P.SLOT_W / 2 - P.SNUG), XI, P.HALF_W, (0, 0))


def _front():
    """Crossbar and both prongs: one side profile across the robot, cut to a U in plan."""
    w, back, tip = P.HALF_W, P.BAR_Y - 2 * P.BLEND, P.TIP_Y
    bar_z = P.deck_z(back)
    p = prism_x([(back, P.CLEAR_Z), (P.BAR_Y, P.CLEAR_Z), (tip, P.TIP_GAP), (tip, P.TIP_Z), (P.BAR_Y, P.BAR_Z), (back, bar_z)], -w, w)
    plan = _rect(-w, w, back, tip) - _rect(-P.PRONG_IN, P.PRONG_IN, P.BAR_Y, tip)
    plan = bd.chamfer([v for v in plan.vertices() if abs(v.X) > P.PRONG_IN + P.WALL and v.Y > P.BAR_Y], P.TIP_CUT)
    return p & bd.extrude(round_notches(plan, P.PLAN_R), P.BAR_Z + P.WALL)


def _hook():
    """Strip that rises from the deck in front of the wheel and curls forward over it."""
    ry, rz = P.HOOK_TIP_Y - P.HOOK_ROOT_Y, P.HOOK_TIP_Z - P.deck_z(P.HOOK_ROOT_Y)
    ring = bd.Ellipse(ry, rz) - bd.Ellipse(ry - P.HOOK_T, rz - P.HOOK_T)
    quarter = ring & bd.Pos(-ry / 2, rz / 2) * bd.Rectangle(ry, rz)
    foot = bd.Pos(-ry + P.HOOK_T / 2, -P.RIB / 2) * bd.Rectangle(P.HOOK_T, P.RIB)
    return prism_x(quarter + foot, P.HOOK_X0, P.HOOK_X1, (P.HOOK_TIP_Y, P.deck_z(P.HOOK_ROOT_Y)))


def _under_deck(y0, y1, x0, x1, z):
    """A block between height z and the underside of the deck."""
    return prism_x([(y0, z), (y1, z), (y1, P.deck_z(y1) - P.RIB / 2), (y0, P.deck_z(y0) - P.RIB / 2)], x0, x1)


def _outer():
    """The outside as one solid block: cheeks, deck, wheel wells, gearmotor blocks, prongs and hooks, inside corners rounded."""
    y0, y1, xw = P.WELL_Y, P.BAR_Y, P.WELL_X
    body = prism_x([(y0, P.CLEAR_Z), (y1, P.CLEAR_Z), (y1, P.BAR_Z), (P.LIP_Y, P.deck_z(P.LIP_Y)), (P.DECK_BACK, P.deck_z(P.DECK_BACK)), (y0, P.deck_z(P.DECK_BACK))], -XI, XI)
    body = body + box(-xw, xw, P.REAR_Y, y0 + P.RIB, P.CLEAR_Z, LOW_TOP)
    inner = P.MOTOR_X - P.MOTOR_REAR_X - P.MOTOR_GAP - P.RIB
    tower = P.REAR_SCREW[0] - P.STRAP_R
    plan = _rect(inner, xw, MOTOR_Y0 - P.RIB, MOTOR_Y1 + P.RIB) + _rect(tower, xw, P.REAR_Y, MOTOR_Y0)
    body = body + bd.Pos(0, 0, LOW_TOP - P.RIB / 2) * bd.extrude(_both(round_notches(plan, P.PLAN_R)), P.COVER_TOP - LOW_TOP + P.RIB / 2)
    half = _cheek() + _hook()
    return ease(body + _front() + half + mirror_x(half), (P.BLEND,))


def _bay(sketch, roof):
    """Cutter for a bay: plan corners rounded, then the edge between walls and roof. `roof` cuts it to height."""
    s = round_notches(round_notches(sketch, P.PLAN_R, notch=False), P.BLEND)
    c = bd.extrude(s, 2 * P.HOUSE_Z + P.HOUSE_R) & roof
    top = [e for e in c.edges() if e.position_at(P.EASY).Z > P.FLOOR_TOP and abs(e.tangent_at(0.5).Z) < 0.9]
    return c.fillet(P.BLEND, top)


def _boss_plan(x, y, wall_x, wall_y=None):
    """A screw boss grown onto the wall beside it (and, near a corner, onto the wall behind it), so no gap is left."""
    r = P.BOSS_R
    s = bd.Pos(x, y) * bd.Circle(r) + _rect(*sorted((x, wall_x)), y - r, y + r)
    return s if wall_y is None else s + _rect(*sorted((x - r if wall_x > x else x + r, wall_x)), *sorted((y, wall_y)))


def _front_bay():
    y0, y1, big = P.WELL_Y + P.RIB, P.BAR_Y - P.WALL, P.HALF_W
    x, y = P.FRONT_SCREW
    bosses = _both(_boss_plan(x, y, big)) + _boss_plan(*P.MID_SCREW_L, -big, y0)
    roof = prism_x([(y0, 0), (y1, 0), (y1, P.deck_z(y1) - P.RIB), (y0, P.deck_z(y0) - P.RIB)], -XI, XI)
    return _over_floor(_rect(-XI, XI, y0, y1), bosses, roof)


def _rear_bay():
    x, y1 = P.WELL_X - P.RIB, P.WELL_Y + P.RIB + P.PLAN_R
    bosses = _both(_boss_plan(*P.REAR_SCREW, P.WELL_X, P.REAR_Y)) + _boss_plan(*P.MID_SCREW, P.WELL_X)
    return _over_floor(_rect(-x, x, BACK_IN, y1), bosses, box(-x, x, P.REAR_Y, y1, 0, LOW_TOP - P.RIB))


def _over_floor(plan, bosses, roof):
    """A bay with screw bosses that hang from its walls and stop above the floor's screw pads."""
    b = P.HALF_W * 2
    pads = _bay(plan, box(-b, b, -b, b, 0, P.CLEAR_Z + P.PAD_T) & roof)
    return _bay(plan - bosses, roof) + pads


def _motor_bay():
    x0 = P.MOTOR_X - P.MOTOR_REAR_X - P.MOTOR_GAP
    return _bay(_rect(x0, P.WELL_X - P.RIB, MOTOR_Y0, MOTOR_Y1), box(x0, P.WELL_X, MOTOR_Y0, MOTOR_Y1, 0, P.COVER_Z))


def _shaft_slot():
    """Open below, so gearmotor and wheel drop in together."""
    x0, x1, r = P.WELL_X - 2 * P.RIB, P.WELL_X + P.RIB / 2, P.SHAFT_HOLE_R
    return box(x0, x1, P.HOUSE_Y - r, P.HOUSE_Y + r, 0, P.AXLE_Z) + rod_x(r, x0, x1, P.HOUSE_Y, P.AXLE_Z)


def _ceiling():
    """Inner ceiling under the plate: hides the wires in front of the servo and beside it."""
    x, y0, y1, z = P.OPEN_X + P.RIB, P.CEILING_Y0, P.CEILING_Y1, P.CEILING_Z
    c = box(-x, x, y0, y1, z, z + P.RIB)
    for s in (-1, 1):
        c = c + _under_deck(y0, y1, *sorted((s * P.OPEN_X, s * x)), z)
    low = P.SERVO_TOP + P.EASY
    return c + box(-x, P.SERVO_X - P.SERVO_L / 2, P.WELL_Y, P.SERVO_Y, low, low + P.RIB) + _under_deck(P.WELL_Y, P.SERVO_Y, -x, -P.OPEN_X, low)


def _hold_downs():
    """Ribs that hang from the deck onto the battery and the switch."""
    b, s = P.BAT_L / 4, P.SW_L / 4
    y0, y1 = P.BAT_Y - P.BAT_W / 2, P.BAT_Y + P.BAT_W / 2
    top = P.BAT_Z + P.BAT_H / 2 + P.EASY
    out = _under_deck(P.SW_Y - P.RIB / 2, P.SW_Y + P.RIB / 2, P.SW_X - s, P.SW_X + s, P.FLOOR_TOP + P.SW_H + P.EASY)
    for x in (P.BAT_X + b, P.BAT_X + b + b / 2):
        out = out + _under_deck(y0, y1, x - P.RIB / 2, x + P.RIB / 2, top)
    return out


def _hinges():
    """The hinge screws run in bosses under the deck."""
    h = rod_x(P.HINGE_BOSS_R, P.OPEN_X, P.HALF_W, P.HINGE_Y, P.HINGE_Z)
    return [h, mirror_x(h)]


def _at_hinge(edge):
    p = edge.position_at(0.5)
    return abs(p.Y - P.HINGE_Y) < P.HINGE_BOSS_R + P.EASY and abs(p.X) > P.OPEN_X


def _at_switch_rib(edge):
    return touches(edge, (P.SW_X, P.SW_Y, P.deck_z(P.SW_Y)), (P.SW_L, P.SW_W, 2 * P.RIB), P.SNUG)


def shell():
    hole = _rect(-P.OPEN_X, P.OPEN_X, P.WELL_Y + P.RIB - P.EASY, P.OPEN_Y)
    opening = bd.extrude(bd.fillet([v for v in hole.vertices() if v.Y > 0], P.PLAN_R), P.HOOK_TIP_Z)
    s = _outer() - _front_bay() - _rear_bay() - opening + _hold_downs() + _hinges()
    for late in (lambda e: _at_hinge(e) and e.position_at(0.5).X > 0, lambda e: _at_hinge(e) and e.position_at(0.5).X < 0, _at_switch_rib):
        s = ease(s, (P.BLEND,), pick=late)
    cut = _motor_bay() + _shaft_slot()
    s = s - cut - mirror_x(cut) + _ceiling()
    return s - rod_x(P.PIN_R - P.PIN_BITE, -P.HALF_W - 1, P.HALF_W + 1, P.HINGE_Y, P.HINGE_Z)


def _outline():
    """Floor plan: wide under the deck, narrow between the wheels."""
    x0, x1 = XI - P.EASY, P.WELL_X - P.RIB - P.EASY
    y0, ym, y1 = BACK_IN + P.EASY, P.WELL_Y + 2 * P.RIB, P.BAR_Y - P.WALL - P.EASY
    s = _rect(-x0, x0, ym, y1) + _rect(-x1, x1, y0, ym)
    return round_notches(round_notches(s, P.PLAN_R + P.EASY, notch=False), P.PLAN_R)


def _frame(x, y, length, width, top, sides):
    """Low ribs round a part's footprint; `sides` names the edges that get one."""
    hx, hy, z, t = length / 2 + P.SNUG, width / 2 + P.SNUG, P.FLOOR_TOP - P.SNUG, P.RIB
    ribs = {"left": (x - hx - t, x - hx, y - hy / 2, y + hy / 2), "right": (x + hx, x + hx + t, y - hy / 2, y + hy / 2),
            "back": (x - hx / 2, x + hx / 2, y - hy - t, y - hy), "front": (x - hx / 2, x + hx / 2, y + hy, y + hy + t)}
    return [box(*ribs[s], z, top) for s in sides]


def _pads():
    return [rod_z(P.PAD_R, P.CLEAR_Z, P.CLEAR_Z + P.PAD_T, *at) for at in P.FLOOR_SCREWS.values()]


def _in_a_seat(edge):
    """Edges against a bought part stay square, or it would not sit down."""
    seats = [((P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (P.SERVO_L, P.SERVO_H, P.SERVO_T)), ((P.SERVO_X, P.EAR_Y, P.SERVO_Z), (P.EAR_L, P.EAR_T, P.SERVO_T)),
             ((P.BAT_X, P.BAT_Y, P.BAT_Z), (P.BAT_L, P.BAT_W, P.BAT_H)), ((P.SW_X, P.SW_Y, P.FLOOR_TOP + P.SW_H / 2), (P.SW_L, P.SW_W, P.SW_H)),
             ((0, P.RX_Y, P.RX_Z), (P.RX_L, P.RX_W, P.RX_H))]
    return any(touches(edge, at, size, P.SNUG + P.EASY) for at, size in seats)


def _posts():
    """Posts before and behind both servo ears, and one under each gearmotor."""
    z, mid, half = P.FLOOR_TOP - P.SNUG, (P.SERVO_L + P.EAR_L) / 4, (P.EAR_L - P.SERVO_L) / 4 - P.SNUG
    back, front = P.EAR_Y - P.EAR_T / 2 - P.SNUG - P.RIB, P.EAR_Y + P.EAR_T / 2 + P.SNUG
    out = [box(P.SERVO_X + s * mid - half, P.SERVO_X + s * mid + half, y, y + P.RIB, z, P.SERVO_Z + P.BLEND) for s in (-1, 1) for y in (back, front)]
    x = P.RX_L / 2 + P.RIB / 2
    return out + [box(*sorted((s * x, s * (x + P.BOSS_R))), P.HOUSE_Y - P.RIB, P.HOUSE_Y + P.RIB, z, P.AXLE_Z - P.MOTOR_H / 2) for s in (-1, 1)]


def floor():
    f = bd.Pos(0, 0, P.CLEAR_Z) * bd.extrude(_outline(), P.FLOOR_T)
    battery = _frame(P.BAT_X, P.BAT_Y - P.BAT_W / 4, P.BAT_L, P.BAT_W / 2, P.BAT_Z, ("left",)) + _frame(P.BAT_X - P.BAT_L / 4, P.BAT_Y, P.BAT_L / 2, P.BAT_W, P.BAT_Z, ("front",))
    room = bd.Rectangle(P.SW_L + 2 * P.SNUG, P.SW_W + 2 * P.SNUG)
    ring = bd.offset(room, P.RIB, kind=bd.Kind.ARC) - room
    switch = bd.Pos(P.SW_X, P.SW_Y, P.FLOOR_TOP - P.EASY) * bd.extrude(ring, P.SW_H / 2)
    for b in _pads() + _posts() + battery + [switch]:
        f = f + b
    f = ease(f, (P.BLEND,), pick=lambda e: not _in_a_seat(e))
    x0, half = P.SW_X - P.SW_L / 2, P.SW_W / 2
    return f - box(x0 - P.EASY, x0 + P.SW_L * SLIDER_WINDOW, P.SW_Y - half - P.EASY, P.SW_Y + half + P.EASY, 0, P.FLOOR_TOP)      # the slider is reached from below


def strap():
    """Upright on the back face of the two towers."""
    bar = bd.SlotCenterToCenter(2 * P.REAR_SCREW[0], 2 * P.STRAP_R)
    return bd.extrude(bd.Plane(origin=(0, P.REAR_Y, P.STRAP_Z), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * bar, P.STRAP_T)


def label():
    """ON sticker on the cover over the right gearmotor."""
    return bd.Pos(P.LABEL_X, P.HOUSE_Y, P.COVER_TOP + P.LABEL_T / 2) * bd.Box(P.LABEL_W, P.LABEL_L, P.LABEL_T)
