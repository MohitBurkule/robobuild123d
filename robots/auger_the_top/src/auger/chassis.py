"""Printed tub (body, wheel guards, fork bosses) and the deck with its raised servo box."""

import build123d as bd

from . import params as P
from .geo import EPS, box, cyl, cyl_x, mirrored, one, span, stadium_x

SIDES = (1, -1)
IN = P.X_WELL - P.WALL                  # inner half width of the electronics bay
WELL_Y0 = P.AXLE_Y - P.WHEEL_R - P.TREAD_GAP
WELL_Y1 = P.AXLE_Y + P.WHEEL_R + P.TREAD_GAP
SLOT = P.FORK_T / 2 + P.FORK_SIDE       # half width of a fork slot


def _fork_slot(x):
    """Slot of one fork with a round roof and a round back, so it has no sharp inside corner."""
    back, roof = P.FORK_SLOT_Y, P.FORK_SLOT_ROOF
    return [box(*span(x, 2 * SLOT), back, P.FAR, 0, roof), cyl(SLOT, P.FAR, (x, back, roof), (0, 1, 0)),
            cyl(SLOT, roof, (x, back, 0), (0, 0, 1)), bd.Solid.make_sphere(SLOT, bd.Plane((x, back, roof)), -90, 90)]


CAN_END = P.MOTOR_X + P.GM_BACK
SADDLES = (CAN_END + P.SADDLE_BACK, IN - P.SADDLE_FRONT)
HOLDS = (SADDLES[0], SADDLES[1] - P.HOLD_BACK)
CHEEK_Y = P.GM_Y / 2 + P.FIT
BAT_X, BAT_Y, BAT_Z = P.BAT[0] / 2 + P.FIT, P.BAT[1] / 2 + P.FIT, P.BAT[2] / 2
RX_X, RX_Y, RX_Z = P.RX[0] / 2 + P.SNUG, P.RX[1] / 2 + P.SNUG, P.RX[2] / 2
ESC_X, ESC_Y, ESC_Z = P.ESC[1] / 2 + P.SNUG, P.ESC[0] / 2 + P.SNUG, P.ESC[2] / 2   # board turned 90 deg
FIN = P.RIB / 2                         # half a rib


# --- tub ----------------------------------------------------------------------------------------------------------
def _boss(x):
    return stadium_x(P.BOSS_ROOT_Y, P.BOSS_Y, P.BOSS_Z, P.BOSS_R, *span(x, P.BOSS_W))


def _half_shell():
    """Right half of the outside: body, end cap, two bosses."""
    s = box(0, P.X_CAP_IN, P.Y_REAR, P.Y_FRONT, P.Z_BOT, P.Z_RIM)
    cap = stadium_x(P.CAP_Y0 + P.BOSS_R, P.BOSS_Y, P.BOSS_Z, P.BOSS_R, P.X_CAP_IN, P.X_CAP)
    s = s.fuse(cap, *[_boss(x) for x in P.FORK_X])
    # the deck lies on the body: no boss or cap stands above the rim inside the deck's outline
    s = s.cut(box(-1, P.X_CAP_IN, -P.FAR, P.Y_FRONT + P.RIM_STEP, P.Z_RIM, P.FAR)).clean()
    return s.fillet(P.CAP_EDGE_R, [e for e in s.edges() if abs(e.center().X - P.X_CAP) < P.MERGE])


def _side_cuts(sx):
    """Wheel pocket, open-top shaft slot and the fork slots of one side."""
    out = [box(sx * P.X_WELL, sx * P.X_CAP_IN, WELL_Y0, WELL_Y1, 0, P.FAR),
           cyl_x(P.SHAFT_SLOT_R, sx * (IN - 1), sx * (P.X_WELL + 1), P.AXLE_Y, P.AXLE_Z),
           box(sx * (IN - 1), sx * (P.X_WELL + 1), *span(P.AXLE_Y, 2 * P.SHAFT_SLOT_R), P.AXLE_Z, P.FAR)]
    for x in P.FORK_X:
        out += _fork_slot(sx * x)
    return out


