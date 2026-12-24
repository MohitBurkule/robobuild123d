"""Tub, lid and side plates. The tub and the lid come from robot.cad.chassis with this robot's disc slot, eye facets, openings for
the weapon uprights, wedge screw bosses and switch mount."""

from __future__ import annotations

import math

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.parts_lib import extrude_z
from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Press, Shell, Stop, Window

from . import params as P
from .cad import box, circ, cyl, flip, rect, rounded, yz, yz_sketch

S2 = 2 ** 0.5
WT = 1.0                           # ribs round the parts
PAD = P.FOOT / 2 + 0.2
BIG = 60.0
STUB = 1.2                         # foot of a lid screw column that stays on the floor
COL_Z = 6.5                        # where the lid screw columns leave the wall
SEAT_R = 1.1
SIDE_ROOF_R = 1.02                 # unequal to its neighbours, or the corner patch comes out broken
OPEN_R = 1.2
PIN_R = 1.25                       # hole for the 2.4 mm pit pin
OPEN_DEPTH = 3 * P.SKIN            # deep enough to pass through the sloped skin
TOL = 0.01                         # when edges are picked by position
AIR = 0.1                          # clearance or overlap too small to matter
DEEP = 30.0                        # taller than any inside height
BEND_R = 4.0                       # slot floor into its slanted rear wall
SLOPE = 40.0                       # degrees, pad flanks: no notch where they land
SIDE_BOSS = 7.2                    # length of the side plate screw bosses
WEDGE_BOSS = 5.2                   # length of the wedge screw bosses
ROOT = 0.5                         # supports start this deep in the floor
POST_ROOM = 3.2                    # the bearing post drops in with this much air in front
UPRIGHT_MARGIN = 0.3               # pads are this much bigger than the feet on them
FOOT_HALF = 3.0                    # half width of an upright's foot along y
PAD_FRONT = 1.5                    # pads run on to the front, their flank clears the foot fillets
SWITCH_EAR_T = 1.75                # ears of the switch above its centre
SWITCH_X, SWITCH_Y, SWITCH_END = 2.9, 5.3, 10.0      # half width, half body length, half length over the ears
SWITCH_ROOM_X, SWITCH_ROOM_Y = 0.7, 0.5              # the opening's round corners stay clear of the body
SWITCH_PAD_X, SWITCH_PAD_END, SWITCH_PAD_T = 5.0, 4.2, 1.2   # thicker lid under the switch
SWITCH_BOSS_L = 6.6
EAR_ROOM, EAR_CORNER_R, EAR_FLOOR_R = 1.55, 1.9, 1.4  # recess round the ears
FRONT_BEVEL = 0.42                 # lid's front edge, clears the round corner of its seat
RIB = 1.4                          # hold-down ribs under the lid
RIB_L = 8.0
RX_RIBS, ESC_RIBS, BOARD_RIB_HALF = (-7.0, 4.0), (10.0,), 2.0   # the switch sits over the ESC, so that has one rib only
CRADLE_X, CRADLE_HALF, CRADLE_UP = (-6.0, 7.0), 1.3, 4.0
MOTOR_STOP_UP, MOTOR_STOP_FREE = 2.0, 1.8            # above the shaft axis; from there to the stop, the terminals are between
SHAFT_ROOM = 0.5                   # round the shaft in its slot
BOARD_POST_HALF, BOARD_POST_FRAC, BOARD_END_H = 1.5, 0.6, 2.0
STOP_H = 11.0                      # stops beside the pack and behind the receiver
BAT_STOPS, RX_STOPS = 13.0, 7.0    # distance of the two stops from the middle
BAT_END_STOP = (-6.0, -3.0)


def _slot(extra=0.0, z0=P.Z_FLOOR):
    """Air for the disc between the bays; `extra` grows it by a wall."""
    top = P.Z_TOP + 2
    zt = -29.2 - P.SLOT_REAR_TOP
    e = extra * S2
    pts = [(BIG, z0), (P.slot_rear_y(z0) - e, z0), (P.SLOT_REAR_TOP - extra, zt - e + extra), (P.SLOT_REAR_TOP - extra, top), (BIG, top)]
    w = P.SLOT_HALF + extra
    return yz(pts, -w, w)


