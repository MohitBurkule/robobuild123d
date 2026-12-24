"""Printed body: tub, two side lids and the centre plate with the arm pivot blocks."""

from . import params as P
from .fasteners import NUT_POCKET_AF, table
from .hardware import hexagon
from .shapes import box, common, cut, fuse, rod, yz

SIDES = (1, -1)
IN = P.BODY_HW - P.WALL            # inner face of the side walls


def _span(a, c):
    return (a, c) if a < c else (c, a)


def _shell():
    w = P.WALL
    outer = box((-P.BODY_HW, P.BODY_HW), (P.BODY_Y0, P.BODY_Y1), (P.BODY_Z0, P.DECK_Z))
    room = box((-IN, IN), (P.NOTCH_Y + w, P.BODY_Y1 - w), (P.FLOOR_Z, P.LID_Z))
    wells = [box(_span(s * IN, s * (P.NOTCH_HW + w)), (P.BODY_Y0 + w, P.NOTCH_Y + w + 1), (P.FLOOR_Z, P.LID_Z)) for s in SIDES]
    slot = box((-P.NOTCH_HW, P.NOTCH_HW), (P.BODY_Y0 - 1, P.NOTCH_Y), (0, P.LID_Z))
    return cut(outer, room, *wells, slot)


def _lid_posts():
    """A post under every lid screw, tied to the nearest wall; the front ones hang so wires pass below."""
    r, out = P.BOSS_R, []
    for s in table(P.BUILDS["main"]):
        if s.into != "tub" or s.axis != P.DOWN:
            continue
        x, y = s.at[:2]
        low = P.BODY_Z0
        if y > P.FRONT_ZONE:
            low = P.POST_Z
            foot = [(y, low), (P.BODY_Y1, low - (P.BODY_Y1 - y)), (P.BODY_Y1, P.DECK_Z), (y, P.DECK_Z)]
            out.append(yz(foot, x - r, x + r))
        elif y < P.BODY_Y0 + P.LID_EDGE + 1:
            out.append(box((x - r, x + r), (P.BODY_Y0, y), (low, P.DECK_Z)))
        elif abs(x) > P.BODY_HW - 2 * r:
            out.append(box(_span(x, x / abs(x) * P.BODY_HW), (y - r, y + r), (low, P.DECK_Z)))
        elif x > 0:
            out.append(box((x - r, x + r), (P.NOTCH_Y, y), (low, P.DECK_Z)))
        out.append(rod(r, (x, y, low), (0, 0, 1), P.DECK_Z - low))
    return out


def _motor_cradle(s):
    y, z = -P.AXLE_Y, P.AXLE_Z
    tail = s * (P.MOTOR_X + P.MOTOR_TAIL - P.FIT)
    under = z - P.MOTOR_H / 2 - P.FIT
    return [box(_span(tail + s * P.WALL, s * IN), (y - P.PAD_HW, y + P.PAD_HW), (P.BODY_Z0, under)),
            box(_span(tail, tail - s * P.WALL), (y - P.PAD_HW, y + P.PAD_HW), (P.BODY_Z0, z - P.TERMINAL_CLEAR))]


def _idler_boss(s):
    """Boss that takes the idler screw thread, with the outside collar the wheel runs against."""
    y, z, x = P.AXLE_Y, P.AXLE_Z, s * P.AXLE_BOSS_X
    return [rod(P.AXLE_BOSS_R, (x, y, z), (s, 0, 0), P.BODY_HW - P.AXLE_BOSS_X), box(_span(x, s * IN), (y - P.RIB / 2, y + P.RIB / 2), (P.BODY_Z0, z))]


def _servo_seat():
    """Two ribs under the case; the ears drop between slotted cheeks."""
    x, y, z = P.SERVO_AT
    out = []
    for s in SIDES:
        out.append(box((x - P.SERVO_RIB_HL, x + P.SERVO_RIB_HL), _span(y + s * P.SERVO_RIB_Y[0], y + s * P.SERVO_RIB_Y[1]), (P.BODY_Z0, z - P.SERVO_HW - P.FIT)))
        for t in SIDES:
            face = x + P.EAR_X + t * (P.EAR_T / 2 + P.FIT)
            out.append(box(_span(face, face + t * P.RIB), _span(y + s * P.EAR_Y[0], y + s * P.EAR_Y[1]), (P.BODY_Z0, z + P.CHEEK_UP)))
    return out


