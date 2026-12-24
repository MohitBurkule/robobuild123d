"""Boss Baby parts, one function per made part. World coordinates at rest, except wheels (axle frame) and everything that
turns with the disc (disc frame: z = spin axis = world +X, x = world -Z)."""
import math
from functools import partial

import build123d as bd

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Shell, Stop
from robot.cad.parts_lib import (
    mirrored as flip, one, plan_profile as extrude_xy, rod_x, rod_y, rod_z, side_profile as extrude_yz, span,
)
from robot.cad.rounding import ease, soften_closed

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def rod(r, a, b):
    """Round bar between two points."""
    a, b = bd.Vector(*a), bd.Vector(*b)
    return bd.extrude(bd.Plane(a, z_dir=b - a) * bd.Circle(r), (b - a).length)


def pod_block(inset, z0, z1, big):
    """Right pod outline, `inset` inside the outer skin; `big` rounds the rear outer corner more."""
    x0, x1, y = P.POD_X0 + inset, P.POD_X1 - inset, P.POD_Y - inset
    block = span(x0, x1, -y, y, z0, z1)
    for side, r in ((1, P.CORNER_R), (-1, P.CORNER_R_BIG if big else P.CORNER_R)):
        edge = [e for e in block.edges().filter_by(bd.Axis.Z) if (e.center() - bd.Vector(x1, side * y, e.center().Z)).length < P.FIT]
        block = bd.fillet(edge, max(r - inset, P.SOFT_R * P.UPRIGHT))
    return block


# ------------------------------------------------------------------------------------------------ pods
def wheel_slot():
    slot = span(P.WHEEL_X - P.SLOT_W / 2, P.WHEEL_X + P.SLOT_W / 2, P.WHEEL_Y - P.SLOT_L / 2, P.WHEEL_Y + P.SLOT_L / 2, P.BELLY_Z - 1, P.TOP_Z + 1)
    return bd.fillet(slot.edges().filter_by(bd.Axis.Z), P.SLOT_R)


def _motor():
    """Cheeks up to the lid either side of the gearmotor, a stop behind its can, a slot for its shaft into the wheel well."""
    m, up, (t, low) = P.MOTOR, P.LID_Z0 + P.MOTOR.height / 2, P.CAN_STOP
    ribs = ((P.MOTOR_X + m.tail, P.WELL_X - P.WALL - P.CHEEK_GAP),)
    return MotorSeat("motor", m, P.MOTOR_X, P.WHEEL_Y, 0.0, ribs, P.WALL, P.FIT, P.FIT_END, Stop(-1, m.width / 2, t, m.height / 2 - low, P.FIT_END),
                     slot_gap=P.SHAFT_GAP - m.collar_r, grip=up, under=P.FIT, way=0.0, seat=P.SEAT_W)


def _board(name, pack, x, y, z, stops, **kw):
    """Short stops on the floor round a flat board; `stops` are (end, axis, off its middle)."""
    body = pack.at(x, y, z - pack.size[2] / 2)
    up = P.STOP_TOP - body.lo[2]
    return Cradle(name, body, (), gap=P.STOP_GAP, stops=tuple(Stop(end, P.STOP_L / 2, P.STOP_T, up, P.STOP_GAP, off, axis) for end, axis, off in stops), **kw)


def _battery():
    """One rib behind the battery, one in front, one at its outer end."""
    body, up = P.BATTERY.at(P.BAT_X, P.BAT_Y, P.BAT_Z - P.BAT[2] / 2), P.RIB_TOP
    rib = lambda end, axis, a, b: Stop(end, (b - a) / 2, P.RIB_T, up - body.lo[2], P.FIT, (a + b - P.BAT[1 - axis]) / 2, axis)  # noqa: E731
    return Cradle("battery", body, (), gap=P.FIT, stops=(rib(-1, 0, P.RIB_END, P.BAT[1] - P.RIB_END), rib(-1, 1, *P.RIB_BACK), rib(1, 1, *P.RIB_FRONT)))