def _round_slot(slot):
    """Round the slot's floor corners, and the bend up its slanted rear wall."""
    y0 = P.slot_rear_y(P.Z_FLOOR)
    bend = [e for e in slot.edges().filter_by(bd.Axis.X) if abs(e.center().Y - y0) < TOL and abs(e.center().Z - P.Z_FLOOR) < TOL]
    slot = slot.fillet(BEND_R, bend)
    low = [e for e in slot.edges() if abs(abs(e.center().X) - P.SLOT_HALF) < TOL and P.SLOT_REAR_TOP + 0.5 < e.center().Y < BIG - 1 and e.center().Z < P.Z_TOP]
    return slot.fillet(SEAT_R, low)


def _inner_profile():
    """Side view of the inside: floor, front wall, facet skin, open top."""
    run, rise = -P.Y_CREST, P.Z_TOP - P.Z_KNEE
    drop = P.SKIN * math.hypot(run, rise) / run   # vertical thickness of the sloped skin
    y1 = -P.WALL
    lip, zs = P.Y_CREST - P.WALL - P.LEDGE, P.Z_LID - P.LEDGE
    ys = P.Y_CREST * (zs + drop - P.Z_KNEE) / (P.Z_TOP - P.Z_KNEE)     # the skin's underside runs into the shelf here
    return [(y1, P.Z_FLOOR), (y1, P.facet_z(y1) - drop), (ys, zs), (lip, zs), (lip, P.Z_TOP + 1), (-90, P.Z_TOP + 1), (-90, P.Z_FLOOR)]


def _inner_space():
    pts = _inner_profile()
    face = bd.make_face(bd.Polyline(*pts, close=True))
    top = [v for v in face.vertices() if abs(v.X - pts[1][0]) < 1e-6 and abs(v.Y - pts[1][1]) < 1e-6]
    return yz_sketch(bd.fillet(top, SEAT_R), -BIG, BIG)


def _board(name, at, size, *more):
    """A board on its long edge: two posts per face and a low stop at each end."""
    x, y, z = at
    body = Box3((x - size[2] / 2, y - size[0] / 2, z - size[1] / 2), (x + size[2] / 2, y + size[0] / 2, z + size[1] / 2))
    lift = body.lo[2] - P.Z_FLOOR
    side = size[0] / 4 + P.FIT / 2
    posts = [Stop(s, BOARD_POST_HALF, WT, size[1] * BOARD_POST_FRAC - lift, P.FIT, d) for s in (-1, 1) for d in (-side, side)]
    ends = [Stop(s, size[2] / 2 + P.FIT, WT, BOARD_END_H - lift, P.FIT, axis=1) for s in (-1, 1)]
    return Cradle(name, body, (), gap=P.FIT, stops=(*posts, *ends, *more))


def _receiver():
    """The receiver leans on the left wall with two pads."""
    to_wall = P.RX_AT[0] - P.RX[2] / 2 - P.FIT + P.TUB_HALF_W
    up = STOP_H - (P.RX_AT[2] - P.RX[1] / 2)
    return _board("receiver", P.RX_AT, P.RX, *(Stop(-1, BOARD_POST_HALF, to_wall, up, P.FIT, d) for d in (-RX_STOPS, RX_STOPS)))


def _battery():
    """The pack slides in from the right, through a hatch that the side plate closes: two inner stops and one behind it."""
    x, y, z = P.BAT_AT
    body = P.BAT_PACK.at(x, y, z - P.BAT[2] / 2)
    up, (a, b) = STOP_H - body.lo[2], BAT_END_STOP
    stops = [Stop(-1, BOARD_POST_HALF, WT, up, P.FIT, d) for d in (-BAT_STOPS, BAT_STOPS)]
    stops.append(Stop(-1, (b - a) / 2, WT, up - 2, P.FIT, (a + b) / 2, axis=1))
    return Window(Cradle("battery", body, (), gap=P.FIT, stops=tuple(stops)), "+x", 0.0, 0.0)