def _battery_fence():
    x, y, _ = P.BATT_AT
    hw, hl, f = P.BATT_W / 2 + 0.5 * P.PLAY, P.BATT_L / 2 + 0.5 * P.PLAY, P.RIB
    top = P.FLOOR_Z + P.FENCE_H
    out = [box((side, side + f), (y + a, y + c), (P.BODY_Z0, top)) for side in (x - hw - f, x + hw) for a, c in P.FENCE_Y]
    ends = ((y - hl - f, y - hl), (y + hl, P.BODY_Y1 - P.WALL))
    return out + [box(P.BATT_STOP_X, (a, c), (P.BODY_Z0, P.FLOOR_Z + P.FENCE_H / 2)) for a, c in ends]


def _board_guides():
    """The receiver/ESC board stands on edge between two short ribs and the servo case."""
    x, y, _ = P.RXESC_AT
    a, c = P.RXESC_T / 2 + P.FIT, P.RXESC_L / 2
    low = P.FLOOR_Z + P.GUIDE_H
    ribs = [box((x + d, x + d + P.RIB), (y + a, P.BODY_Y1 - 1), (P.BODY_Z0, low)) for d in (-c / 2, c / 2)]
    return ribs + [box((x - c + P.RIB, x - c + 2 * P.RIB), (y - a - P.RIB, y - a), (P.BODY_Z0, low))]


def tub():
    keep = box((-P.BODY_HW, P.BODY_HW), (P.BODY_Y0, P.BODY_Y1), (P.BODY_Z0, P.DECK_Z))
    ribs = _lid_posts() + _servo_seat() + _battery_fence() + _board_guides()
    out, c = [], P.FIT
    for s in SIDES:
        ribs += _motor_cradle(s) + _idler_boss(s)
        ribs += [rod(P.INSERT_BOSS_R, (s * x, P.BODY_Y1, z), (0, -1, 0), P.INSERT_BOSS_L) for x, z in P.FACE_SCREWS]
        y, z = -P.AXLE_Y, P.AXLE_Z
        # clear pocket for the gearmotor; its shaft boss drops down a slot that the lid tab closes
        out.append(box(_span(s * (P.MOTOR_X + P.MOTOR_TAIL - c), s * IN), (y - P.MOTOR_W / 2 - c, y + P.MOTOR_W / 2 + c), (z - P.MOTOR_H / 2 - c, P.LID_Z)))
        out.append(box(_span(s * (P.MOTOR_X + P.MOTOR_TAIL - P.TERMINAL_L - c), s * IN), (y - P.MOTOR_W / 2 - c, y + P.MOTOR_W / 2 + c), (z - P.TERMINAL_CLEAR, P.LID_Z)))
        out.append(rod(P.SHAFT_SLOT, (s * (IN - 1), y, z), (s, 0, 0), 2 * P.WALL))
        out.append(box(_span(s * (IN - 1), s * (P.BODY_HW + 1)), (y - P.SHAFT_SLOT, y + P.SHAFT_SLOT), (z, P.LID_Z)))
    x, y, z = P.RXESC_AT
    out.append(box((-IN - P.RXESC_WIRE, -IN), (y - P.RXESC_T / 2, y + P.RXESC_T / 2), (P.FLOOR_Z, 2 * z - P.FLOOR_Z)))
    body = cut(fuse(_shell(), *[common(r, keep) for r in ribs]), *out)
    return fuse(body, *[rod(P.COLLAR_R, (s * IN, P.AXLE_Y, P.AXLE_Z), (s, 0, 0), P.COLLAR_X - IN) for s in SIDES])


