"""The clear tub and its lid: robot.cad.chassis with this robot's cross wall, hung bays and plough.

The box is a frame, open below for the screwed floor plate and open in front above the plough. The motors go in from below
and are bolted to the side walls; pack, receiver and servo go in from above and hang on ribs over the motors, so the floor
stays free. A chosen part that does not fit raises `ChassisUnfit` with every clash in mm.
"""
import math

import build123d as bd

from robot.cad.bay import Box3
from robot.cad.chassis import Bracket, Chassis, Lid, MotorFace, Plan, Shell
from robot.cad.parts_lib import both, front_profile, one, rod_x, rod_z, side_profile, span

from . import params as P
from .parts import blend, hatch_screws, plough_pilots, plough_support


# ------------------------------------------------------------------------------------------------ box
def standing(size, x, y, z):
    """Box of a part that stands on edge, `size` along X, Y and Z, from its middle."""
    half = [s / 2 for s in size]
    return Box3(tuple(-h for h in half), tuple(half)).moved((x, y, z))


HUNG = {
    "battery": standing((P.BAT_W, P.BAT_H, P.BAT_L), P.BAT_X, P.BAT_Y, P.BAT_Z),
    "receiver": standing((P.ESC_L, P.ESC_H, P.ESC_W), P.ESC_X, P.ESC_Y, P.ESC_Z),
    # its front ear reaches out through the open front, where there is no wall
    **{f"servo{part}": b for part, b in P.SERVO.at(P.SERVO_X, P.SERVO_Y, P.SERVO_Z).items() if part != " ear high"},
}
COLUMN_X, COLUMN_Z = P.LID_SCREW_X - P.BOSS_W / 2, P.WALL_TOP - P.LID_SCREW_L - P.RUN

CHASSIS = Chassis(
    # the plan starts where a wall of the common thickness would, so that the rear one can be thinner
    Shell(Plan.rect(P.BODY_HW, P.REAR_TOP + P.REAR_WALL - P.WALL, P.FRONT_Y), P.WALL, P.BELLY_Z, P.BELLY_Z, P.WALL_TOP,
          corner_r=0, notch_r=0),                         # `blend` rounds the finished tub
    Lid(Plan.rect(P.BODY_HW, P.LID_Y0, P.LID_Y1, P.LID_T), P.WALL_TOP, P.WALL_TOP + P.LID_T),
    # button heads lie flat on the wall: the sink stays inside the screw hole
    motors=(MotorFace("motor", P.MOT, P.MOTOR_X, P.AXLE_Y, P.AXLE_Z, P.COLLAR_GAP, P.M16_CLEAR, (P.M16_CLEAR, P.FIT)),),
    loose=tuple(HUNG.items()),
    brackets=tuple(Bracket((COLUMN_X, P.INNER_HW + P.EPS, *ys), COLUMN_Z, "+x") for ys in P.LID_COLUMNS),
)


def rear_y(z, inset=0.0):
    """Y of the sloping rear face at height z."""
    (y0, z0), (y1, z1) = P.SIDE[0], P.SIDE[-1]
    if z >= z1:
        return y1 + inset
    k = (y1 - y0) / (z1 - z0)
    return y0 + k * (z - z0) + inset * math.hypot(1, k)


def gusset(x0, x1, y1, z0, z1):
    """Upright rib from the rear wall forward to y1."""
    return side_profile([(rear_y(z0) + P.EPS, z0), (y1, z0), (y1, z1), (rear_y(z1) + P.EPS, z1),
                         *([(P.REAR_TOP + P.EPS, P.SIDE[-1][1])] if z1 > P.SIDE[-1][1] else [])], x0, x1)


def outside():
    """The box from the side: open in front above the plates, where the yoke swings, and cut off behind for the floor plate."""
    body = side_profile(P.SIDE, -P.BODY_HW, P.BODY_HW)
    body -= span(-P.INNER_HW, P.INNER_HW, P.FRONT_Y - P.WALL, P.BIG, P.FRONT_TOP, P.BIG)
    return body - span(-P.BIG, P.BIG, -P.BIG, P.FRONT_Y - P.WALL, 0, P.DECK_Z)