def _motor():
    half = P.MOT.width / 2 + P.FIT + WT
    stop = Stop(-1, (half - MOTOR_STOP_FREE) / 2, WT, P.MOT.height / 2 + MOTOR_STOP_UP, P.SLIP, -(half + MOTOR_STOP_FREE) / 2)
    return MotorSeat("motor", P.MOT, P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R, tuple((P.MOTOR_X + d - CRADLE_HALF, P.MOTOR_X + d + CRADLE_HALF) for d in CRADLE_X),
                     WT, P.FIT, P.SLIP, stop, slot_gap=SHAFT_ROOM, grip=P.MOT.height / 2 + CRADLE_UP)


def _chassis():
    """Heights: the tub's rim is the lid's seat; the eye facets that stand above it are in `_outside`."""
    motor, battery, slot = _motor(), _battery(), P.SLOT_HALF + P.WALL
    well = P.WELL_X - P.WELL_WALL, P.WELL_X, P.Y_REAR, P.WELL_Y + P.WALL             # the wall that carries the shaft is thicker
    plan = Plan.tee(P.WELL_X, P.TUB_HALF_W, P.Y_REAR, P.WELL_Y, 0.0, 0, 0, 0)
    lid = Plan.tee(P.WELL_X, P.TUB_HALF_W, P.Y_REAR, P.WELL_Y, P.Y_CREST - P.WALL - P.LID_GAP, 0, 0, 0)
    presses = [Press("motor", Box3((s * motor.x - P.MOT.length / 2, *motor.body.lo[1:]), (s * motor.x + P.MOT.length / 2, *motor.body.hi[1:])), RIB, RIB_L, AIR)
               for s in (-1, 1)]
    return Chassis(
        Shell(plan, P.WALL, P.Z_BOT, P.Z_FLOOR, P.Z_LID,
              posts=tuple(Post(x, y, P.LID_BOSS, square=True) for x, y in P.LID_SCREWS),
              keep=((-slot, slot, P.slot_rear_y(P.Z_FLOOR, P.WALL), 0.0), well, (-well[1], -well[0], *well[2:])),
              corner_r=P.CORNER_R, notch_r=0.0),
        Lid(lid, P.Z_LID, P.Z_TOP),
        motors=(motor,),
        bays=(battery, _receiver(), _board("weapon esc", P.ESC_AT, P.ESC)),
        presses=(*presses, Press("battery", battery.of.body, RIB, RIB_L, AIR)),
    )


CHASSIS = _chassis()


def _side_view():
    lip = P.Y_CREST - P.WALL
    return [(0, P.Z_BOT), (0, P.Z_KNEE), (P.Y_CREST, P.Z_TOP), (lip, P.Z_TOP), (lip, P.Z_LID), (P.Y_REAR, P.Z_LID), (P.Y_REAR, P.Z_BOT)]


def _outside():
    """The plan with the side view of the eye facets; the lid's seat under the facet lip has a round corner."""
    seat = bd.make_face(bd.Polyline(*_side_view(), close=True))
    corner = [v for v in seat.vertices() if abs(v.X - P.Y_CREST + P.WALL) < TOL and abs(v.Y - P.Z_LID) < TOL]
    return extrude_z(CHASSIS.shell.plan.sketch(), P.Z_BOT, P.Z_TOP) & yz_sketch(bd.fillet(corner, SEAT_R), -BIG, BIG)


def _room():
    """The generator's room under the facet skin and behind the slanted slot wall, with every inside corner round."""
    cavity, = CHASSIS.shell.hollows(DEEP)
    return _round_floor(_round_roof(_low_plate_block((cavity & _inner_space()) - _slot(P.WALL, z0=P.Z_BOT))))


def build_tub():
    return CHASSIS.tub(adds=_supports(), cuts=[*_way_in(), _under_lid_columns(), _round_slot(_slot())], block=_outside(), room=_room())


