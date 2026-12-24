"""Tub with the solid plough."""
import math

import build123d as bd

from robot.cad.parts_lib import both, catalog_size, one, plan_profile, rod_y, span
from robot.cad.servo_lifter import EPS, FAR, OVER, SERVO_CASE, SERVO_EAR_T

from . import params as P
from .planes import C, clipped, corner_points, outline, over_facets


def flare():
    """Swelling of the right side ahead of its wheel; its slopes run into the side and end inside it."""
    x, z, foot, long = P.FLARE
    y0, root = C.well_r, P.HALF_W - P.FLARE_ROOT
    y1 = y0 + long * (x - root) / (x - P.HALF_W)
    rise = bd.make_face(bd.Polyline((root, C.belly), (foot, C.belly), (x, z), (P.HALF_W, P.LID_Z), (root, P.LID_Z), close=True))
    body = bd.Plane.XZ * bd.extrude(rise, FAR, both=True) & plan_profile([(root, y0), (x, y0), (root, y1)], 0, FAR)
    return clipped(one(body), over_facets())


def slot_walls():
    """Walls that close the gear's slot off from the bays: right, behind, and left ahead of the servo. All reach up to the lid."""
    (x0, x1), (gap, thick) = P.SLOT_X, P.SLOT_BACK
    y1, (_, y, _), half = P.PINION_Y - P.PINION_R - gap, C.servo_at, SERVO_CASE / 2 + C.snug
    ear = C.ear_x + SERVO_EAR_T / 2 + C.snug              # ahead of the servo the wall is flush with the slot for its ear; behind it its fork is the wall
    return [C.post(x1, P.PACK_X, y1 - thick, FAR), C.post(ear + C.wall, P.PACK_X, y1 - thick, y1), C.post(ear, x0, y + half, FAR)]


def on_forks(p):
    """Corners between the slot's walls and the lower tops of the servo's forks."""
    return abs(p.Z - C.servo_top) < P.LEDGE


def board_stops():
    """Fills the gaps in the stops at the board's two ends, which are too narrow to stay open between rounded corners."""
    (x, y), (ly, lx, _) = C.esc, C.esc_size
    hx, top = lx / 2 + C.snug, C.deck + C.pad + P.BOARD_STOP
    return [C.post(*sorted((x + s * hx, x + s * (hx + C.rib))), y - ly / 4, y + ly / 4, top) for s in (1, -1)]


def niche():
    """Block behind the rear wall, and what is cut from it: the recess, the window for the switch's body and the holes for its screws."""
    (half, tall, depth), z = P.NICHE, P.SWITCH_Z
    face = P.REAR_Y + depth
    x1 = C.motor_x - C.motor_back - C.fit                    # it fills the space between the stops behind the motors
    recess = one(span(-half, half, -FAR, face, z - tall, z + tall))
    recess = recess.fillet(P.BLEND, recess.edges().filter_by(bd.Axis.Y) + recess.edges().group_by(bd.Axis.Y)[-1])
    window = one(bd.Pos(0, face, z) * bd.Box(P.SW_WINDOW[0], FAR / 10, P.SW_WINDOW[1]))
    window = window.fillet(P.BLEND, window.edges().filter_by(bd.Axis.Y))
    taps = [bd.Pos(s * P.SW_HOLE, 0, 0) * rod_y(P.TAP_R, face - EPS, face + P.TAP_L, 0, z) for s in (1, -1)]
    return C.post(-x1, x1, P.REAR_Y + EPS, face + P.TAP_L), [recess, window, *taps]


def tub():
    (xr, _), _, (xf, _), _ = C.screws
    r, x1, top = C.boss_r, P.HALF_W, P.LID_Z
    nose = span(-x1, x1, P.NOSE_Y, FAR, 0, top) + span(xf - r, x1, P.NOSE_SIDE, FAR, 0, top) + span(-x1, -xf + r, P.NOSE_SIDE, FAR, 0, top)
    back = C.motor_x - C.motor_back - C.fit                  # the stop behind the motor runs on to the rear wall, beside the screw's block
    _, wide, high = catalog_size(C.motor_id)
    bed, z = wide / 2 + P.MOTOR_GAP, C.axle_z - high / 2 - C.snug      # the blocks for the lid screws take in the ends of the motors' stands
    beds = both(span(xr - r, C.well_x0 - 2 * C.blend, -bed, bed, z + C.blend, FAR))    # and the outer stand opens as wide as they do
    rear = both(C.post(xr - r, C.well_x1, P.REAR_Y + EPS, -bed) + C.post(back - C.wall, back, P.REAR_Y + EPS, -P.STOP_Y))
    beside = both(C.post(xf - r, C.well_x1, bed, C.well_r + C.wall))
    block, openings = niche()
    lip = plan_profile(C.mirrored_plan([(P.HALF_W - P.LIP_L, corner_points(P.LIP_L)[0][1] - P.LIP_L), *outline()[3:]]), P.LIP_Z, P.LIP_L)
    lip = clipped(one(lip), over_facets())
    reach = math.sqrt((P.PINION_R + P.RUN) ** 2 - (P.PINION_Z - C.deck) ** 2) + C.fit       # half length of the pinion's opening in the floor
    gear = span(*P.SLOT_X, P.PINION_Y, FAR, P.SLOT_Z, FAR)
    pinion = span(*P.SLOT_X, P.PINION_Y - reach, P.PINION_Y + reach, 0, C.deck + OVER)
    return C.tub(outline, extra=[nose, rear, beside, block, *slot_walls(), *board_stops()], above=over_facets(), below=[lip, both(flare())], cuts=[gear, pinion, beds, *openings], corners=on_forks)
