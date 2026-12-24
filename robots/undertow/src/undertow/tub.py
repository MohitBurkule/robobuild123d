"""Printed nylon tub: an open frame between the two carbon plates, from robot.cad.chassis (outline with its four wheel wells, motor
seats, bolt posts, switch rails). Undertow's own solids are the wall ends ahead of and behind the wheels, the skirt pads, the front
pivot cheeks and the ESC shelf.

The motors lift out the top, their shafts through slots in the well walls; pack and receiver stand on the base plate. Frame, posts,
pads, cheeks and shelf print as ONE solid.
"""
import build123d as bd

from robot.cad.chassis import Chassis, Lid, MotorSeat, Plan, Post, Rails, Shell, Stop
from robot.cad.holes import hole_tool
from robot.cad.parts_lib import extrude_z, rect
from robot.shapes import pair

from .params import (HALF_W_TUB, HALF_L_TUB, CORNER_R, WELL_R, Z_BASE, Z_TOP, Z_TUB0, Z_TUB1, TUB_H, WALL, WALL_FDM_MIN, BOLT_SITES,
                     COLUMN_R, TAP_D, TAP_OVERTURN, MOT, MOTOR_X, MOTOR_EASE, MOTOR_SLIP, MOTOR_STOP_UP, MOTOR_PADS, SHAFT_GAP, WEB_T, LEAD_SLOT,
                     RAIL_T, RAIL_UP, RAIL_IN, HALF_W_BAY, WELL, PACK_FIT, PACK_WALL_T, LEAD_ROOM, SIDE_RIB_X,
                     SKIRT_PAD_EMBED, SKIRT_PAD_T, SKIRT_PAD_W, SKIRT_PAD_Z0, SKIRT_PAD_Z1, SKIRT_PAD_Y, REAR_PAD_X,
                     CHEEK_T, CHEEK_HALF_X, CHEEK_REACH, PIN_Y, PIN_Z, PIN_CLEAR, EYE_R,
                     NUT_BOSS_R, NUT_BOSS_T, PIN_SCREW, X_MOTOR_BACK, Y_AXLE, Z_AXLE,
                     BATTERY_BOX, ESC_BOX, RX_BOX, SWITCH_BOX, ESC, ESC_AT, ESC_Z,
                     SW_POCKET_FIT, SW_POCKET_T, SW_POCKET_UP, SW_POCKET_SHARE,
                     ESC_SHELF_T, ESC_SHELF_X0, ESC_SHELF_X_OVER, ESC_SHELF_Y_OVER, ESC_SHELF_MERGE,
                     ESC_CAP_SOUTH_X1, SHELF_NOTCH_R,
                     ESC_CAP_FIT, ESC_CAP_T, ESC_CAP_RISE, ESC_CAP_SINK)

# ------------------------------------------------------------------------------------------------ the shared chassis
CHEEK_MID = RAIL_IN + RAIL_T / 2
PACK_WALL_SHARE = CHEEK_MID / (BATTERY_BOX.size[1] / 2 + PACK_FIT)
PLATE_PLAN = Plan.rect(HALF_W_TUB, -HALF_L_TUB, HALF_L_TUB, CORNER_R)


def _well_plan():
    """The frame's outline: wide between the wheels, narrow beside them, so its own wall is the inside of every wheel well."""
    half = [(HALF_W_BAY, HALF_L_TUB, 0.0), (HALF_W_BAY, WELL["y0"], WELL_R), (HALF_W_TUB, WELL["y0"], WELL_R)]
    return Plan((*((x, -y, r) for x, y, r in half), *reversed(half)))


WEB = (X_MOTOR_BACK - MOTOR_SLIP - WEB_T, X_MOTOR_BACK - MOTOR_SLIP)