def _way_in():
    """Openings: the battery hatch, the uprights' ways down through the skin, the pit pin."""
    # battery hatch: with the right side plate off the pack slides out sideways
    _, by, bz = P.BAT_AT
    hy, hz = P.BAT[0] / 2 + P.FIT, P.BAT[2] / 2 + P.FIT
    out = [box(P.TUB_HALF_W - P.WALL - SEAT_R, BIG, P.WELL_Y + P.WALL, by + hy, P.Z_FLOOR, bz + hz)]
    # weapon uprights drop in from above, through the facet on the left
    f = 2 * P.FIT + AIR
    ty0 = P.AXLE_Y - P.TOWER_R - f
    out.append(_opening(P.TOWER_X0 - f, P.TOWER_X1 + f, ty0, P.WEDGE_L, P.TOWER_WAIST_Z - f))
    z0 = P.TOWER_WAIST_Z - f      # where the opening runs out of the sloped facet its front end is upright, not a feather edge
    y1 = P.Y_CREST * (z0 - P.Z_KNEE) / (P.Z_TOP - P.Z_KNEE)
    step = box(P.TOWER_X0 - f, -P.SLOT_HALF - P.WALL, y1 - OPEN_DEPTH, y1, z0 - OPEN_DEPTH, z0 + OPEN_R + 2 * AIR)
    out.append(step.fillet(OPEN_R, step.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[-1]))
    out.append(_opening(P.TOWER_X1 - 2, -P.SLOT_HALF + OPEN_R + P.FIT + P.FIT, ty0, P.WEDGE_L, P.TOWER_WAIST_Z - f))
    out.append(_opening(P.SLOT_HALF - OPEN_R - P.FIT - P.FIT, P.BEARING_X0 + P.BEARING_W + 1 + f, P.AXLE_Y - P.POST_HALF_Y - f, P.AXLE_Y + P.POST_HALF_Y + POST_ROOM, P.TOWER_WAIST_Z))
    y, z = P.LOCK_PIN
    return [*out, cyl(PIN_R, (-BIG, y, z), (BIG, y, z))]


def _opening(x0, x1, y0, y1, z0):
    """Cutter for an upright's way in: bottom edges round, so the skin it cuts has no sharp notch."""
    b = box(x0, x1, y0, y1, z0, BIG)
    return b.fillet(OPEN_R, [e for e in b.edges() if all(abs(v.Z - z0) < TOL for v in e.vertices()) and abs(e.tangent_at(0.5).Y) > 0.9])


def _pad(x0, x1, y0, y1):
    """Floor pad with 40 degree flanks: no notch where it meets the floor."""
    h = P.Z_PAD - P.Z_FLOOR + 4 * AIR
    grow = h / math.tan(math.radians(SLOPE))
    low, top = bd.Plane.XY.offset(P.Z_PAD - h), bd.Plane.XY.offset(P.Z_PAD)
    return bd.loft([low * rect(x0 - grow, x1 + grow, y0 - grow, y1 + grow), top * rect(x0, x1, y0, y1)])


def _flare(sketch, z0, z1):
    """Extrusion that widens upwards by 40 degrees, for a soft foot under the lid."""
    return bd.extrude(bd.Plane.XY.offset(z0) * sketch, z1 - z0, taper=-SLOPE)


def _supports():
    """What the generator does not know of: screw bosses, floor pads, a corner behind each motor."""
    zf, out = P.Z_FLOOR - ROOT, []
    # wedge screw bosses behind the front wall, side plate bosses behind the side walls
    for s in (-1, 1):
        for x, z in P.WEDGE_SCREWS:
            out.append(cyl(P.BOSS_R, (s * x, 0, z), (s * x, -WEDGE_BOSS, z)))
        for y, z in P.PLATE_SCREWS[s]:
            x0, x1 = s * P.TUB_HALF_W, s * (P.TUB_HALF_W - SIDE_BOSS)
            if z < P.WHEEL_R:
                continue           # stands on the floor, see _low_plate_block
            if z > P.WHEEL_R:      # hangs from the top edge of the wall; the rear one grows out of the wheel well too
                rear, front = y - 2 * P.BOSS_R < P.WELL_Y, y > P.AXLE_Y
                y0 = P.WELL_Y if rear else y - P.BOSS_R
                y1 = P.Y_CREST - P.WALL - P.LEDGE + AIR if front else y + P.BOSS_R      # the front one runs into the lid's shelf
                z0 = P.BAT_AT[2] + P.BAT[2] / 2 + P.FIT   # right down to the battery hatch
                out.append(box(x0, x1, y0, y1, z0, P.Z_LID))
    # floor pads under the uprights: their countersunk screws need more than the bare floor
    c = UPRIGHT_MARGIN
    for x0, dys in ((P.TOWER_X0, P.TOWER_FOOT_DY), (P.POST_X0, P.POST_FOOT_DY)):
        inner = P.SLOT_HALF - 1 if x0 > 0 else x0 - c     # the post's pad runs into the slot wall
        out.append(_pad(inner, x0 + P.FOOT + c, P.AXLE_Y + dys[0] - FOOT_HALF - c, P.AXLE_Y + dys[1] + FOOT_HALF + PAD_FRONT + c))
    # corner that ties the stop behind each motor to the cradle's side
    x0, y1 = P.MOTOR_X + P.MOT.tail - P.SLIP, P.WHEEL_Y - P.MOT.width / 2 - P.FIT
    for s in (-1, 1):
        out.append(box(s * (x0 - WT), s * (x0 + 2 * BOARD_POST_HALF), y1 - WT, y1, zf, P.WHEEL_R + MOTOR_STOP_UP))
    return out