IN = P.POD_X0 + P.WALL                                          # inner wall of a pod
CHASSIS = Chassis(
    # one room in each pod: the gap between the pods is kept out
    Shell(P.PLAN, P.WALL, P.BELLY_Z, P.FLOOR_Z, P.LID_Z0, keep=((-IN, IN, -P.POD_Y, P.POD_Y),),
          corner_r=P.SOFT_R * P.UPRIGHT, notch_r=P.SOFT_R * P.UPRIGHT, floor_r=P.SOFT_R),
    Lid(P.PLAN, P.LID_Z0, P.TOP_Z),
    motors=(_motor(),),
    bays=(_battery(),
          _board("receiver", P.RECEIVER, P.RX_X, P.RX_Y, P.RX_Z, ((-1, 0, 0), (-1, 1, 0), (1, 1, 0))),
          _board("weapon ESC", P.WEAPON_ESC, P.WESC_X, P.WESC_Y, P.WESC_Z, ((1, 0, P.STOP_L / 2), (1, 1, 0)), lifts=False)),
)


def board_pegs():
    """Pegs under the right lid that hold both boards down."""
    top = [(P.RX_X + k * P.PEG_SPLIT, P.RX_Y, P.RX_Z + P.RX_SIZE[2] / 2) for k in (-1, 1)]
    top += [(P.WESC_X, P.WESC_Y + k * P.PEG_SPLIT, P.WESC_Z + P.WESC_SIZE[2] / 2) for k in (-1, 1)]
    return [rod_z(P.PEG_R, z + P.LOOSE, P.LID_Z0 + 0.5, x, y) for x, y, z in top]


def screw_column(x, y):
    """Screw boss grown out of the nearest wall, its underside a 45 degree ramp so it prints without support."""
    r, z0, z1 = P.BOSS_R, P.LID_Z0 - P.BOSS_L, P.LID_Z0
    side = P.POD_X1 - x < P.POD_Y - abs(y)                     # the outer wall is the nearest one
    reach = (P.POD_X1 - x if side else P.POD_Y - abs(y))
    ramp = extrude_yz([(-r, z1), (reach, z1), (reach, z0 - reach - r), (-r, z0)], -r, r)
    return bd.Pos(x, y, 0) * bd.Rot(0, 0, -90 if side else (180 if y < 0 else 0)) * ramp


def well(big):
    """Room round the wheel, open to the wheel's slot: the pod's outside goes on round it."""
    room = pod_block(P.WALL, P.FLOOR_Z, P.LID_Z0 + 1, big) & span(P.WELL_X, P.POD_X1, -P.POD_Y, P.WELL_Y, P.BELLY_Z, P.TOP_Z)
    for r, (x, y) in ((P.WELL_R, (P.WELL_X, P.WELL_Y)), (P.SOFT_R * P.UPRIGHT, (P.WELL_X, P.WALL - P.POD_Y)), (P.SOFT_R * P.UPRIGHT, (P.POD_X1 - P.WALL, P.WELL_Y))):
        room = bd.fillet([e for e in room.edges().filter_by(bd.Axis.Z) if (e.center() - bd.Vector(x, y, e.center().Z)).length < P.LOOSE], r)
    return bd.fillet(room.edges().group_by(bd.Axis.Z)[0], P.SOFT_R)


def ledge():
    """Ledge under the cut-back front corner of the right lid."""
    low = P.LID_Z0 - P.WALL
    room = pod_block(P.WALL, P.FLOOR_Z, low, False)
    room = bd.fillet(room.edges().group_by(bd.Axis.Z)[-1], P.SOFT_R)
    shelf = (lid_corner(P.WALL / 2, low - P.BEVEL, P.LID_Z0) & pod_block(P.WALL / 2, P.FLOOR_Z, P.TOP_Z, False)) - room
    return round_rim(one(shelf + span(P.POD_X0, IN, P.POD_Y + P.CORNER[-1][1] - P.WALL, P.POD_Y, low, P.TOP_Z)))


