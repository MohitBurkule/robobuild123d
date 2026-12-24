"""Rammstein's core and the two carbon plates that sandwich it, from robot.cad.chassis.

The core is a tub: floor, side walls, end walls behind and ahead of the motors, a wing on either side between the guards'
lugs. The top plate is its lid. Unlike other tubs its motor bays go right through the floor: the motors lie between TPU
pads on the two plates, and the bolts on either side of each motor pair clamp them.
"""
import math

import build123d as bd

from robot.cad.chassis import Chassis, Cradle, Lid, MotorSeat, Plan, Post, Shell, Stop
from robot.cad.parts_lib import both, extrude_z, plan_profile, rect, span as slab
from robot.cad.rounding import soften_plan
from robot.shapes import pair

from . import params as P
from .common import holes, insert_bore, round_floor, rounded_slab

BUMPER_INSET = P.BUMPER_WALL * math.sqrt(1 + P.LEAN ** 2)     # along y: the leaning wall is BUMPER_WALL thick square to its face
FAR = 1.0                     # past the face that a cutter opens
NEAR = P.FIT                  # finds an edge again


# ---- what goes in -------------------------------------------------------------------------------------------------
def motor_seat(end, y):
    """A rib on either side of the motor, up to the top plate. The pocket's round corners lie inside its clearance."""
    return MotorSeat(f"motor {end}", P.MOT, P.MOTOR_X, y, 0.0, ((P.BAY_BACK - P.HOOK, P.TONGUE - P.WALL / 2),), P.RIB, P.MOTOR_FIT,
                     slip=P.MOTOR_FIT, slot_gap=P.SHAFT_ROOM, grip=P.CORE_Z + P.MOT.height / 2, under=0.0, way=0.0)


def shelf(name, body, inset, *stops):
    """Two ribs that carry a flat part up against the top plate, their cheeks up to its middle."""
    ribs = [sorted((x - s * (inset - P.RIB / 2), x - s * (inset + P.RIB / 2))) for s, x in ((-1, body.lo[0]), (1, body.hi[0]))]
    return Cradle(name, body, tuple(map(tuple, ribs)), P.RIB, body.size[2] / 2, P.SNUG, stops=stops)


def end_stop(body):
    """Post against the right end of the battery or the ESC, just past the middle of the ESC's height."""
    return Stop(1, P.STOP, P.RIB, P.ESC_BOX.center[2] + P.STOP_OVER - body.lo[2], P.SNUG)


def hooks():
    """Spans of the two stops behind each right-hand motor can, one on either side of its terminals."""
    out = []
    for y in P.MOTOR_YS.values():
        for e in (1, -1):
            out.append((P.BAY_BACK - P.HOOK, P.BAY_BACK, *sorted((y + e * (P.RIB_IN - P.HOOK_REACH), y + e * P.RIB_OUT))))
    return out


SEATS = tuple(motor_seat(e, y) for e, y in P.MOTOR_YS.items())
SHELVES = (shelf("battery", P.BATTERY_BOX, P.WIRE_WAY, end_stop(P.BATTERY_BOX)), shelf("esc", P.ESC_BOX, P.RIB, end_stop(P.ESC_BOX)))


# ---- outside ------------------------------------------------------------------------------------------------------
def solid_spans():
    """Right-hand rectangles that stay solid: the side wall, thicker than the ribs, the ribs beside the motors, the hooks."""
    side = (P.TONGUE - P.WALL, P.TONGUE, P.CORE_Y0, P.CORE_Y1)
    ribs = [(b.lo[0], b.hi[0], b.lo[1], b.hi[1]) for m in SEATS for b in m.blocks(P.CORE_FLOOR) if b.hi[2] > 0]
    return [side, *ribs, *hooks()]


def mirrored(spans):
    return tuple(s for x0, x1, y0, y1 in spans for s in ((x0, x1, y0, y1), (-x1, -x0, y0, y1)))