def _low_plate_block(cavity):
    """Leave the block for the low front screw of the left side plate standing, with round corners at the wall."""
    y, z = P.PLATE_SCREWS[-1][0]
    wall = -(P.TUB_HALF_W - P.WALL)
    cavity -= box(-BIG, -(P.TUB_HALF_W - SIDE_BOSS), y - P.BOSS_R, y + P.BOSS_R, 0, z + P.BOSS_R)
    up = [e for e in cavity.edges().filter_by(bd.Axis.Z) if abs(e.center().X - wall) < TOL and abs(abs(e.center().Y - y) - P.BOSS_R) < TOL and e.center().Z < z + P.BOSS_R]
    return cavity.fillet(P.CORNER_R, up)


def _round_roof(cavity):
    """Inside corners of the slot walls and of the outer walls with the underside of the facet skin."""
    side = P.TUB_HALF_W - P.WALL
    outer = [e for e in cavity.edges() if all(abs(abs(v.X) - side) < TOL for v in e.vertices()) and min(abs(e.tangent_at(0.5).Y), abs(e.tangent_at(0.5).Z)) > AIR]
    cavity = cavity.fillet(SIDE_ROOF_R, outer)
    wall = P.SLOT_HALF + P.WALL
    rim = [e for e in cavity.edges() if all(abs(abs(v.X) - wall) < TOL for v in e.vertices()) and min(abs(e.tangent_at(0.5).Y), abs(e.tangent_at(0.5).Z)) > AIR
           and e.center().Y > P.Y_CREST - P.WALL and e.center().Z > P.WHEEL_R]
    return cavity.fillet(OPEN_R, rim)


def _round_floor(cavity):
    """Inside corner between the floor and every wall."""
    rim = [e for e in cavity.edges() if all(abs(v.Z - P.Z_FLOOR) < TOL for v in e.vertices())]
    return cavity.fillet(SEAT_R, rim)


def _under_lid_columns():
    """The lid screw columns start above the floor, on 45 degree undersides that lean on the wall behind them."""
    c, out = 2 * P.LID_BOSS, bd.Part()
    for x, y in P.LID_SCREWS:
        front = y > P.WHEEL_Y
        y_wall, y_free = (P.WELL_Y, y - P.LID_BOSS) if front else (P.Y_REAR + P.WALL, y + P.LID_BOSS)
        pts = [(y_wall, P.Z_FLOOR + STUB), (y_wall, COL_Z), (y_free, COL_Z + c), (y_free, P.Z_FLOOR + STUB)]
        side = P.LID_BOSS + P.CORNER_R + AIR     # takes the column's coves along, up to the wheel well wall
        x0, x1 = abs(x) - side, abs(x) + (P.LID_BOSS if front else side)
        if front:
            pts[2:] = [(y_free, COL_Z + c), (y_free - P.CORNER_R - AIR, COL_Z + c), (y_free - P.CORNER_R - AIR, P.Z_FLOOR + STUB)]
        out += yz(pts, *sorted(math.copysign(v, x) for v in (x0, x1)))
    return out