def round_rim(body):
    """Round corner where the inner wall stands on the rim of the pod, or on the ledge."""
    rim = [e for e in body.edges().filter_by(bd.Axis.Y) if abs(e.center().X - IN) < P.LOOSE and abs(e.center().Z - P.LID_Z0) < P.LOOSE]
    return bd.fillet(rim, P.SOFT_R)


def pod(big):
    """Outside of the right pod with the well for its wheel."""
    body = pod_block(0, P.BELLY_Z, P.LID_Z0, big) - well(big)
    return round_rim(one(body + span(P.POD_X0, IN, -P.POD_Y, P.POD_Y, P.LID_Z0 - 1, P.TOP_Z)))


def screw_bosses(big):
    """What the lid screws and the fork bracket's screws of one pod go into."""
    inside = pod_block(P.WALL / 2, P.FLOOR_Z, P.LID_Z0, big)
    out = [screw_column(x, y) & inside for x, y in P.LID_SCREWS]
    return out + [rod_y(P.BR_BOSS_R, P.POD_Y - P.BR_TAP_L - P.WALL / 2, P.POD_Y - P.WALL / 2, x, P.BR_SCREW_Z) for x in P.BR_SCREW_X]


def pod_holes():
    """Everything drilled or cut after the corners are rounded."""
    cut = wheel_slot()
    for x, y in P.LID_SCREWS:
        cut += rod_z(P.M2_TAP / 2, P.LID_Z0 - P.BOSS_L + P.BOSS_SKIN, P.TOP_Z, x, y)
    for x in P.BR_SCREW_X:
        cut += rod_y(P.M2_TAP / 2, P.POD_Y - P.BR_TAP_L, P.POD_Y + 1, x, P.BR_SCREW_Z)
    return cut


def duct(x, top):
    """Wire way through the rear beam, its long edges round."""
    y0, y1 = -P.POD_Y + P.WALL, P.BEAM_Y - P.WALL
    way = span(-x, x, y0 + P.WALL, y1, P.FLOOR_Z, top)                  # past the round corners of the pods
    room = span(-P.POD_X0, P.POD_X0, y0, y1, P.FLOOR_Z, top)
    room = bd.fillet(room.edges().filter_by(bd.Axis.Z), P.SOFT_R * P.UPRIGHT)
    room = bd.fillet(room.edges().group_by(bd.Axis.Z)[-1] + room.edges().group_by(bd.Axis.Z)[0], P.SOFT_R)
    return room + bd.fillet(way.edges().filter_by(bd.Axis.X), P.SOFT_R)


def outside():
    """Both pods and the hollow beam between them, which the rooms are cut from."""
    beam = span(-P.POD_X0 - P.WALL / 2, P.POD_X0 + P.WALL / 2, -P.POD_Y, P.BEAM_Y, P.BELLY_Z, P.TOP_Z)
    body = pod(False) + flip(pod(True)) + beam
    corner = [e for e in body.edges().filter_by(bd.Axis.Z) if abs(abs(e.center().X) - P.POD_X0) < P.LOOSE and abs(e.center().Y - P.BEAM_Y) < P.LOOSE]
    return bd.fillet(corner, P.SOFT_R)


def by_a_board(edge):
    """The low stops round the two boards stay square: the boards lie right against them."""
    at = edge @ 0.5
    boxes = [bay.body.grown(P.STOP_GAP + P.STOP_T + P.LOOSE) for bay in CHASSIS.bays[1:]]
    return at.Z < P.STOP_TOP + P.LOOSE and any(b.lo[0] < at.X < b.hi[0] and b.lo[1] < at.Y < b.hi[1] for b in boxes)


def grew(before, after):
    """A round inside corner only adds material; the kernel sometimes swallows a small stop instead."""
    return after.volume > before.volume