def lid_plan(lean_at):
    """Outline of a carbon plate whose underside is `lean_at` above the bumper's: it keeps clear of the leaning tail."""
    back = P.GAP + BUMPER_INSET - P.LEAN * lean_at
    corners = ((P.NOTCH_IN + P.NOTCH_CLEAR[1], P.NOTCH_Y + back), (P.LOBE_IN + P.NOTCH_CLEAR[0], P.REAR_Y + back), (P.TONGUE, P.REAR_Y + back),
               (P.TONGUE, -P.BAND), (P.HALF_W, -P.BAND), (P.HALF_W, P.BAND), (P.TONGUE, P.BAND), (P.TONGUE, P.FRONT_Y))
    return Plan(tuple((x, y, P.PLATE_CORNER_R) for x, y in corners))


def plate(bottom):
    return Lid(lid_plan(bottom + P.POD_Z), bottom, bottom + P.PLATE_T)


PLAN = Plan(((P.TONGUE, P.CORE_Y0, 0), (P.TONGUE, -P.LUG_Y, 0), (P.WING_X, -P.LUG_Y, 0), (P.WING_X, P.LUG_Y, 0), (P.TONGUE, P.LUG_Y, 0),
             (P.TONGUE, P.CORE_Y1, 0)))
INNER_BOLTS = [(x, y) for x, y in P.MOTOR_BOLTS + P.SWITCH_BOLTS if P.CORE_Y0 < y < P.CORE_Y1]
CHASSIS = Chassis(
    Shell(PLAN, P.RIB, -P.CORE_Z, P.CORE_FLOOR, P.CORE_Z, tuple(Post(x, y, P.BOSS_R) for x, y in INNER_BOLTS), mirrored(solid_spans()),
          corner_r=P.PLAN_R, notch_r=0.0),
    plate(P.CORE_Z), motors=SEATS, bays=SHELVES,
)


def block():
    """The box with the side walls run back to the bumper, the outer bolt columns and the seats of the pod screws."""
    s = PLAN.sketch() + [bd.Pos(x, y) * bd.Circle(P.BOSS_R) for x, y in P.MOTOR_BOLTS + P.SWITCH_BOLTS]
    for spans in mirrored([(P.TONGUE - P.WALL, P.TONGUE, P.CORE_TAIL_Y, P.CORE_Y0), (P.BOLT_X, P.TONGUE, P.CORE_Y1, P.FRONT_Y)]):
        s += rect(*spans)
    return extrude_z(soften_plan(s, P.PLAN_R), -P.CORE_Z, P.CORE_Z)


# ---- openings -----------------------------------------------------------------------------------------------------
def motor_bays():
    """Pockets through the whole core, their corners just clear of the square gearboxes."""
    return [half for y in P.MOTOR_YS.values() for half in pair(rounded_slab(
        P.BAY_BACK, P.TONGUE - P.WALL, y - P.RIB_IN, y + P.RIB_IN, -P.CORE_Z - FAR, P.CORE_Z + FAR))]


def floor_windows():
    """The floor is open under the battery and the ESC, and in the two wings."""
    z = -P.CORE_Z - FAR, P.CORE_FLOOR
    wing = rounded_slab(P.TONGUE, P.WING_X - P.RIB, P.RIB - P.LUG_Y, P.LUG_Y - P.RIB, *z, r=P.PLAN_R)
    under = [rounded_slab(b.lo[0] + 2 * P.WIRE_WAY, b.hi[0] - 2 * P.WIRE_WAY, b.lo[1], b.hi[1], *z) for b in (P.BATTERY_BOX, P.ESC_BOX)]
    return [*pair(wing), *under]


def wire_tunnels():
    """Way for the wires through the ribs under the battery and the ESC."""
    return [slab(b.lo[0] - P.SNUG, b.hi[0] + P.SNUG, b.center[1] - P.WIRE_WAY, b.center[1] + P.WIRE_WAY, P.CORE_FLOOR, b.lo[2])
            for b in (P.BATTERY_BOX, P.ESC_BOX) if b.lo[2] > P.CORE_FLOOR]