def _bevelled(lid):
    """Front edge bevelled underneath."""
    lip = P.Y_CREST - P.WALL - P.LID_GAP
    return lid.chamfer(FRONT_BEVEL, None, [e for e in lid.edges().filter_by(bd.Axis.X) if abs(e.center().Y - lip) < TOL and abs(e.center().Z - P.Z_LID) < TOL])


def _lid_openings():
    """For the disc and the two uprights."""
    f, zs = 2 * P.FIT, (0, BIG)
    return [box(-P.SLOT_HALF, P.SLOT_HALF, P.SLOT_REAR_TOP, 0, *zs), box(P.TOWER_X0 - f, 0, P.AXLE_Y - P.TOWER_R - f, 0, *zs),
            box(0, P.BEARING_X0 + P.BEARING_W + 1 + f, P.AXLE_Y - P.POST_HALF_Y - f, 0, *zs)]


def _switch_mount():
    """(adds, cuts): the switch's body goes through the lid, its ears are let in flush on two bosses."""
    x, y, z = P.SWITCH_AT
    z_ear, hy = z + SWITCH_EAR_T, P.SWITCH_EAR + SWITCH_PAD_END
    pad = rounded(rect(x - SWITCH_PAD_X, x + SWITCH_PAD_X, y - hy, y + hy), P.CORNER_R)
    adds = [_flare(pad, z_ear - SWITCH_PAD_T, P.Z_LID + AIR)]
    for s in (-1, 1):
        yb = y + s * P.SWITCH_EAR
        adds += [cyl(P.BOSS_R, (x, yb, z_ear - SWITCH_BOSS_L), (x, yb, P.Z_LID)), _flare(circ(x, yb, P.BOSS_R), z_ear - SWITCH_PAD_T - 1, z_ear - SWITCH_PAD_T + AIR)]
    hx, hy = SWITCH_X + SWITCH_ROOM_X, SWITCH_Y + SWITCH_ROOM_Y
    hole = box(x - hx, x + hx, y - hy, y + hy, 0, BIG)
    hx, hy = SWITCH_X + EAR_ROOM, SWITCH_END + EAR_ROOM
    ears = box(x - hx, x + hx, y - hy, y + hy, z_ear, BIG)
    ears = ears.fillet(EAR_CORNER_R, ears.edges().filter_by(bd.Axis.Z))
    ears = ears.fillet(EAR_FLOOR_R, [e for e in ears.edges() if all(abs(v.Z - z_ear) < TOL for v in e.vertices())])
    return adds, [hole.fillet(P.CORNER_R, hole.edges().filter_by(bd.Axis.Z)), ears]


def _board_ribs():
    """Short ribs under the lid across the top edge of the two boards; they stay clear of the switch and its wires."""
    return [box(x - BOARD_RIB_HALF, x + BOARD_RIB_HALF, y + dy - RIB / 2, y + dy + RIB / 2, z + size[1] / 2 + AIR, CHASSIS.lid_plate.root)
            for (x, y, z), size, dys in ((P.RX_AT, P.RX, RX_RIBS), (P.ESC_AT, P.ESC, ESC_RIBS)) for dy in dys]


def build_lid():
    """Flat lid: its front edge sits on a shelf behind the facet lip, four screws behind; it carries the switch."""
    adds, cuts = _switch_mount()
    return CHASSIS.lid([*adds, *_board_ribs()], [*_lid_openings(), *cuts], _bevelled)


def _plate_outline():
    yc, zc = P.Y_REAR + P.CAP_R, P.Z_BOT + P.CAP_R
    face = bd.make_face(bd.Polyline((0, P.Z_BOT), (0, P.Z_KNEE), (P.Y_CREST, P.Z_TOP), (yc, P.Z_TOP), (yc, P.Z_BOT), close=True))
    return face + circ(yc, zc, P.CAP_R)


def build_side_plate(sign):
    plate = yz_sketch(_plate_outline(), P.TUB_HALF_W, P.HALF_W)
    y, z = P.LOCK_PIN
    plate -= cyl(PIN_R, (30, y, z), (BIG, y, z))
    return plate if sign > 0 else flip(plate)