def chassis():
    wall = (P.POD_X0 - 1, IN + 1)
    adds = [ledge(), *screw_bosses(False), *(flip(b) for b in screw_bosses(True))]
    # wires run through the beam; the duct stays under the lids
    cuts = [duct(IN + P.WALL / 2, P.LID_Z0 - P.DUCT_DROP), pod_holes(), flip(pod_holes())]
    body = CHASSIS.tub(adds, cuts, outside(), finish=partial(ease, radii=P.FOOT_RS, pick=lambda e: not by_a_board(e), checks=(grew,), passes=2, upright=P.UPRIGHT))
    # stator plate: bolted to the inner wall and the phase leads pass through it
    for y in P.PLATE_BOLT_Y:
        body -= rod_x(P.M2_CLEAR / 2, *wall, y, P.PLATE_BOLT_Z)
    body -= rod_x(P.PHASE_R, *wall, P.PHASE_Y, P.PHASE_Z)
    # left upright stands in a gap of the inner wall, bolted from below
    half = P.PLATE_HALF + P.LOOSE
    foot = span(P.POD_X0 - 1, P.POD_X0 + P.UPRIGHT_T + P.FIT, P.AXIS_Y - half, P.AXIS_Y + half, P.FLOOR_Z, P.TOP_Z + 1)
    foot = bd.fillet(foot.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.FOOT_R - P.LOOSE)
    for y in P.FOOT_BOLT_Y:
        foot += rod_z(P.M2_CLEAR / 2, P.BELLY_Z - 1, P.FLOOR_Z + 1, P.POD_X0 + P.UPRIGHT_T / 2, y)
    lx, ly, lz = P.SW_POCKET
    body -= flip(foot) + span(P.SW_X - lx / 2, P.SW_X + lx / 2, -P.POD_Y - 1, P.SW_Y + ly / 2, P.SW_Z - lz / 2, P.SW_Z + lz / 2)
    return one(body)


def lid_corner(grow, z0, z1):
    """Front inner corner the right lid leaves open (photo: the edge runs back from the front to the motor)."""
    pts = [(P.POD_X0 + x + grow, P.POD_Y + y - (grow if y else 0)) for x, y in P.CORNER]
    return extrude_xy([(P.POD_X0, P.POD_Y), *pts, (P.POD_X0, pts[-1][1])], z0, z1)


def lid(big):
    """Right top plate with two rails that hold the gearmotor down."""
    plate = pod_block(0, P.LID_Z0, P.TOP_Z, big) & span(P.POD_X0 + P.WALL + P.LOOSE, P.POD_X1, -P.POD_Y, P.POD_Y, P.LID_Z0, P.TOP_Z)
    for side in (-1, 1):
        plate += rail(P.MOTOR_X, P.WHEEL_Y + side * P.RAIL_Y, P.RAIL_L, P.RAIL_T, P.MOTOR.height / 2 + P.FIT)
    # the tub's inner wall is rounded into its rim, so the lid's lower inner edge is bevelled
    inner = [e for e in plate.edges().filter_by(bd.Axis.Y) if e.center().X < P.POD_X0 + 2 and abs(e.center().Z - P.LID_Z0) < P.LOOSE]
    return bd.chamfer(inner, P.SOFT_R * P.BEVEL)


def rail(x, y, lx, ly, z0):
    """Rib under a lid, down to `z0`."""
    return span(x - lx / 2, x + lx / 2, y - ly / 2, y + ly / 2, z0, P.LID_Z0 + 0.5)


def lid_holes():
    """Wheel slot and lid screws with their counterbores."""
    cut = wheel_slot()
    for x, y in P.LID_SCREWS:
        cut += rod_z(P.M2_CLEAR / 2, P.LID_Z0 - 1, P.TOP_Z + 1, x, y) + rod_z(P.LID_HEAD_R, P.TOP_Z - P.LID_HEAD_D, P.TOP_Z + 1, x, y)
    return cut


def lid_r():
    plate = lid(False) - lid_corner(0, P.LID_Z0 - 1, P.TOP_Z + 1)
    for peg in board_pegs():
        plate += peg
    plate = soften_closed(one(plate), P.SOFT_R, passes=3)
    return one(plate - lid_holes() - rod_z(P.LEAD_R + P.LOOSE, P.LID_Z0 - 1, P.TOP_Z + 1, P.LEAD_X, P.LEAD_Y))