def _seat(name, sy):
    """Motor between two long cheeks, a pad under its gearbox and a low stop behind its can that stands against the web."""
    tail = MOTOR_X + MOT.tail - MOTOR_SLIP
    stop = Stop(-1, MOT.width / 2, tail - WEB[1], MOTOR_STOP_UP, MOTOR_SLIP)
    return MotorSeat(name, MOT, MOTOR_X, sy * Y_AXLE, Z_AXLE, (MOTOR_PADS,), RAIL_T, MOTOR_EASE, MOTOR_SLIP, stop, slot_gap=SHAFT_GAP,
                     grip=RAIL_UP, walls=(WEB[0], HALF_W_BAY - WALL / 2))


TUB_PLAN = _well_plan()
CHASSIS = Chassis(
    # no floor: the bolted carbon plate closes the frame from below
    Shell(TUB_PLAN, WALL, Z_TUB0, Z_BASE, Z_TUB1, tuple(Post(x, y, COLUMN_R) for x, y in BOLT_SITES)),
    Lid(PLATE_PLAN, Z_TUB1, Z_TOP),
    motors=(_seat("front motor", 1), _seat("rear motor", -1)),
    # the motor's cheek and the stop close the switch pocket on the other two sides
    bays=(Rails("switch", SWITCH_BOX, SW_POCKET_T, SW_POCKET_UP, SW_POCKET_FIT, SW_POCKET_SHARE, skip=("-x", "-y")),
          # the pack goes in from below; its walls end in the cheeks of the motors ahead of and behind it
          Rails("battery", BATTERY_BOX, PACK_WALL_T, Z_TUB1 - Z_BASE, PACK_FIT, PACK_WALL_SHARE, skip=("+y", "-y"), lifts=False)),
    loose=(("receiver", RX_BOX), ("esc", ESC_BOX)),
)


# ------------------------------------------------------------------------------------------------ Undertow's own solids
def outline():
    """Plan outline of both plates, centred: a rounded rectangle over the wheel wells."""
    return PLATE_PLAN.sketch()


def _webs():
    """Behind each motor's solder tabs, with a window for its leads."""
    end = HALF_L_TUB - WALL + RAIL_T / 2                    # past the end wall's inner face
    y, z, w, h = Y_AXLE, Z_AXLE, LEAD_SLOT["w"] / 2, LEAD_SLOT["h"] / 2
    web = extrude_z(rect(*WEB, CHEEK_MID, end), Z_TUB0, Z_TUB1) - extrude_z(rect(WEB[0] - WEB_T, WEB[1] + WEB_T, y - w, y + w), z - h, z + h)
    return [half for w in (web, web.mirror(bd.Plane.XZ)) for half in pair(w)]


def _side_rib():
    """Wall right of the wires, from the rear motor's cheek to the front one's."""
    return extrude_z(rect(SIDE_RIB_X, SIDE_RIB_X + PACK_WALL_T, -CHEEK_MID, CHEEK_MID), Z_TUB0, Z_TUB1)


def _lead_window():
    """Way in from below for the pack's lead, through the wall beside it."""
    (half, up), x = LEAD_ROOM, BATTERY_BOX.hi[0]
    return extrude_z(rect(x, x + PACK_FIT + 2 * PACK_WALL_T, -half, half), Z_BASE, BATTERY_BOX.center[2] + up)


def _wall_ends():
    """The front and the rear wall run on past the wheels under the plates' rounded corners, and end where the rounding leaves
    them WALL_FDM_MIN thick."""
    tip = (HALF_W_TUB - CORNER_R) + (CORNER_R ** 2 - (CORNER_R - WALL + WALL_FDM_MIN) ** 2) ** 0.5
    y0, y1 = HALF_L_TUB - WALL, HALF_L_TUB
    out = [extrude_z(outline() & rect(HALF_W_BAY - WALL, tip, *sorted((sy * y0, sy * y1))), Z_TUB0, Z_TUB1) for sy in (1, -1)]
    return [half for end in out for half in pair(end)]


