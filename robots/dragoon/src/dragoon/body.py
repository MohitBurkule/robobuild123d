"""Blue printed body: tub (floor, walls, bevel, post sockets), the flat lid, and the wheels."""

import math

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Press, Rails, Shell, Stop, Window

from . import params as P
from .geo import box, one, rod, round_void, slab

SIDES = (-1.0, 1.0)


def _envelope():
    """Outer shape of the closed body, lid included."""
    side = ((P.REAR_Y, P.FLOOR_Z), (P.FRONT_Y, P.FLOOR_Z), (P.FRONT_Y, P.BEVEL_Z), (P.BREAK_Y, P.DECK_Z), (P.REAR_Y, P.DECK_Z))
    body = slab(side, -P.BODY_HW, P.BODY_HW)
    xz = ((-P.BODY_HW, P.FLOOR_Z), (P.BODY_HW, P.FLOOR_Z), (P.BODY_HW, P.SHOULDER_Z), (P.DECK_HW, P.DECK_Z),
          (-P.DECK_HW, P.DECK_Z), (-P.BODY_HW, P.SHOULDER_Z))
    section = bd.Plane.XZ.offset(-P.FRONT_Y) * bd.Polygon(*xz, align=None)
    return body & bd.extrude(section, P.FRONT_Y - P.REAR_Y, dir=(0, -1, 0))


def _slot():
    """The weapon slot, its rear corners rounded."""
    slot = box(P.SLOT_L, P.SLOT_R, P.SLOT_REAR, P.FRONT_Y + P.RUN, P.FLOOR_Z - P.RUN, P.DECK_Z + P.RUN)
    return slot.fillet(P.ROUND, slot.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0])


def _room():
    """What bounds the hollow of the tub from above: the bevel's skin in front, the shoulders at the sides."""
    w = P.WALL
    y0, y1 = P.REAR_Y + w, P.FRONT_Y - w
    side = ((y0, P.FLOOR_TOP), (y1, P.FLOOR_TOP), (y1, P.bevel_z(y1, w)), (P.BREAK_Y, P.bevel_z(P.BREAK_Y, 1.5 * w)),
            (P.LID_Y1, P.bevel_z(P.BREAK_Y, 1.5 * w)),
            (P.LID_Y1, P.DECK_Z), (y0, P.DECK_Z))
    room = slab(side, -P.BODY_HW + w, P.BODY_HW - w)
    lean = (P.BODY_HW - P.DECK_HW) / (P.DECK_Z - P.SHOULDER_Z)
    top = P.DECK_HW - w + lean * P.EPS
    xz = ((-P.BODY_HW + w, 0), (P.BODY_HW - w, 0), (P.BODY_HW - w, P.SHOULDER_Z - w / 2), (top, P.DECK_Z), (-top, P.DECK_Z),
          (-P.BODY_HW + w, P.SHOULDER_Z - w / 2))
    section = bd.Plane.XZ.offset(-P.FRONT_Y) * bd.Polygon(*xz, align=None)
    knee = P.SHOULDER_Z - w / 2
    rim_z = P.TUB_TOP - P.RIM_EDGE
    rim = top + (P.BODY_HW - w - top) * (P.DECK_Z - rim_z) / (P.DECK_Z - knee)
    section += bd.Plane.XZ.offset(-P.FRONT_Y) * bd.Polygon((-rim, rim_z), (rim, rim_z), (rim, P.DECK_Z), (-rim, P.DECK_Z), align=None)
    return room & bd.extrude(section, P.FRONT_Y - P.REAR_Y, dir=(0, -1, 0))


def _motor_seat():
    """Two saddles under the gearmotor and a post behind its can; the rear wall and the wall in front of it hold the sides."""
    ribs = tuple((x, x + P.WALL) for x in (P.MOTOR_IN_X + P.FIT, P.REAR_HW - P.WALL - 2 * P.HOLD_W))
    half = (P.MOTOR_D / 2 - P.HOLD_W) / 2
    stop = Stop(-1, half, P.WALL, P.MOTOR_H / 2, P.FIT, half - P.MOTOR_D / 2)
    return MotorSeat("motor", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R, ribs, P.WALL, P.FIT, P.FIT, stop, P.SHAFT_SLOT / 2 - P.MOT.collar_r,
                     grip=0.0, under=0.0)


def _motor_walls():
    front = P.WHEEL_Y + P.MOTOR_D / 2 + P.FIT
    return [box(s * (P.MOTOR_X - P.HOLD_W), s * (P.REAR_HW - P.EPS), front, front + P.WALL, P.FLOOR_TOP - P.EPS, P.WHEEL_R) for s in SIDES]


def _battery():
    """The pack slides in through the right side wall, between two fences and up to a stop at the slot wall."""
    body = P.PACK.at(P.BAT_X, P.BAT_Y, P.BAT_Z - P.BAT[2] / 2)
    low = P.FIT / 2                                # under the pack and at its far end
    fence = (P.BODY_HW - P.WALL - P.BAT_X - P.HOLD_W) / 2
    end = Stop(-1, (P.BAT[1] / 2 + P.FIT) / 2, body.lo[0] - low - P.SLOT_R - P.WALL, P.BAT[2] + low + P.WALL, low)
    sides = tuple(Stop(s, fence, P.WALL, P.BAT[2] / 2, P.FIT, P.HOLD_W + fence, axis=1) for s in (-1, 1))
    return Window(Cradle("battery", body, (), stops=(end, *sides)), "+x", P.FIT, low)