def _motor_saddle(sx):
    seat = P.AXLE_Z - P.GM_Z / 2 - P.TOUCH
    out = []
    for x in SADDLES:
        xs = sx * x, sx * (x + P.SADDLE_W)
        out.append(box(*xs, *span(P.AXLE_Y, 2 * (CHEEK_Y + P.RIB)), P.Z_IN, seat))
        out += [box(*xs, P.AXLE_Y + s * CHEEK_Y, P.AXLE_Y + s * (CHEEK_Y + P.RIB), P.Z_IN, P.AXLE_Z + P.SADDLE_WALL_H)
                for s in SIDES]
    out.append(box(sx * (CAN_END - P.SNUG), sx * (CAN_END - P.SNUG - P.RIB), P.AXLE_Y + P.STOP_IN, P.AXLE_Y + CHEEK_Y,
                   P.Z_IN, P.AXLE_Z + P.STOP_H))
    return out


def _battery_ribs(sx):
    front, rear = P.Y_FRONT - P.WALL, P.BAT_AT[1] - BAT_Y
    length, rise = P.BAT_RIB
    return [box(sx * BAT_X, sx * (BAT_X + P.RIB), front - length, front + P.MERGE, P.Z_IN, P.BAT_AT[2] + rise),
            box(*[sx * x for x in P.BAT_BACK_X], rear, rear - P.RIB, P.Z_IN, P.BAT_AT[2])]


def _deck_posts(sx):
    """Square posts under the deck screws, grown into the side wall and the front or rear one."""
    out = []
    for x, y in P.DECK_SCREWS:
        wall = P.Y_FRONT - P.WALL if y > 0 else P.Y_REAR + P.WALL
        toward = 1 if y > 0 else -1
        out.append(box(sx * (x - P.DECK_POST), sx * (IN + P.MERGE), y - toward * P.DECK_POST, wall + toward * P.MERGE, P.Z_IN, P.Z_RIM))
    return out


def _switch_post(sx):
    x0, x1, depth, half = P.SWITCH_POST
    return box(sx * x0, sx * x1, P.Y_REAR + P.MERGE, P.Y_REAR + depth, P.Z_IN, P.SWITCH_Z + half)


def _esc_tray():
    """Low ribs round the weapon speed controller."""
    ex, ey, _ = P.ESC_AT
    top = P.Z_IN + P.ESC_TRAY_H
    y0, y1 = (ey + y for y in P.ESC_SIDE_Y)
    out = [box(ex + a * ESC_X, ex + a * (ESC_X + P.RIB), y0, y1, P.Z_IN, top) for a in SIDES]
    return out + [box(*span(ex - a * P.ESC_END_X, P.RIB), ey + a * ESC_Y, ey + a * (ESC_Y + P.RIB), P.Z_IN, top) for a in SIDES]


def _switch_hole():
    width, height = P.SWITCH_BODY
    s = box(*span(0, width), -P.FAR, P.Y_REAR + P.WALL + P.SWITCH_POST[2], *span(P.SWITCH_Z, height))
    return s.fillet(P.ROUND, s.edges().filter_by(bd.Axis.Y))


def tub():
    s = _half_shell()
    s = s.fuse(mirrored(s)).clean()
    bay = box(-IN, IN, P.Y_REAR + P.WALL, P.Y_FRONT - P.WALL, P.Z_IN, P.FAR)
    s = s.cut(bay, *[c for sx in SIDES for c in _side_cuts(sx)])
    keep = _esc_tray()
    for sx in SIDES:
        keep += [*_deck_posts(sx), *_motor_saddle(sx), *_battery_ribs(sx), _switch_post(sx)]
    # the deck screws' pilot holes run right through the posts, so they have no blind end
    pilots = [cyl(P.PILOT_R, P.Z_RIM, (sx * x, y, 0), (0, 0, 1)) for sx in SIDES for x, y in P.DECK_SCREWS]
    return one(s.fuse(*keep).cut(_switch_hole(), *pilots))


# --- deck ---------------------------------------------------------------------------------------------------------
def _servo_box():
    s = box(P.BOX_X0, P.BOX_X1, P.BOX_Y0, P.BOX_Y1, P.Z_DECK - P.MERGE, P.BOX_Z1)
    s = s.fillet(P.BOX_CORNER_R, s.edges().filter_by(bd.Axis.Z))
    return s.fillet(P.BOX_TOP_R, s.faces().sort_by(bd.Axis.Z)[-1].edges())