def room():
    """What the hollow may take: it ends at the sloping rear wall."""
    high, back, top = P.SIDE[-1][1], P.REAR_WALL, 2 * P.WALL_TOP
    return side_profile([(rear_y(0, back), 0), (P.FRONT_Y, 0), (P.FRONT_Y, top), (P.REAR_TOP + back, top), (P.REAR_TOP + back, high)],
                        -P.BODY_HW, P.BODY_HW)


# ------------------------------------------------------------------------------------------------ cross wall and what hangs on it
def cross_wall():
    """Wall between the electronics and the drive, with a roof over the motor wires."""
    wall = span(-P.INNER_HW - P.EPS, P.INNER_HW + P.EPS, P.BULK_Y, P.BULK_Y + P.BULK_T, P.DECK_Z, P.WALL_TOP)
    return wall + span(-P.SHELF_HX, P.SHELF_HX, P.BULK_Y + P.EPS, P.SHELF_Y1, P.SHELF_Z, P.SHELF_Z + P.SHELF_T) - cross_wall_cuts()


def notch_top():
    """Top of the openings for the motors in the cross wall."""
    return P.AXLE_Z + P.MOT.height / 2 + P.MOTOR_NOTCH + P.NOTCH_CORNER


def cradles():
    """Ribs that hold battery and servo."""
    bx0, bx1 = P.BAT_X - P.BAT_W / 2 - P.POCKET, P.BAT_X + P.BAT_W / 2 + P.POCKET
    back = P.BAT_Y - P.BAT_H / 2 - P.POCKET
    mid, top = P.BAT_Z - P.BAT_L / 4, P.WALL_TOP
    side_low, end = notch_top() + P.BLEND + P.FIT, P.BULK_Y - P.RUN
    out = gusset(bx0 - P.RIB, bx0, P.BULK_Y + P.EPS, side_low, mid) + gusset(bx1, bx1 + P.RIB, P.BULK_Y + P.EPS, side_low, mid)
    for x in (P.BAT_X - P.BAT_W / 8, P.BAT_X + P.BAT_W / 8):
        seat = P.BAT_Z0 - P.FIT
        low = P.AXLE_Z + P.MOT.height / 2 + P.EPS          # over the motor
        out += side_profile([(rear_y(low) + P.EPS, low), (end, low), (end, seat), (back, seat), (back, top),
                             (P.REAR_TOP + P.EPS, top), (P.REAR_TOP + P.EPS, P.SIDE[-1][1])], x - P.RIB / 2, x + P.RIB / 2)
    half = P.SERVO_EAR.size[0] / 2 + P.FIT
    for x0, x1 in ((P.EAR_X - half - P.RIB, P.EAR_X - half), (P.EAR_X + half, P.EAR_X + half + P.RIB)):
        z0 = P.PIVOT_Z - 2 * P.SERVO_W
        out += gusset(x0, x1, P.EAR_Y1, z0, P.WALL_TOP)
    return out


def cross_wall_cuts():
    w, z = P.POCKET, P.SERVO_Z - P.SERVO_W / 2 - P.FIT
    y0, y1 = P.BULK_Y, P.BULK_Y + P.BULK_T + P.EPS
    cut = span(P.SERVO_X - P.SERVO_H / 2 - w, P.SERVO_X + P.SERVO_H / 2 + w, y0, y1, z, P.WALL_TOP + P.EPS)
    low = P.BELLY_Z - P.EPS

    def arch(xa, xb, top, c):
        """Opening from the floor up, corners cut at 45 degrees so it prints without support."""
        return front_profile([(xa, low), (xb, low), (xb, top - c), (xb - c, top), (xa + c, top), (xa, top - c)], y0, y1)

    for s in (1, -1):
        xa, xb = sorted((s * P.POST_X1, s * P.INNER_HW))
        cut += arch(xa, xb, notch_top(), P.NOTCH_CORNER)
    return cut + arch(-P.WINDOW_HX, P.WINDOW_HX, P.WINDOW_Z1, P.WINDOW_HX / 2)


