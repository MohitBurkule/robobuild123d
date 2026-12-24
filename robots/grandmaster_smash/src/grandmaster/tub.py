"""The green print: robot.cad.chassis between the wheels, and round it this robot's own outside: a frame round each wheel, the
front lugs that carry forks and uprights, and the bay with the lug that carries the weapon motor's plate."""

from functools import partial
from math import copysign

from robot.cad.chassis import Chassis, Clamp, Lid, MotorSeat, Pack, Plan, Post, Press, Rails, Shell
from robot.cad.rounding import along, near, soften, somewhere
from robot.shapes import box, one, pair, prism_z, rod_x, rod_y, rod_z, round_inside

from . import params as P

BATTERY, RECEIVER, ESC = (Pack.of(i).at(x, y, z - size[2] / 2) for i, size, (x, y, z) in
                          ((P.BATTERY, P.BAT, P.BAT_AT), (P.RECEIVER, P.RX, P.RX_AT), (P.WEAPON_ESC, P.ESC, P.ESC_AT)))
PLAN = Plan.rect(P.SIDE_X, P.Y_REAR, P.FRONT_DRUM)
SIDES = tuple((*sorted((s * P.FACE_X, s * P.SIDE_X)), P.Y_REAR, P.FRONT_DRUM) for s in (-1, 1))     # thicker walls at the gearboxes

CHASSIS = Chassis(
    Shell(PLAN, P.WALL, P.ZB, P.FLOOR_IN, P.LID_Z, tuple(Post(x, y, P.POST_R) for x, y in P.REAR_POSTS), SIDES, corner_r=0, notch_r=0),
    Lid(PLAN, P.LID_Z, P.ZT, P.LID_GAP),
    motors=(MotorSeat("drive", P.MOT, P.MOTOR_X0, P.WHEEL_Y, 0.0, (P.CHEEK_X,), P.CHEEK_T, P.SEAT_PLAY, slot_gap=P.SHAFT_ROOM,
                      grip=P.CHEEK_TOP + P.MOT.height / 2, under=P.SEAT_PLAY),),
    bays=(Rails("battery", BATTERY, P.RAIL_T, P.RAIL_UP, P.FIT, P.RAIL_SHARE, skip=("-y",)),),
    presses=(Press("battery", BATTERY, P.PRESS_T, P.PRESS_L, P.PRESS_GAP),),
    clamp=Clamp(0, P.STOP_HALF, over=P.KEY_ROOM),
    loose=(("receiver", RECEIVER), ("weapon esc", ESC)),
)

WELL = (P.WHEEL_Y - P.WHEEL_R - P.RUN, P.WHEEL_Y + P.WHEEL_R + P.RUN)     # y of the opening round a wheel
LUG_X0 = P.PLATE_X0 - P.LUG_T
BAY_Y0 = P.FRONT_DRUM - P.WALL
RIB_Y1 = P.UP_Y - P.UP_W / 2 - P.SEAT_PLAY                                # the forks' and uprights' back edges bear here


def plate_slot(z0):
    """Slot in the tub front (and lid edge) that the motor plate's root drops into."""
    return box(P.PLATE_X0, P.PLATE_X1 + P.PLATE_SLOT, P.PLATE_Y0 - P.PLATE_SLOT, P.FRONT_DRUM + P.WALL, z0, P.ZT + P.EPS)


def _frame():
    """Round the right wheel: rear bar, outer bar and front pad, stepped down inboard for the lid's ears; and the front lug."""
    x, y0, y1, (dx, dy) = P.HALF_W, P.Y_REAR, P.Y_FRONT, P.REAR_CUT
    bars = prism_z([(P.SIDE_X, y0), (x - dx, y0), (x, y0 + dy), (x, y1), (P.LUG_IN, y1), (P.LUG_IN, BAY_Y0), (P.SIDE_X, BAY_Y0)], P.ZB, P.ZT)
    well = box(P.SIDE_X, x - P.END_BAR, *WELL, P.ZB - P.EPS, P.ZT + P.EPS)
    return bars - well - box(P.LUG_IN - P.EPS, P.EAR_X1, y0 - P.EPS, y1 + P.EPS, P.LID_Z, P.ZT + P.EPS)