def lid_l():
    half = P.PLATE_HALF + 2 * P.FIT
    y0, y1 = P.BAT_Y - P.BAT_RAIL_L / 2, P.BAT_Y + P.BAT_RAIL_L / 2
    plate = flip(lid(True) - span(P.POD_X0, P.POD_X0 + P.UPRIGHT_T + P.FIT, P.AXIS_Y - half, P.AXIS_Y + half, P.LID_Z0 - 1, P.TOP_Z + 1))
    for side in (-1, 1):
        plate += rail(P.BAT_X + side * P.BAT_RAIL_X, P.BAT_Y, P.RAIL_T, P.BAT_RAIL_L, P.BAT_Z + P.BAT[2] / 2 + P.FIT)
    edge = -P.POD_X0 - P.UPRIGHT_T - P.BAT_STOP                 # rib that keeps the battery off the motor shaft
    plate += span(edge, edge + P.RIB_T, y0, y1, P.BAT_Z, P.LID_Z0 + 0.5)
    return one(soften_closed(one(plate), P.SOFT_R, passes=3) - flip(lid_holes()))


# ------------------------------------------------------------------------------------------------ weapon supports
def upright_outline(z0, top_r):
    """(y, z) face: straight foot, round top about the weapon axis, ear round the lock pin."""
    foot = bd.Pos(P.AXIS_Y, (z0 + P.AXIS_Z) / 2) * bd.Rectangle(2 * P.PLATE_HALF, P.AXIS_Z - z0)
    ring = bd.Pos(P.AXIS_Y, P.AXIS_Z) * bd.Circle(top_r)
    ear = bd.make_hull((bd.Pos(P.PIN_Y, P.PIN_Z) * bd.Circle(P.PIN_R + P.EAR_R)).edges() + (bd.Pos(P.AXIS_Y, P.AXIS_Z) * bd.Circle(P.NECK_R)).edges())
    return bd.Plane.YZ * (foot + ring + ear)


def upright_r():
    x0, x1 = P.PLATE_X, P.POD_X0
    plate = bd.Pos(x0, 0, 0) * bd.extrude(upright_outline(P.BELLY_Z, P.CUP_R), x1 - x0)
    cut = (x0 - 1, x1 + 1)
    plate -= rod_x(P.STATOR_BORE, *cut, P.AXIS_Y, P.AXIS_Z) + rod_x(P.PIN_R + P.LOOSE, *cut, P.PIN_Y, P.PIN_Z)
    plate -= rod_x(P.PHASE_R, *cut, P.PHASE_Y, P.PHASE_Z)
    for a in P.STATOR_ANG:
        plate -= rod_x(P.M3_CLEAR / 2, *cut, *P.on_axis(P.BOLT_R, a))
    for y in P.PLATE_BOLT_Y:
        plate -= rod_x(P.INSERT_R, *cut, y, P.PLATE_BOLT_Z)
    return one(plate)


def upright_l():
    x0, x1 = -P.POD_X0 - P.UPRIGHT_T, -P.POD_X0
    plate = bd.Pos(x0, 0, 0) * bd.extrude(upright_outline(P.FLOOR_Z, P.PLATE_HALF), x1 - x0)
    cut = (x0 - 1, x1 + 1)
    plate -= rod_x(P.BEAR_R, x1 - P.BEAR_T, x1 + 1, P.AXIS_Y, P.AXIS_Z) + rod_x(P.MSHAFT_R + P.SHOULDER, *cut, P.AXIS_Y, P.AXIS_Z)
    plate -= rod_x(P.PIN_R + P.LOOSE, *cut, P.PIN_Y, P.PIN_Z)
    for y in P.FOOT_BOLT_Y:
        plate -= rod_z(P.M2_TAP / 2, P.FLOOR_Z - 1, P.FLOOR_Z + P.FOOT_TAP_L, (x0 + x1) / 2, y)
    # hidden below the lid: only the two feet and a web between them carry load
    half, foot, r = P.WINDOW
    window = span(*cut, P.AXIS_Y - half, P.AXIS_Y + half, P.FLOOR_Z + foot, P.LID_Z0 - 1)
    plate -= bd.fillet(window.edges().filter_by(bd.Axis.X), r)
    plate = bd.fillet(plate.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[0], P.FOOT_R)
    return one(plate)