def hatch_seat():
    """Blocks in the corners of the floor opening that take the hatch screws."""
    z0, z1, half = P.DECK_Z, P.DECK_Z + P.HATCH_BOSS_H, P.HATCH_BOSS_HW
    out = None
    for x, y in hatch_screws():
        if y < P.BULK_Y:
            b = gusset(x - half, x + half, y + half, z0, z1)
        else:                                                # as wide as the post it stands on
            b = span(math.copysign(P.POST_X0, x), math.copysign(P.POST_X1, x), P.BULK_Y + P.EPS, y + half, z0, z1)
        out = b if out is None else out + b
    return out


# ------------------------------------------------------------------------------------------------ tub
def finish(body):
    """Round the inside corners, then add what has to stay sharp: the bosses that the blade pins run in."""
    return blend(one(body)) + both(rod_x(P.HUB_YOKE_R, P.INNER_HW - P.BOSS_T, P.INNER_HW + P.EPS, P.PIVOT_Y, P.PIVOT_Z))


def tub():
    fin = span(P.FIN_X0, P.FIN_X1, P.REAR_TOP, P.REAR_TOP + P.REAR_WALL, P.WALL_TOP - P.EPS, P.FIN_TOP)
    x0, x1 = P.INNER_HW - P.WALL, P.BODY_HW + P.EPS
    way_in = span(x0, x1, P.AXLE_Y - P.COLLAR_R, P.AXLE_Y + P.COLLAR_R, 0, P.AXLE_Z)          # the shafts come in from below
    cuts = [both(rod_x(P.PIN_RUN, x0, x1, P.PIVOT_Y, P.PIVOT_Z)), both(way_in), *plough_pilots()]
    cuts += [both(rod_z(P.M25_TAP / 2, P.WALL_TOP - P.LID_SCREW_L, P.WALL_TOP + P.EPS, P.LID_SCREW_X, y)) for y in P.LID_SCREW_Y]
    return CHASSIS.tub([cross_wall(), cradles(), plough_support(), hatch_seat(), fin], cuts, block=outside(), room=room(), finish=finish)


# ------------------------------------------------------------------------------------------------ lid
def lid():
    """Clear sheet: closes battery and electronics bay, holds servo and pack down."""
    z0, z1 = P.WALL_TOP - P.EPS, P.WALL_TOP + P.LID_T + P.EPS
    notch = span(-P.BODY_HW - P.EPS, P.FIN_X1 + P.BLEND + P.GAP, P.LID_Y0 - P.EPS, P.REAR_TOP + P.REAR_WALL + P.BLEND + P.GAP, z0, z1)
    slot = span(P.SW_X + P.SW_LEVER_X - P.SW_LEVER_HX - P.SW_TRAVEL, P.SW_X + P.SW_LEVER_X + P.SW_LEVER_HX,
                P.SW_Y - P.SW_LEVER_HX, P.SW_Y + P.SW_LEVER_HX, z0, z1)
    cuts = [c.solids()[0].fillet(r, c.edges().filter_by(bd.Axis.Z)) for c, r in ((notch, P.GAP), (slot, P.RUN))]
    cuts += [both(rod_z(P.M25_CLEAR / 2, z0, z1, P.LID_SCREW_X, y)) for y in P.LID_SCREW_Y]
    cuts += [rod_z(P.M2_CLEAR / 2, z0, z1, P.SW_X + s * P.SW_HOLE, P.SW_Y) for s in (1, -1)]
    return CHASSIS.lid(cuts=cuts)


PARTS = {"tub": tub, "lid": lid}