def _esc_shelf():
    """Printed shelf carrying the ESC over the pack lane: top face at the ESC bottom, merges into the +y rail.
    Capture walls on +y/-y (fit gap, rising past the ESC top) hold it like the switch pocket - the ESC case takes
    no adhesive and has no mounting holes."""
    z1 = ESC_Z - ESC["h"] / 2
    z0 = z1 - ESC_SHELF_T
    x1 = ESC_AT[0] + ESC["l"] / 2 + ESC_SHELF_X_OVER
    y_lo = -(ESC_AT[1] + ESC["w"] / 2 + ESC_CAP_FIT + ESC_CAP_T + ESC_SHELF_Y_OVER)
    y_hi = RAIL_IN + ESC_SHELF_MERGE
    plate = bd.Pos((ESC_SHELF_X0 + x1) / 2, (y_lo + y_hi) / 2, (z0 + z1) / 2) * \
        bd.Box(x1 - ESC_SHELF_X0, y_hi - y_lo, ESC_SHELF_T)
    wz0, wz1 = z1 - ESC_CAP_SINK, ESC_Z + ESC["h"] / 2 + ESC_CAP_RISE
    wy = bd.Pos((X_MOTOR_BACK + ESC_AT[0] + ESC["l"] / 2) / 2, ESC_AT[1] + ESC["w"] / 2 + ESC_CAP_FIT + ESC_CAP_T / 2,
                (wz0 + wz1) / 2) * bd.Box(ESC_AT[0] + ESC["l"] / 2 - X_MOTOR_BACK, ESC_CAP_T, wz1 - wz0)
    # the -y wall runs past the ESC's +x face, over the battery's east arm: a fin that walls the arm's 45-deg
    # up-sight rays off the switch access hole (ray band crosses y -5.5 in free air otherwise)
    wy_s = bd.Pos((X_MOTOR_BACK + ESC_CAP_SOUTH_X1) / 2, -(ESC_AT[1] + ESC["w"] / 2 + ESC_CAP_FIT + ESC_CAP_T / 2),
                  (wz0 + wz1) / 2) * bd.Box(ESC_CAP_SOUTH_X1 - X_MOTOR_BACK, ESC_CAP_T, wz1 - wz0)
    # south-east corner notch: the switch aabb's +y offset column (18.06, -9.32) rises straight up to the sky
    # hole (archetype switch_access); without the notch the shelf's SE corner blocks that column at z 10.0.
    # The esc still rests over x 15.8..17.6 of the shelf; only its SE 1 mm corner overhangs the notch.
    plate -= bd.Pos(18.06, -9.0, (z0 + z1) / 2) * bd.Cylinder(SHELF_NOTCH_R, ESC_SHELF_T + 0.4)
    return plate + wy + wy_s


