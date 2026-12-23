"""The blue shell (cheeks, deck, prongs, hooks, wheel wells in one print), its floor and the black rear strap."""
import build123d as bd

from smashie.shapes import box, ease, mirror_x, rod_x, rod_z, round_notches, sheet_yz, side

from . import params as P

BACK_IN = P.REAR_Y + P.RIB


def _cheek():
    """Side view: flat bottom, straight top edge, round wheel housing."""
    front = [(P.BAR_Y, P.CLEAR_Z), (P.BAR_Y, P.BAR_Z), (P.LIP_Y, P.lip_z(P.LIP_Y) - P.LIP), (P.LIP_Y - P.LIP, P.lip_z(P.LIP_Y - P.LIP))]
    house = bd.Pos(P.HOUSE_Y, P.CLEAR_Z + P.HOUSE_R) * bd.Circle(P.HOUSE_R)
    top = P.lip_z(P.DECK_BACK)
    body = bd.make_face(bd.Polyline(*front, (P.DECK_BACK, top), (P.HOUSE_Y, P.CLEAR_Z + 2 * P.HOUSE_R), (P.HOUSE_Y, P.CLEAR_Z), close=True))
    slot = bd.Pos(P.HOUSE_Y, P.AXLE_Z - P.RUN) * bd.Rectangle(P.SLOT_W, P.SLOT_H)
    return sheet_yz(body + house - bd.fillet(slot.vertices(), P.SLOT_W / 2 - P.SNUG), P.HALF_W - P.WALL, P.HALF_W, 0, 0)


def _prong():
    p = side([(P.BAR_Y - P.WALL, P.CLEAR_Z), (P.TIP_Y, 0), (P.TIP_Y, P.TIP_Z), (P.BAR_Y, P.BAR_Z), (P.BAR_Y - P.WALL, P.BAR_Z)], P.PRONG_IN, P.HALF_W)
    corner = bd.make_face(bd.Polyline((P.HALF_W, P.TIP_Y), (P.HALF_W, P.TIP_Y - P.TIP_CUT), (P.HALF_W - P.TIP_CUT, P.TIP_Y), close=True))
    return p - bd.extrude(corner, P.BAR_Z)


def _hook():
    """Strip that rises from the deck in front of the wheel and curls forward over it."""
    ry, rz = P.HOOK_TIP_Y - P.HOOK_ROOT_Y, P.HOOK_TIP_Z - P.deck_z(P.HOOK_ROOT_Y)
    ring = bd.Ellipse(ry, rz) - bd.Ellipse(ry - P.HOOK_T, rz - P.HOOK_T)
    quarter = ring & bd.Pos(-ry / 2, rz / 2) * bd.Rectangle(ry, rz)
    foot = bd.Pos(-ry + P.HOOK_T / 2, -P.RIB / 2) * bd.Rectangle(P.HOOK_T, P.RIB)
    return sheet_yz(quarter + foot, P.HOOK_X0, P.HOOK_X1, P.HOOK_TIP_Y, P.deck_z(P.HOOK_ROOT_Y))


def _deck():
    y0, y1 = P.DECK_BACK, P.BAR_Y
    d = side([(y0, P.deck_z(y0)), (y1, P.deck_z(y1)), (y1, P.deck_z(y1) - P.RIB), (y0, P.deck_z(y0) - P.RIB)], -P.HALF_W + P.WALL, P.HALF_W - P.WALL)
    bar = side([(P.OPEN_Y, P.CLEAR_Z), (y1, P.CLEAR_Z), (y1, P.BAR_Z), (P.LIP_Y, P.deck_z(P.LIP_Y)), (P.OPEN_Y, P.deck_z(P.OPEN_Y))], -P.HALF_W + P.WALL, P.HALF_W - P.WALL)
    return d + bar - box(-P.OPEN_X, P.OPEN_X, y0 - 1, P.OPEN_Y, 0, P.HOOK_TIP_Z)


def _boss(x, y, top):
    return rod_z(x, y, P.FLOOR_TOP, top, P.BOSS_R)


def _well():
    """Inner wall beside the wheel with an open slot, so gearmotor and wheel drop in together from below."""
    xi, h = P.WELL_X - P.RIB, P.deck_z(P.DECK_BACK) - P.RIB / 2
    front = box(xi, P.HALF_W - P.WALL, P.WELL_Y, P.WELL_Y + P.RIB, P.CLEAR_Z, h)
    wall = side([(P.REAR_Y, P.CLEAR_Z), (P.WELL_Y + P.RIB, P.CLEAR_Z), (P.WELL_Y + P.RIB, h), (P.HOUSE_Y + P.MOTOR_W, P.COVER_TOP), (P.REAR_Y, P.COVER_TOP)], xi, P.WELL_X)
    slot = box(0, P.HALF_W, P.HOUSE_Y - P.SHAFT_HOLE_R, P.HOUSE_Y + P.SHAFT_HOLE_R, 0, P.AXLE_Z) + rod_x(0, P.HALF_W, P.HOUSE_Y, P.AXLE_Z, P.SHAFT_HOLE_R)
    return front + wall - (slot & box(0, P.WELL_X + 1, P.REAR_Y, 0, 0, P.COVER_TOP))