def _round_bar(*bounds):
    """Pocket tool along x with its long edges rounded."""
    s = box(*bounds)
    return s.fillet(P.ROUND, s.edges().filter_by(bd.Axis.X))


def _servo_cuts():
    """Pocket for body and ears from the left, room for the leads behind and below, down through the deck."""
    w, sy, sz = P.BOX_WALL, P.SERVO_Y, P.PIVOT_Z
    back = P.EAR_X + P.EAR_T / 2
    gap = 2 * P.SERVO_FIT
    body_y, body_z = span(sy, P.SERVO_L + gap), span(sz, P.SERVO_W + gap)
    under_x = P.BOX_X0 + w, P.BOX_X1 - w
    low, high = body_y[0] + P.SERVO_LEDGE, body_y[1] - P.SERVO_LEDGE
    y0, y1, z0, z1 = P.LEAD_HOLE
    room = box(back + P.EAR_BOSS, under_x[1], P.BOX_Y0 + w, P.BOX_Y1 - w, P.Z_DECK, P.BOX_Z1 - w)
    return [room.fillet(P.ROUND, room.edges()),
            box(*under_x, low, high, P.Z_DECK, sz),
            box(*under_x, low, P.BAT_AT[1] - P.BAT[1] / 2, P.Z_RIM - 1, P.Z_DECK + 1),
            box(P.BOX_X0 - 1, under_x[0] + 1, y0, y1, z0, z1),
            _round_bar(P.BOX_X0 - 1, under_x[1] - P.SERVO_WALL, *body_y, *body_z),
            _round_bar(P.BOX_X0 - 1, back, *span(sy, P.EAR_L + 2 * P.EAR_END), *body_z)]


def _hold_downs():
    """Ribs under the deck: gearmotors, pack, both boards."""
    top = P.Z_RIM + P.MERGE
    motor, pack = P.AXLE_Z + P.GM_Z / 2 + P.TOUCH, P.BAT_AT[2] + BAT_Z + P.TOUCH
    rx_y, rx_z = P.RX_AT[1:]
    out = []
    for a in SIDES:
        out += [box(a * x, a * (x + P.SADDLE_W), *span(P.AXLE_Y, P.MOTOR_HOLD_L), motor, top) for x in HOLDS]
        out.append(box(*[a * x for x in P.BAT_HOLD_X], *[P.BAT_AT[1] + y for y in P.BAT_HOLD_Y], pack, top))
        out.append(box(*[a * x for x in P.RX_HOLD_X], *[rx_y + y for y in P.RX_HOLD_Y], rx_z + RX_Z + P.SNUG, top))
        out.append(box(a * RX_X, a * (RX_X + P.RIB), *span(rx_y, P.RX_SIDE_L), rx_z - 1, top))
        out.append(box(*[a * x for x in P.RX_STOP_X], rx_y - RX_Y, rx_y - RX_Y - P.RIB, rx_z - 1, top))
    ex, ey, ez = P.ESC_AT
    w, y0, y1 = P.ESC_HOLD
    out.append(box(*span(ex, w), ey + y0, ey + y1, ez + ESC_Z + P.SNUG, top))
    return out


def deck():
    """Deck plate, servo box open to the left for the servo, idler boss for the right arm plate."""
    s = box(-P.X_WELL, P.X_WELL, P.Y_REAR, P.Y_FRONT, P.Z_RIM, P.Z_DECK)
    s = one(s.fuse(_servo_box()))
    foot = [e for e in s.edges() if abs(e.center().Z - P.Z_DECK) < EPS and abs(e.center().X) < P.X_WELL - 1
            and P.Y_REAR + 1 < e.center().Y < P.Y_FRONT - EPS]
    s = s.fillet(P.BOX_FOOT_R, foot).cut(*_servo_cuts())
    at = P.PIVOT_Y, P.PIVOT_Z
    s = s.fuse(cyl_x(P.IDLER_R, P.BOX_X1 - P.BOX_WALL - P.PIN_DEPTH, P.ARM_IN - P.SLOT_BACK, *at))
    s = s.cut(cyl_x(P.PIN_R - P.PIN_PRESS, 0, P.FAR, *at))
    return one(s.fuse(*_hold_downs()))