def _block():
    """The outside, with the room of the bay beside the motor plate already open to the tub."""
    bay = box(P.BAY_X, P.PLATE_X0, BAY_Y0, P.FRONT_BAY, P.ZB, P.LID_Z)
    room = box(P.BAY_X + P.WALL, LUG_X0, BAY_Y0 - P.EPS, P.FRONT_BAY - P.WALL, P.FLOOR_IN, P.LID_Z + P.EPS)
    body = CHASSIS.shell.block() + bay - room
    for half in pair(_frame()):
        body = body + half
    return body


def _rounded(body):
    """Upright inside corners, then the foot of the plate lug and of the wall beside it; the square seats of the forks go on last."""
    def foot(p):
        return abs(p.Z - P.FLOOR_IN) < P.EPS and LUG_X0 - P.EPS < p.X < P.PLATE_X1 + P.LUG_T and BAY_Y0 - P.EPS < p.Y < P.FRONT_BAY - P.WALL
    nose = [(x - copysign(P.POST_R, x), y + P.POST_R, 0) for x, y in P.REAR_POSTS]
    body = body.fillet(P.POST_R - P.PRESS_GAP, body.edges().filter_by(along("Z")).filter_by(near(nose, P.PRESS_GAP)))    # room for the leads
    body = soften(round_inside(body, P.CORNER_R), P.FOOT_R, somewhere(foot))
    for rib in pair(box(P.UP_X0 + P.EPS, P.LUG_IN + P.EPS, RIB_Y1 - P.RIB_T, RIB_Y1, P.ZB, P.LID_Z)):
        body = body + rib
    return body


def _root_slot():
    """Way for the motor plate's root through the floor and the wall over it. A round relief runs up each inner corner, so that no
    sharp one is left, and the slot stays short enough to hide the leads behind it."""
    x0, x1, y, k = P.PLATE_X0, P.PLATE_X1 + P.PLATE_SLOT, P.PLATE_Y0 - P.PLATE_SLOT, P.SLOT_R / 2 ** 0.5
    slot = box(x0, x1, y, P.FRONT_DRUM + P.WALL, P.ZB - P.EPS, P.FLOOR_IN + P.EPS)
    return [slot, *(rod_z(P.SLOT_R, P.ZB - P.EPS, P.LID_Z + P.EPS, x, y + k) for x in (x0 + k, x1 - k))]


def _holes():
    bore = P.INSERT_R - P.INSERT_BITE
    out = [rod_z(bore, P.LID_Z - 2 * P.INSERT_L, P.LID_Z + P.EPS, x, y) for x, y in P.REAR_POSTS + P.FRONT_POSTS]
    out += [rod_x(bore, LUG_X0 - P.EPS, P.PLATE_X0 + P.EPS, y, z) for y, z in P.PLATE_BOLTS]
    out.append(rod_y(P.LEAD_R, P.FRONT_BAY - P.WALL - P.EPS, P.FRONT_BAY + P.EPS, P.LEAD_X, P.LEAD_Z))
    for z in (-P.BOLT_Z, P.BOLT_Z):
        out += pair(rod_x(P.M3_PILOT, P.LUG_IN - P.EPS, P.SIDE_X + P.BOLT_PAST, P.UP_Y, z))
    seat = rod_z(P.RELIEF_R, P.ZB - P.EPS, P.ZT + P.EPS, P.LUG_IN - P.FIT, P.UP_Y - P.UP_W / 2 + P.FIT)
    return [*out, *pair(seat)]


def tub():
    return CHASSIS.tub(cuts=[*_holes(), plate_slot(P.FLOOR_IN), *_root_slot()], block=_block(), finish=_rounded)