def switch_room():
    """Space for the switch: its ears lie flush under the top plate, its body hangs between the two posts."""
    ear, body = P.BOSS_R + P.PLAN_R + P.GAP, P.SWITCH_BODY_L / 2 + P.FIT
    room = slab(-ear, ear, P.SWITCH_BOLTS[1][1] - P.BOSS_R - FAR, P.FRONT_Y + FAR, P.CORE_Z - P.SWITCH_FLANGE_T, P.CORE_Z + FAR)
    return room + rounded_slab(-P.BOSS_R - FAR, P.BOSS_R + FAR, P.SWITCH_Y - body, P.SWITCH_Y + body, P.SWITCH_INSERT_Z, P.CORE_Z + 2 * FAR,
                               axis=bd.Axis.X)


# ---- parts --------------------------------------------------------------------------------------------------------
def opened(body):
    """The floor opened, the posts' and hooks' upright edges round, then the foot of every wall that stands on the floor."""
    body = body - wire_tunnels() - motor_bays() - floor_windows()
    body = bd.fillet([e for e in body.edges().filter_by(bd.Axis.Z) if outer_corner(e.center())], P.RIB / 3)
    return round_floor(body, P.CORE_FLOOR, P.CORNER_R)


def outer_corner(c):
    """At a free corner of a shelf, an end stop or a hook's tip, away from the motor."""
    spots = [(P.BAY_BACK - P.HOOK, y + e * (P.RIB_IN - P.HOOK_REACH)) for y in P.MOTOR_YS.values() for e in (1, -1)]
    for bay in SHELVES:
        (_, y0, _), (_, y1, _) = bay.body.lo, bay.body.hi
        far = P.SNUG + P.RIB
        spots += [(x, y) for rib in bay.ribs for x in rib for y in (y0 - far, y1 + far, P.BAY_Y - P.WIRE_WAY, P.BAY_Y + P.WIRE_WAY)]
        stop = bay.stops[0].block(bay.body, P.CORE_FLOOR)
        spots += [(x, y) for x in (stop.lo[0], stop.hi[0]) for y in (stop.lo[1], stop.hi[1])]
    return any(math.hypot(s * c.X - x, c.Y - y) < NEAR for x, y in spots for s in (1, -1))


def core():
    z0, z1 = -P.CORE_Z - FAR, P.CORE_Z + FAR
    cuts = [switch_room(), *holes(P.MOTOR_BOLTS + P.SWITCH_BOLTS, P.M2_CLEAR, z0, z1)]
    # the switch inserts go in from below, so the screws pull them against a shoulder
    cuts += [bd.Pos(x, y, P.SWITCH_INSERT_Z) * insert_bore(P.SWITCH_INSERT_Z + P.CORE_Z) for x, y in P.SWITCH_BOLTS]
    cuts += pair(bd.Pos(P.TAB_X, P.FRONT_Y - P.INSERT_L, P.TAB_Z) * bd.Rot(90, 0, 0) * insert_bore(P.INSERT_L))
    return CHASSIS.tub(cuts=cuts, block=block(), finish=opened)


def bolt_holes(points, lid):
    return holes(points, P.M2_CLEAR, lid.bottom - FAR, lid.top + FAR)


def top_plate():
    lid, w = CHASSIS.lid_plate, P.LEVER[0] + 1.0
    slot = bd.extrude(bd.SlotOverall(P.LEVER[1] + P.LEVER_TRAVEL + w / 2, w, rotation=90), P.PLATE_T + 2 * FAR)
    slot = bd.Pos(0, P.SWITCH_Y + P.LEVER_Y - P.LEVER_TRAVEL / 2, lid.bottom - FAR) * slot
    return CHASSIS.lid(cuts=[*bolt_holes(P.MOTOR_BOLTS + P.BAND_BOLTS + P.SWITCH_BOLTS, lid), slot])


def bottom_plate():
    lid = plate(-P.PLATE_TOP)
    return lid.plate() - bolt_holes(P.MOTOR_BOLTS + P.BAND_BOLTS, lid)
