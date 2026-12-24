"""Printed tub (body, wheel guards, fork bosses) and the deck with its raised servo box.
Bay, motor saddles, deck posts and stops come from robot.cad.chassis; the outside and the servo box are this robot's own."""

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Press, Shell, Stop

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


TERMINALS = P.MOTOR_X + P.GM.back
RX_X, RX_Y, RX_Z = P.RX[0] / 2 + P.SNUG, P.RX[1] / 2 + P.SNUG, P.RX[2] / 2


# --- what goes in, and where ------------------------------------------------------------------------------------------
def _lying(size, at):
    return Box3(tuple(c - d / 2 for c, d in zip(at, size)), tuple(c + d / 2 for c, d in zip(at, size)))


def _motor():
    """Two saddles with cheeks, and a stop behind the front half of the terminals."""
    wide = P.GM.width / 2 + P.FIT - P.STOP_IN
    stop = Stop(-1, wide / 2, P.RIB, P.GM.height / 2 + P.STOP_H, P.GM.tail - P.GM.back + P.SNUG, P.STOP_IN + wide / 2)
    saddles = tuple((x, x + P.SADDLE_W) for x in (TERMINALS + P.SADDLE_BACK, IN - P.SADDLE_FRONT))
    return MotorSeat("gearmotor", P.GM, P.MOTOR_X, P.AXLE_Y, P.AXLE_Z, saddles, P.RIB, P.FIT, P.TOUCH, stop,
                     slot_gap=P.SHAFT_SLOT_R - P.GM.collar_r, grip=P.GM.height / 2 + P.SADDLE_WALL_H)


def _battery():
    """The front wall holds the pack in front, a rib each side and two stops behind it."""
    (length, rise), (wide, in_) = P.BAT_RIB, P.BAT_BACK
    front, half = P.Y_FRONT - P.WALL, P.BAT[2] / 2
    beside = [Stop(a, length / 2, P.RIB, half + rise, P.FIT, front - length / 2 - P.BAT_AT[1]) for a in SIDES]
    behind = [Stop(-1, wide / 2, P.RIB, half, P.FIT, a * (P.BAT[0] / 2 - in_ - wide / 2), axis=1) for a in SIDES]
    return Cradle("battery", _lying(P.BAT, P.BAT_AT), (), gap=P.FIT, stops=(*beside, *behind))


def _weapon_esc():
    """Low ribs round the weapon speed controller."""
    y0, y1 = P.ESC_SIDE_Y
    up = P.ESC_TRAY_H - P.TOUCH
    sides = [Stop(a, (y1 - y0) / 2, P.RIB, up, P.SNUG, (y0 + y1) / 2) for a in SIDES]
    ends = [Stop(a, P.RIB / 2, P.RIB, up, P.SNUG, -a * P.ESC_END_X, axis=1) for a in SIDES]
    return Cradle("weapon speed controller", _lying(P.ESC, P.ESC_AT), (), gap=P.SNUG, stops=(*sides, *ends))


PLAN = Plan.rect(P.X_WELL, P.Y_REAR, P.Y_FRONT)
_SEAT, _PACK = _motor(), _battery()
_MOTORS = [_SEAT.room, Box3((-_SEAT.room.hi[0], *_SEAT.room.lo[1:]), (-_SEAT.room.lo[0], *_SEAT.room.hi[1:]))]
CHASSIS = Chassis(
    # make_spec rounds the inside corners all together, so the plan leaves them square
    Shell(PLAN, P.WALL, P.Z_BOT, P.Z_IN, P.Z_RIM, corner_r=0.0, notch_r=0.0,
          posts=tuple(Post(sx * x, y, P.DECK_POST, square=True, min_gap=P.POST_GAP) for sx in SIDES for x, y in P.DECK_SCREWS)),
    Lid(PLAN, P.Z_RIM, P.Z_DECK),
    motors=(_SEAT,), bays=(_PACK, _weapon_esc()), loose=(("receiver", _lying(P.RX, P.RX_AT)),),
    presses=(Press("battery", _PACK.body, *P.BAT_HOLD[:2], P.TOUCH, P.BAT_HOLD[2]),
             *(Press("gearmotor", m, P.SADDLE_W, P.MOTOR_HOLD_L, P.TOUCH, P.MOTOR_HOLD_AT) for m in _MOTORS)),
)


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
    """Wheel pocket and the fork slots of one side."""
    out = [box(sx * P.X_WELL, sx * P.X_CAP_IN, WELL_Y0, WELL_Y1, 0, P.FAR)]
    for x in P.FORK_X:
        out += _fork_slot(sx * x)
    return out