def _motor_stops():
    """Ribs under the cover that box the gearmotor's top half."""
    z0, w, x1 = P.AXLE_Z + 1, P.MOTOR_W / 2 + P.SNUG, P.WELL_X - P.RIB
    rear = P.MOTOR_X - P.MOTOR_REAR_X - P.SNUG
    s = box(rear - P.RIB, rear, P.HOUSE_Y - w, P.HOUSE_Y + w, z0 + 1, P.COVER_Z)
    return s + box(rear - P.RIB, x1, P.HOUSE_Y + w, P.HOUSE_Y + w + P.RIB, z0, P.COVER_Z) + box(rear - P.RIB, x1, P.HOUSE_Y - w - P.RIB, P.HOUSE_Y - w, z0, P.COVER_Z)


def _half():
    h = _cheek() + _prong() + _hook() + _well() + _motor_stops()
    (fx, fy), (mx, my), (rx, ry) = P.FRONT_SCREW, P.MID_SCREW, P.REAR_SCREW
    h = h + _boss(fx, fy, P.deck_z(fy) - P.RIB / 2) + _boss(mx, my, P.COVER_TOP) + _boss(rx, ry, P.COVER_TOP)
    return h + rod_x(P.OPEN_X, P.HALF_W, P.HINGE_Y, P.HINGE_Z, P.HINGE_BOSS_R)


def shell():
    x = P.WELL_X - P.RIB / 2
    cover = box(-x, x, P.REAR_Y, P.HOUSE_Y + P.MOTOR_W / 2 + P.SNUG + P.RIB, P.COVER_Z, P.COVER_TOP)
    rear = box(-x, x, P.REAR_Y, BACK_IN, P.CLEAR_Z, P.COVER_TOP)
    beam = box(-x, x, P.MID_SCREW[1] - P.BOSS_R, P.MID_SCREW[1] + P.BOSS_R, P.SERVO_TOP + P.SNUG, P.SERVO_TOP + P.SNUG + P.RIB)
    h = _half()
    return _deck() + cover + rear + beam + h + mirror_x(h)


def _outline():
    """Floor plan: wide under the deck, narrow between the wheels."""
    x0, x1 = P.HALF_W - P.WALL - P.SNUG, P.WELL_X - P.RIB - P.SNUG
    y0, ym, y1 = BACK_IN + P.SNUG, P.WELL_Y + P.RIB + P.SNUG, P.OPEN_Y - P.SNUG
    wide = bd.Pos(0, (ym + y1) / 2) * bd.Rectangle(2 * x0, y1 - ym)
    return round_notches(wide + bd.Pos(0, (y0 + ym) / 2) * bd.Rectangle(2 * x1, ym - y0), P.BLEND)


def floor():
    f = bd.Pos(0, 0, P.CLEAR_Z) * bd.extrude(_outline(), P.FLOOR_T)
    z, half = P.FLOOR_TOP - P.SNUG, P.MOTOR_W / 2
    ear0, ear1 = P.EAR_Y - P.EAR_T / 2 - P.SNUG, P.EAR_Y + P.EAR_T / 2 + P.SNUG
    for s in (-1, 1):
        inner, outer = sorted((P.SERVO_X + s * (P.SERVO_L / 2 + P.SNUG), P.SERVO_X + s * P.EAR_L / 2))
        f = f + box(inner, outer, ear0 - P.RIB, ear0, z, P.SERVO_Z + P.BLEND) + box(inner, outer, ear1, ear1 + P.RIB, z, P.SERVO_Z + P.BLEND)
        x0, x1 = sorted((s * (P.RX_L / 2 + P.RIB), s * (P.REAR_SCREW[0] + P.BOSS_R - P.RIB)))
        f = f + box(x0, x1, P.HOUSE_Y - half + 1, P.HOUSE_Y + half - 1, z, P.AXLE_Z - P.MOTOR_H / 2 - P.SNUG / 2)      # under the gearmotors
        y = P.BAT_Y + s * (P.BAT_W / 2 + P.SNUG)
        f = f + box(P.BAT_X, P.BAT_X + P.BAT_L / 4, *sorted((y, y + s * P.RIB)), z, P.BAT_Z)
        y = P.SW_Y + s * (P.SW_W / 2 + P.SNUG)
        f = f + box(P.SW_X - P.SW_L / 2, P.SW_X + P.SW_L / 2, *sorted((y, y + s * P.RIB)), z, P.FLOOR_TOP + P.SW_H)
        x = P.SW_X + s * (P.SW_L / 2 + P.SNUG)
        f = f + box(*sorted((x, x + s * P.RIB)), P.SW_Y - P.SW_W / 2, P.SW_Y + P.SW_W / 2, z, P.FLOOR_TOP + P.SW_H / 2)
    left = P.BAT_X - P.BAT_L / 2 - P.SNUG
    f = f + box(left - P.RIB, left, P.BAT_Y - P.BAT_W / 4, P.BAT_Y + P.BAT_W / 4, z, P.BAT_Z)

    return f - box(P.SW_X - P.SW_L / 4, P.SW_X + P.SW_L / 4, P.SW_Y - P.RIB, P.SW_Y + P.RIB, 0, P.FLOOR_TOP + 1)      # the slider is reached from below


def strap():
    y, r = P.REAR_SCREW[1], P.BOSS_R
    bar = bd.Pos(0, y) * bd.SlotCenterToCenter(2 * P.REAR_SCREW[0], 2 * r)
    return bd.Pos(0, 0, P.COVER_TOP) * bd.extrude(bar, P.STRAP_T)