def _column_taps():
    """M2 tap drills through the columns (cut from the tub)."""
    cuts = []
    for x, y in BOLT_SITES:
        cuts.append(bd.Pos(x, y, Z_TUB0 - 0.1) * bd.Cylinder(TAP_D / 2, TUB_H + 0.2,
                                                              align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
    out = cuts[0]
    for c in cuts[1:]:
        out = out + c
    return out


def _pads():
    """Skirt pads: printed shelves on the side flanks (y = +-SKIRT_PAD_Y) and the rear flank (x = +-REAR_PAD_X).
    Both kinds are rooted in the wall behind them."""
    t = SKIRT_PAD_T
    x_out = HALF_W_TUB - SKIRT_PAD_EMBED + t   # pad outer face: the skirt seats flush on it
    x_in = HALF_W_TUB - SKIRT_PAD_EMBED         # pad root, inside the wall
    side = bd.Pos((x_in + x_out) / 2, SKIRT_PAD_Y, (SKIRT_PAD_Z0 + SKIRT_PAD_Z1) / 2) * bd.Box(
        x_out - x_in, SKIRT_PAD_W, SKIRT_PAD_Z1 - SKIRT_PAD_Z0)
    side = side + side.mirror(bd.Plane.XZ) + side.mirror(bd.Plane.YZ) + side.mirror(bd.Plane.YZ).mirror(bd.Plane.XZ)
    y_face = -HALF_L_TUB                      # rear wall outer face
    rear = bd.Pos(REAR_PAD_X, y_face + SKIRT_PAD_EMBED - t / 2, (SKIRT_PAD_Z0 + SKIRT_PAD_Z1) / 2) * bd.Box(
        SKIRT_PAD_W, t, SKIRT_PAD_Z1 - SKIRT_PAD_Z0)
    rear = rear + rear.mirror(bd.Plane.YZ)
    return side + rear


def _pad_taps():
    """M2 tap drills in the pads, along the screw axis (X for the side pads, Y for the rear pads), both flanks.
    Each drill spans from just inside the pad's inner face to past its outer face, so it covers the whole screw."""
    zc = (SKIRT_PAD_Z0 + SKIRT_PAD_Z1) / 2
    x_in = HALF_W_TUB - SKIRT_PAD_EMBED                       # side pad inner face
    x_lo = HALF_W_TUB - WALL - TAP_OVERTURN                   # drill pierces the wall inner face: no end ligament
    x_hi = x_in + SKIRT_PAD_T + 1.5
    side = [bd.Pos((x_lo + x_hi) / 2, sy * SKIRT_PAD_Y, zc) * bd.Rot(0, 90, 0)
            * bd.Cylinder(TAP_D / 2, x_hi - x_lo) for sy in (1, -1)]
    side = side + [c.mirror(bd.Plane.YZ) for c in side]
    y_in = -HALF_L_TUB + SKIRT_PAD_EMBED                       # rear pad inner face
    y_lo = -(HALF_L_TUB - SKIRT_PAD_EMBED + SKIRT_PAD_T) - 1.5
    y_hi = -HALF_L_TUB + WALL + TAP_OVERTURN                   # drill pierces the wall inner face: no end ligament
    rear = [bd.Pos(sx * REAR_PAD_X, (y_lo + y_hi) / 2, zc) * bd.Rot(90, 0, 0)
            * bd.Cylinder(TAP_D / 2, y_hi - y_lo) for sx in (1, -1)]
    out = side[0] + rear[0]
    for c in side[1:] + rear[1:]:
        out = out + c
    return out


def cheeks():
    """The shared front-mount interface: two printed cheeks on the front wall carrying the pivot pin, plus the
    nyloc boss (hex pocket) on the +X cheek outer face."""
    prof = bd.Rectangle(CHEEK_REACH + EYE_R + 0.5, 2 * EYE_R, align=(bd.Align.MIN, bd.Align.CENTER))
    c = []
    for sx in (1, -1):
        blk = bd.extrude(bd.Plane.YZ.offset(sx * CHEEK_HALF_X - CHEEK_T / 2)
                         * bd.Pos(HALF_L_TUB - 0.5, PIN_Z) * prof, CHEEK_T)
        bore = bd.Pos(sx * CHEEK_HALF_X, PIN_Y, PIN_Z) * bd.Rot(0, 90, 0) * bd.Cylinder(PIN_CLEAR / 2, CHEEK_T + 1)
        c.append(blk - bore)
    cheek = c[0] + c[1]
    # nyloc boss on the +X cheek outer face; pin bore + cap-head counterbore + press-fit hex pocket are all cut by
    # the pivot fastener's own hole tool, so the geometry and the spec record can never drift apart
    boss = bd.Pos(CHEEK_HALF_X + CHEEK_T / 2, PIN_Y, PIN_Z) * bd.Rot(0, 90, 0) * bd.Cylinder(NUT_BOSS_R, NUT_BOSS_T)
    cut, _rec = hole_tool(at=(-(CHEEK_HALF_X + CHEEK_T / 2), PIN_Y, PIN_Z), axis=(1, 0, 0),
                          fastener=PIN_SCREW, head="cap", into="nut", side="thread", nut_fit="press",
                          nut_entry="radial", nut_offset=2 * CHEEK_HALF_X + CHEEK_T + NUT_BOSS_T)
    return cheek + boss - cut


def tub():
    # the shelf hangs over the receiver and the pack's lead, so it goes on after the ways out are cut
    return CHASSIS.tub([*_wall_ends(), *_webs(), _side_rib(), _pads(), cheeks()], [_lead_window(), _column_taps(), _pad_taps()]) + _esc_shelf()