def wbearing():
    x0, x1 = -P.POD_X0 - P.BEAR_T, -P.POD_X0
    return one(rod_x(P.BEAR_R, x0, x1, P.AXIS_Y, P.AXIS_Z) - rod_x(P.MSHAFT_R, x0 - 1, x1 + 1, P.AXIS_Y, P.AXIS_Z))


# ------------------------------------------------------------------------------------------------ rotor (disc frame)
def disc_xy(world_deg, r):
    """Disc-frame (x, y) of a point at `world_deg` from +Y towards +Z."""
    a = math.radians(world_deg)
    return -r * math.sin(a), r * math.cos(a)


def weapon():
    """Laser cut disc: two spiral flanks with a tooth step between them, two crescent windows."""
    n, edges = P.FLANK_PTS, []
    pts = lambda k: [bd.Vector(r * math.cos(a), r * math.sin(a)) for a, r in (  # noqa: E731
        (2 * math.pi / P.TEETH * (k + i / n), P.DISC_R - P.TOOTH * (1 - i / n)) for i in range(n + 1))]
    flanks = [pts(k) for k in range(P.TEETH)]
    for k, f in enumerate(flanks):
        edges += [bd.Spline(*f), bd.Line(f[-1], flanks[(k + 1) % P.TEETH][0])]
    face = bd.make_face(bd.Wire(edges))
    roots = [v for v in face.vertices() if abs(math.hypot(v.X, v.Y) - (P.DISC_R - P.TOOTH)) < P.LOOSE]
    face = bd.fillet(roots, P.TOOTH_R)
    web = math.degrees(math.atan2(*reversed(disc_xy(P.PIN_DEG, 1))))   # the web carries the lock pin hole
    for a in (web + 90, web - 90):
        s, m = P.WIN_HALF, math.radians(a)
        arc = lambda r, d0, d1: bd.CenterArc((0, 0), r, d0, d1 - d0)  # noqa: E731
        o, i = arc(P.WIN_R1, a - s, a + s), arc(P.WIN_R0, a - s, a + s)
        win = bd.make_face(bd.Wire([o, bd.Line(o @ 1, i @ 1), i, bd.Line(i @ 0, o @ 0)]))
        face -= bd.fillet(win.vertices(), P.WIN_BLEND)
    disc = bd.Pos(0, 0, -P.DISC_T / 2) * bd.extrude(face, P.DISC_T)
    disc -= rod_z(P.MSHAFT_R + P.SLIP, -P.THRU, P.THRU) + rod_z(P.PIN_R + P.LOOSE, -P.THRU, P.THRU, *disc_xy(P.PIN_DEG, P.PIN_OFF * math.sqrt(2)))
    for a in P.BELL_ANG:
        x, y = disc_xy(a, P.BOLT_R)
        disc -= rod_z(P.M3_CLEAR / 2, -P.THRU, P.THRU, x, y)
        disc -= bd.Pos(x, y, -P.DISC_T / 2 + (P.CSK_K + P.CSK_GAP) / 2) * bd.Cone(P.CSK_R + P.CSK_GAP, P.M3_CLEAR / 2, P.CSK_K + P.CSK_GAP)
    return one(disc)


def whub():
    """Black printed spacer between the bell and the disc."""
    z0, z1 = P.DISC_T / 2, P.DISC_T / 2 + P.HUB_T
    hub = rod_z(P.WHUB_R, z0, z1) - rod_z(P.MSHAFT_R + P.SLIP, 0, P.THRU)
    for a in P.BELL_ANG:
        hub -= rod_z(P.M3_CLEAR / 2, 0, P.THRU, *disc_xy(a, P.BOLT_R))
    return one(hub)