def _battery_lip():
    """Lip of the stop over the pack's end."""
    x0, y, top = P.BAT_X - P.BAT[0] / 2 - P.FIT / 2, (P.BAT[1] / 2 + P.FIT) / 2, P.BAT_Z + P.BAT[2] / 2 + P.FIT / 2
    return box(P.SLOT_R + P.WALL - P.EPS, x0 + P.HOLD_W, P.BAT_Y - y, P.BAT_Y + y, top, top + P.WALL)


def _board(name, x, z, size):
    """A board on edge along y, a low fence at the middle of each side."""
    body = Box3(*(tuple(c + s * d / 2 for c, d in zip((x, P.BOARD_Y, z), size)) for s in (-1, 1)))
    return Rails(name, body, P.WALL, 2 * P.HOLD_W, P.FIT)


def _press(body):
    """Post under the lid, HOLD_W square."""
    return Press("", body, P.HOLD_W / 2, P.HOLD_W, P.FIT / 2, P.HOLD_W / 4 / body.size[0])


def _plan(front_hw, y1):
    """Outline of the body from above, narrow between the wheels."""
    return Plan.tee(P.REAR_HW, front_hw, P.REAR_Y, P.WHEEL_Y + P.WELL_R, y1, 0.0, 0.0, 0.0)


def _chassis():
    seat, boards = _motor_seat(), (_board("receiver", P.RX_X, P.RX_Z, P.RX), _board("weapon ESC", P.ESC_X, P.ESC_Z, P.ESC))
    left = Box3((-seat.body.hi[0], *seat.body.lo[1:]), (-seat.body.lo[0], *seat.body.hi[1:]))
    w = P.WALL
    keep = [(P.SLOT_L - w, P.SLOT_R + w, P.SLOT_REAR - w, P.FRONT_Y)]
    keep += [(x0 - P.FIT - w, x1 + P.FIT + w, P.POST_Y0 - P.FIT - w, P.FRONT_Y) for x0, x1 in SOCKETS]
    lid_hw = P.DECK_HW + (P.LID_T - P.LID_EDGE) * (P.BODY_HW - P.DECK_HW) / (P.DECK_Z - P.SHOULDER_Z)
    posts = tuple(Post(s * P.LID_SIDE[0], P.LID_SIDE[1], P.LID_POST_HALF, square=True) for s in SIDES)
    return Chassis(Shell(_plan(P.BODY_HW, P.FRONT_Y), w, P.FLOOR_Z, P.FLOOR_TOP, P.TUB_TOP, posts, tuple(keep), P.ROUND, P.ROUND),
                   Lid(_plan(lid_hw, P.LID_Y1 - P.FIT / 2), P.TUB_TOP, P.DECK_Z),
                   motors=(seat,), bays=(_battery(), *boards), presses=tuple(_press(b) for b in (seat.body, left, *(b.body for b in boards))))


SOCKETS = ((P.LEG_X0, P.LEG_X1), (P.CHEEK_X0, P.CHEEK_X1))     # x of the leg of the motor pod and of the cheek
CHASSIS = _chassis()


def _bosses():
    r, w = P.M2_BOSS_R, P.WALL
    rx, ry = P.LID_REAR
    out = [box(rx - r, rx + r, P.REAR_Y + w - P.EPS, ry + r, P.TUB_TOP - 2 * r - w, P.TUB_TOP)]
    for s in SIDES:
        out.append(box(s * (P.POD_SCREW_X - r), s * (P.POD_SCREW_X + r), P.FRONT_Y - w - 2.5 * r, P.FRONT_Y - w + P.EPS,
                       P.FLOOR_TOP - P.EPS, P.POD_SCREW_Z + r))
        for y, z in P.GUARD_SCREWS:
            out.append(rod((s * (P.BODY_HW - w + P.EPS), y, z), (-s, 0, 0), P.GUARD_BOSS_R, 2 * r + P.RUN))
        out.append(box(s * (P.SWITCH_EAR - P.SWITCH_BOSS + P.FIT), s * (P.SWITCH_EAR + P.SWITCH_BOSS), P.REAR_Y + w - P.EPS, P.REAR_Y + w + r,
                       P.SWITCH_Z - r, P.SWITCH_Z + r))
    return out


def _socket(x0, x1):
    """The hole for a post (pod leg or cheek) in the solid block that the chassis keeps for it."""
    f = P.FIT
    hole = round_void(box(x0 - f, x1 + f, P.POST_Y0 - f, P.POST_Y1 + f, P.POST_Z0, P.DECK_Z + P.RUN), P.ROUND)
    lip = box(x0 - f, x1 + f, P.POST_Y1 + f - P.ROUND, P.FRONT_Y + P.RUN, P.BEVEL_Z, P.DECK_Z)  # flat front edge instead of a bevelled sliver
    return hole.fuse(lip)