# ---------------------------------------------------------------- lid
def _ears():
    """What the lid covers outside the tub's plan: the front lugs, the inner strip of the wheel frames, the bay."""
    x0, x1, z = P.SIDE_X - 2 * P.WALL, P.EAR_X1 - P.LID_GAP, (P.LID_Z, P.ZT)
    right = [box(P.LUG_IN, P.SIDE_X - P.LID_GAP, BAY_Y0, P.EAR_Y1, *z),
             box(x0, x1, P.Y_REAR + P.LID_GAP, WELL[0], *z), box(x0, x1, WELL[1], P.Y_FRONT, *z)]
    bay = box(P.BAY_X + P.LID_GAP, P.PLATE_X0 - P.LID_GAP, BAY_Y0, P.FRONT_BAY - P.LID_GAP, *z)
    return [bay, *(half for ear in right for half in pair(ear))]


def _tongues():
    """Behind each can, over its upper solder tab: the motor cannot slide in."""
    back = P.MOTOR_X0 + P.MOT.tail - P.SEAT_PLAY
    return pair(box(back - P.STOP_T, back, P.WHEEL_Y - P.STOP_HALF, P.WHEEL_Y + P.STOP_HALF, P.STOP_Z, CHASSIS.lid_plate.root))


def _esc_cradle():
    """Weapon ESC hangs under the lid: two printed walls along it, end stops, and a lip under each long edge."""
    (ex, ey, _), low, root = ESC.center, ESC.lo[2] - P.PRESS_GAP, CHASSIS.lid_plate.root
    hx, hy = P.ESC[0] / 2 + P.ESC_FIT, P.ESC[1] / 2 + P.ESC_FIT
    out_x, out_y, lip = hx + P.ESC_WALL, hy + P.ESC_WALL, low - P.LIP_T
    walls = [box(ex - hx, ex + hx, ey + hy, ey + out_y, lip, root), box(ex - P.ESC_CLIP, ex + P.ESC_CLIP, ey - out_y, ey - hy, lip, root)]
    lips = [box(ex - P.LIP_HALF, ex + P.LIP_HALF, *sorted((ey + s * (hy - P.LIP_BITE), ey + s * out_y)), lip, low) for s in (-1, 1)]
    ends = [box(*sorted((ex + s * hx, ex + s * out_x)), ey + hy - P.ESC_WALL, ey + out_y, low + P.ESC_WALL, root) for s in (-1, 1)]
    return walls + lips + ends


def _switch_collar():
    """(what is added, the window through it): the switch is pushed up into it, two lips snap under its body."""
    (x, y, z), (sx, sy, sz) = P.SWITCH_AT, P.SWITCH
    hx, hy, low = sx / 2 + P.ESC_FIT, sy / 2 + P.ESC_FIT, z - sz / 2
    under, out_y = low - P.PRESS_GAP, hy + P.ESC_WALL
    collar = box(x - hx - P.ESC_WALL, x + hx + P.ESC_WALL, y - out_y, y + out_y, low, CHASSIS.lid_plate.root)
    lips = []
    for s in (-1, 1):
        lips += [box(x - P.SWITCH_CLIP, x + P.SWITCH_CLIP, *sorted((y + s * inner, y + s * out_y)), under - P.LIP_T, top)
                 for inner, top in ((hy - P.LIP_BITE, under), (hy, low + P.EPS))]
    return [collar, *lips], box(x - hx, x + hx, y - hy, y + hy, under, P.ZT + P.EPS)


def lid():
    collar, window = _switch_collar()
    holes = [rod_z(P.LID_HOLE, P.LID_Z - P.EPS, P.ZT + P.EPS, x, y) for x, y in P.REAR_POSTS + P.FRONT_POSTS]
    deck = partial(soften, r=P.CORNER_R, pick=lambda e: (e @ 0.5).Z > P.LID_Z + P.PRESS_GAP and abs(e.length - P.SKIN) < P.PRESS_GAP)
    return one(CHASSIS.lid([*_ears(), *_tongues(), *_esc_cradle(), *collar], [window, plate_slot(P.LID_Z - P.EPS), *holes], finish=deck))