# ------------------------------------------------------------------------------------------------ forks
def bracket_r():
    """Fork bracket: flange on the pod's front wall, two lugs outside the tines, a spacer between them; the tines' tongues
    sit in slots of the flange, so one cross bolt only has to hold them in."""
    y0, y1 = P.POD_Y, P.POD_Y + P.LUG_L
    part = span(P.BR_X0, P.BR_X1, y0, y0 + P.BR_T, P.BR_Z0, P.BR_Z1)
    part = bd.fillet(part.edges().filter_by(bd.Axis.Y), P.BR_CORNER_R)
    half = P.TINE_T / 2
    a, b = P.TINE_X[0] - half, P.TINE_X[1] + half
    for x0, x1 in ((a - P.LUG_T, a), (b, b + P.LUG_HEAD)):
        lug = span(x0, x1, y0, y1, P.LUG_Z0, P.LUG_Z1)
        part += bd.fillet([e for e in lug.edges().filter_by(bd.Axis.X) if e.center().Y > y0 + 1], P.LUG_CORNER_R)
    part += span(a, b, y0, y1, P.PIVOT_Z - P.SPACER_H / 2, P.PIVOT_Z + P.SPACER_H / 2)
    # the flange reaches down behind the lugs, so their roots are rounded all the way
    part += span(a - P.LUG_T - P.ROOT, b + P.LUG_HEAD + P.ROOT, y0, y0 + P.BR_T, P.LUG_Z0, P.BR_Z1 - P.BR_CORNER_R)
    part = soften_closed(one(part), P.SOFT_R, passes=3)
    for x in P.TINE_X:
        gap = half + P.TINE_FIT                                # tongue slot, open below, its end drilled round
        part -= span(x - gap, x + gap, y0 + P.BR_T, y1 + 1, P.LUG_Z0 - 1, P.BR_Z1)
        part -= span(x - gap, x + gap, y0 - 1, y0 + P.BR_T + 1, P.LUG_Z0 - 1, P.TONGUE_Z1 - half) + rod_y(P.SOFT_R, y0 - 1, y0 + P.BR_T + 1, x, P.TONGUE_Z1 - half)
    bolt = rod_x(P.M2_CLEAR / 2, a - P.LUG_T, b + P.LUG_HEAD, P.PIVOT_Y, P.PIVOT_Z)
    bolt += rod_x(P.INSERT_R, a - P.LUG_T - 1, a - P.LUG_T + P.INSERT_L, P.PIVOT_Y, P.PIVOT_Z)     # heat-set insert, bolt tension seats it
    cone = bd.Cone(P.INSERT_R, P.M2_CLEAR / 2, P.INSERT_CONE)
    bolt += bd.Pos(a - P.LUG_T + P.INSERT_L + P.INSERT_CONE / 2, P.PIVOT_Y, P.PIVOT_Z) * bd.Rot(0, 90, 0) * cone
    for x in P.BR_SCREW_X:
        bolt += rod_y(P.M2_CLEAR / 2, y0 - 1, y1, x, P.BR_SCREW_Z)
    return one(part - bolt)


def tine(x):
    """Laser cut steel tine: tongue into the bracket, deep root between the lugs, slim nose with the photo's step."""
    lerp = lambda t: P.TINE_ROOT_Y1 + t * (P.TIP_Y - P.TINE_ROOT_Y1)  # noqa: E731
    z_hi, z_lo = P.PIVOT_Z + P.TINE_HI, P.PIVOT_Z + P.TINE_LO
    top = lambda t: z_hi + t * (P.TIP_Z + P.NOSE_H + P.STEP_D - z_hi)  # noqa: E731
    s, e = P.STEP_AT, P.STEP_AT + P.STEP_L
    pts = [(P.TONGUE_Y, z_lo), (P.TINE_ROOT_Y1, z_lo), (lerp(1), P.TIP_Z), (lerp(1), top(1) - P.STEP_D),
           (lerp(e), top(e) - P.STEP_D), (lerp(s), top(s)), (P.TINE_ROOT_Y1, z_hi), (P.TINE_ROOT_Y0, z_hi), (P.TINE_ROOT_Y0, P.TONGUE_Z1), (P.TONGUE_Y, P.TONGUE_Z1)]
    part = extrude_yz(pts, x - P.TINE_T / 2, x + P.TINE_T / 2)
    inner = [k for k in part.edges().filter_by(bd.Axis.X)
             if min((k.center() - bd.Vector(x, *c)).length for c in ((lerp(e), top(e) - P.STEP_D), (P.TINE_ROOT_Y0, z_hi))) < P.LOOSE]
    return one(bd.fillet(inner, P.STEP_R) - rod_x(P.M2_BOLT / 2, x - P.TINE_T, x + P.TINE_T, P.PIVOT_Y, P.PIVOT_Z))