def _outside():
    """The body behind and in front of the lid, without the wheel wells."""
    body = _envelope() & bd.extrude(bd.Pos(0, 0, P.FLOOR_Z) * CHASSIS.shell.plan.sketch(), P.DECK_Z - P.FLOOR_Z)
    return body - box(-P.BODY_HW, P.BODY_HW, P.REAR_Y - P.RUN, P.LID_Y1, P.TUB_TOP, P.DECK_Z + P.RUN)


def build_tub():
    # the slot; its floor stays as the bridge between the blocks behind SLOT_FLOOR_Y
    cuts = [*(_socket(*x) for x in SOCKETS), _slot() & box(P.SLOT_L, P.SLOT_R, P.SLOT_REAR, P.FRONT_Y + P.RUN, P.FLOOR_TOP, P.DECK_Z + P.RUN),
            box(P.SLOT_L, P.SLOT_R, P.SLOT_FLOOR_Y, P.FRONT_Y + P.RUN, 0, P.DECK_Z)]
    sw, sh = P.SWITCH_HOLE
    cuts.append(box(-sw / 2, sw / 2, P.REAR_Y - P.RUN, P.REAR_Y + 2 * P.HOLD_W, P.SWITCH_Z - sh / 2, P.SWITCH_Z + sh / 2))
    return one(CHASSIS.tub([*_motor_walls(), _battery_lip(), *_bosses()], cuts, _outside(), _room()))


def build_lid():
    shoulders = CHASSIS.lid_plate.plate() - _envelope()
    lx, ly = P.LEAD_HOLE
    leads = box(lx - P.LEAD_SLOT[0] / 2, lx + P.LEAD_SLOT[0] / 2, ly - P.LEAD_SLOT[1] / 2, ly + P.LEAD_SLOT[1] / 2, P.TUB_TOP - P.RUN, P.DECK_Z + P.RUN)
    return one(CHASSIS.lid(cuts=[shoulders, _slot(), leads]))


def build_tyre():
    """Soft tyre with a ribbed tread about the local x axis."""
    x0, axis = -P.WHEEL_W / 2, (1, 0, 0)
    tyre = rod((x0, 0, 0), axis, P.WHEEL_R, P.WHEEL_W).cut(rod((x0 - P.RUN, 0, 0), axis, P.TYRE_IN_R, P.WHEEL_W + 2 * P.RUN))
    groove = box(x0 - P.RUN, -x0 + P.RUN, -P.TREAD_D, P.TREAD_D, P.WHEEL_R - P.TREAD_D, P.WHEEL_R + P.RUN)
    return one(tyre.cut(*(groove.rotate(bd.Axis.X, k * 360 / P.TREAD_RIBS) for k in range(P.TREAD_RIBS))))


def _hub_window():
    """Kidney: a round hole swept along its circle."""
    x0, w, axis = -P.WHEEL_W / 2, P.WHEEL_W, (1, 0, 0)
    turn, side = P.HUB_HOLE_SWEEP, abs(P.HUB_HOLE_AT * math.sin(math.radians(P.HUB_HOLE_SWEEP)))
    band = rod((x0, 0, 0), axis, P.HUB_HOLE_AT + P.HUB_HOLE_R, w).cut(rod((x0 - P.RUN, 0, 0), axis, P.HUB_HOLE_AT - P.HUB_HOLE_R, w + 2 * P.RUN))
    reach = 2 * P.HUB_HOLE_AT
    band = band & slab(((0, 0), (-reach * math.tan(math.radians(turn)), reach), (reach * math.tan(math.radians(turn)), reach)), x0, -x0)
    z = P.HUB_HOLE_AT * math.cos(math.radians(turn))
    return band.fuse(*(rod((x0, y, z), axis, P.HUB_HOLE_R, w) for y in (-side, side)))


def build_hub():
    """Printed hub about the local x axis: rim, a plate with three windows, boss with the D bore."""
    x0, w, axis = -P.WHEEL_W / 2, P.WHEEL_W, (1, 0, 0)
    hub = rod((x0, 0, 0), axis, P.TYRE_IN_R, w).cut(rod((x0 - P.RUN, 0, 0), axis, P.TYRE_IN_R - P.HUB_RIM, w + 2 * P.RUN))
    hub = hub.fuse(rod((-P.HUB_WEB / 2, 0, 0), axis, P.TYRE_IN_R - P.HUB_RIM / 2, P.HUB_WEB), rod((x0, 0, 0), axis, P.HUB_BOSS_R, w))
    bore = rod((-w, 0, 0), axis, P.D_BORE_R, 2 * w) & box(-w, w, -P.WHEEL_R, P.WHEEL_R, -P.WHEEL_R, P.D_FLAT)
    window = _hub_window()
    return one(hub.cut(bore, *(window.rotate(bd.Axis.X, k * 360 / P.HUB_HOLES) for k in range(P.HUB_HOLES))))