def _switch_seat(s):
    """Raised frame round the switch with screw bosses below; the flange lies in it."""
    x, y, z = P.SWITCH_AT
    around = lambda hx, hy, z0, z1: box((x - hx, x + hx), (y - hy, y + hy), (z0, z1))
    w, ledge = P.SWITCH_FRAME, z + P.SWITCH_FLANGE_Z
    s = fuse(s, around(P.SWITCH_HW + w, P.SWITCH_HL + w, P.DECK_Z, ledge + w),
             *[rod(P.BOSS_R, (x, y + d, P.DECK_Z), (0, 0, -1), P.SWITCH_BOSS) for d in P.SWITCH_SCREWS])
    return cut(s, around(P.SWITCH_HW, P.SWITCH_HL, ledge, P.LID_Z + 2 * w), around(P.SWITCH_HW, P.SWITCH_BODY_HL, 0, P.LID_Z + 2 * w))


def lid(side):
    x0, x1 = (P.PLATE_X1 + P.SEAM, P.BODY_HW) if side > 0 else (-P.BODY_HW, P.PLATE_X0 - P.SEAM)
    y, over = -P.AXLE_Y, P.AXLE_Z + P.MOTOR_H / 2 + P.FIT
    s = fuse(box((x0, x1), (P.BODY_Y0, P.BODY_Y1), (P.DECK_Z, P.LID_Z)),
             box(_span(side * P.MOTOR_RIB_X[0], side * P.MOTOR_RIB_X[1]), (y - 1, y + 1), (over, P.DECK_Z)),
             box(_span(side * (IN + P.FIT), side * P.BODY_HW), (y - P.SHAFT_SLOT + P.FIT, y + P.SHAFT_SLOT - P.FIT), (P.AXLE_Z + P.SHAFT_SLOT + P.FIT, P.DECK_Z)))
    # rear strip beside the arm slot, behind the centre plate
    s = fuse(s, box(_span(side * P.NOTCH_HW, side * P.LID_REAR_X), (P.BODY_Y0, P.NOTCH_Y - P.SEAM), (P.DECK_Z, P.LID_Z)))
    if side < 0:
        return fuse(s, box(P.SERVO_RIB[:2], P.SERVO_RIB[2:], (P.SERVO_AT[2] + P.SERVO_HW + P.FIT, P.DECK_Z)))
    press = box(P.BATT_RIB[:2], P.BATT_RIB[2:], (P.BATT_AT[2] + P.BATT_H / 2 + P.PLAY / 2, P.DECK_Z))
    return _switch_seat(fuse(s, press))


def hub_plate():
    s = box((P.PLATE_X0, P.PLATE_X1), (P.NOTCH_Y, P.BODY_Y1), (P.DECK_Z, P.LID_Z))
    r, f, y = P.BEAR_R, P.BEAR_FOOT, P.ARM_Y
    half = [(r + f, P.DECK_Z), (r + f, P.LID_Z + f), (r, P.LID_Z + 2 * f), (r, P.ARM_Z)]
    foot = [(y - a, z) for a, z in half] + [(y + a, z) for a, z in reversed(half)]
    for a, c in ((P.BEAR_X0, P.BEAR_X1), (-P.BEAR_X1, -P.BEAR_X0)):
        s = fuse(s, yz(foot, a, c), rod(r, (a, y, P.ARM_Z), (1, 0, 0), c - a))
    hw = P.GEAR_SLOT_HW
    curtain = box((hw, hw + P.RIB), P.CURTAIN_Y, (P.BATT_AT[2] + P.BATT_H / 2 + P.PLAY / 2, P.DECK_Z))
    s = cut(fuse(s, curtain), box((-hw, hw), P.GEAR_SLOT_Y, (0, P.LID_Z + 1)), rod(P.LEAD_HOLE_R, (*P.LEAD_HOLE, 0), (0, 0, 1), P.ARM_Z))
    return cut(s, hexagon(NUT_POCKET_AF, (P.BEAR_X1 - P.PIVOT_NUT_T, y, P.ARM_Z), (1, 0, 0), 2 * P.PIVOT_NUT_T))