# ------------------------------------------------------------------------------------------------ wheels, lead
def wheel():
    """22 mm wheel, ribbed tyre, printed hub with a D bore (axle frame, axis = X)."""
    w = P.WHEEL_W / 2
    bore = rod_x(P.SHAFT_R, -w - 1, w + 1) & span(-P.THRU, P.THRU, -2, 2, -P.SHAFT_R - P.BORE_SQUEEZE, P.SHAFT_FLAT)
    body = rod_x(P.WHEEL_R, -w, w)
    for side in (-1, 1):                                        # lightened: rim, 3 mm web, hub
        x0, x1 = sorted((side * P.WEB_T / 2, side * (w + 1)))
        body -= rod_x(P.RIM_R, x0, x1) - rod_x(P.HUB_R, x0, x1)
    for k in range(P.TREADS):
        body -= bd.Rot(360 / P.TREADS * k, 0, 0) * bd.Pos(0, 0, P.WHEEL_R) * bd.Box(P.THRU, P.TREAD_W, 2 * P.TREAD_D)
    return one(body - bore)


def lead_wire():
    """Lead pair with a knot (cable tie) under the lid, so a tug never reaches the solder joints."""
    x, y, z = P.LEAD_BASE
    knot, bend = P.LID_Z0 - P.LOOSE, z + P.LEAD_BEND
    wire = rod(P.LEAD_R, (x, y, knot - P.KNOT_L), (x, y, bend)) + rod(P.LEAD_R, (x, y, bend), P.SLEEVE_A)
    return one(wire + bd.Pos(x, y, bend) * bd.Sphere(P.LEAD_R) + rod_z(P.KNOT_R, knot - P.KNOT_L, knot, x, y))


def lead_sleeve():
    """Heat-shrink from the wires to the plug, hollow only where the drawn wire end reaches into it."""
    a = bd.Vector(*P.SLEEVE_A)
    wire = bd.Plane(a, z_dir=a - bd.Vector(P.LEAD_X, P.LEAD_Y, P.TOP_Z + P.LEAD_BEND)) * bd.Circle(P.LEAD_R)
    return one(rod(P.SLEEVE_R, P.SLEEVE_A, P.SLEEVE_B) - bd.extrude(wire, P.LEAD_BEND, both=True))


def lead_plug():
    a, b = bd.Vector(*P.SLEEVE_B), bd.Vector(*P.PLUG_B)
    return one(bd.extrude(bd.Plane(a, x_dir=(0, 1, 0), z_dir=b - a) * bd.Rectangle(P.PLUG_H, P.PLUG_W), (b - a).length))


PARTS = {"chassis": chassis, "lid_r": lid_r, "lid_l": lid_l, "upright_r": upright_r, "upright_l": upright_l, "wbearing": wbearing,
         "weapon": weapon, "whub": whub, "wheel": wheel,
         "bracket_r": bracket_r, "bracket_l": lambda: flip(bracket_r()),
         "tine_r0": lambda: tine(P.TINE_X[0]), "tine_r1": lambda: tine(P.TINE_X[1]),
         "tine_l0": lambda: tine(-P.TINE_X[0]), "tine_l1": lambda: tine(-P.TINE_X[1]),
         "lead_wire": lead_wire, "lead_sleeve": lead_sleeve, "lead_plug": lead_plug}