def _switch_post(sx):
    x0, x1, depth, half = P.SWITCH_POST
    return box(sx * x0, sx * x1, P.Y_REAR + P.MERGE, P.Y_REAR + depth, P.Z_IN, P.SWITCH_Z + half)


def _switch_hole():
    width, height = P.SWITCH_BODY
    s = box(*span(0, width), -P.FAR, P.Y_REAR + P.WALL + P.SWITCH_POST[2], *span(P.SWITCH_Z, height))
    return s.fillet(P.ROUND, s.edges().filter_by(bd.Axis.Y))


def tub():
    half = _half_shell()
    # the deck screws' pilot holes run right through the posts, so they have no blind end
    pilots = [cyl(P.PILOT_R, P.Z_RIM, (sx * x, y, 0), (0, 0, 1)) for sx in SIDES for x, y in P.DECK_SCREWS]
    return CHASSIS.tub([_switch_post(sx) for sx in SIDES], [*(c for sx in SIDES for c in _side_cuts(sx)), _switch_hole(), *pilots],
                       half.fuse(mirrored(half)).clean())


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


def _board_ribs():
    """Ribs under the deck that hold both boards; the receiver lies on the pack between four of them."""
    top = P.Z_RIM + P.MERGE
    rx_y, rx_z = P.RX_AT[1:]
    out = []
    for a in SIDES:
        out.append(box(*[a * x for x in P.RX_HOLD_X], *[rx_y + y for y in P.RX_HOLD_Y], rx_z + RX_Z + P.SNUG, top))
        out.append(box(a * RX_X, a * (RX_X + P.RIB), *span(rx_y, P.RX_SIDE_L), rx_z - 1, top))
        out.append(box(*[a * x for x in P.RX_STOP_X], rx_y - RX_Y, rx_y - RX_Y - P.RIB, rx_z - 1, top))
    ex, ey, ez = P.ESC_AT
    w, y0, y1 = P.ESC_HOLD
    out.append(box(*span(ex, w), ey + y0, ey + y1, ez + P.ESC[2] / 2 + P.SNUG, top))
    return out


def _apron():
    """More deck in front, so that the round corner under the servo box can run all the way round it; cut off again."""
    return box(-P.X_WELL, P.X_WELL, P.Y_FRONT, P.Y_FRONT + 2 * P.BOX_FOOT_R, P.Z_RIM, P.Z_DECK)


def _round_foot(s):
    """The servo box runs into the deck in a round corner."""
    s = s.clean()
    foot = [e for e in s.edges() if abs(e.center().Z - P.Z_DECK) < EPS and abs(e.center().X) < P.X_WELL - 1
            and P.Y_REAR + 1 < e.center().Y < P.Y_FRONT + EPS]
    return s.fillet(P.BOX_FOOT_R, foot).cut(box(-P.FAR, P.FAR, P.Y_FRONT, P.FAR, 0, P.FAR))


def deck():
    """Deck plate, servo box open to the left for the servo, idler boss for the right arm plate."""
    at = P.PIVOT_Y, P.PIVOT_Z
    s = CHASSIS.lid([_servo_box(), _apron()], _servo_cuts(), _round_foot)
    s = s.fuse(cyl_x(P.IDLER_R, P.BOX_X1 - P.BOX_WALL - P.PIN_DEPTH, P.ARM_IN - P.SLOT_BACK, *at))
    s = s.cut(cyl_x(P.PIN_R - P.PIN_PRESS, 0, P.FAR, *at))
    return one(s.fuse(*_board_ribs()))
