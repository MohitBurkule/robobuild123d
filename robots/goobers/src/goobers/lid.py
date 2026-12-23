"""The upper red print: ribbed slope and flat deck on a skirt that stands on the tub rim, two pads, switch slot, label inlay."""

from math import atan, cos, sin

from build123d import Axis, Cylinder, Plane, Pos, Rectangle, RectangleRounded, Rot, Sketch, Text, Vector, extrude, fillet, mirror

from . import params as P
from . import tub as tb
from .base import FAR, block, both, disc, plan, post, prism, room, side, corner_post

DX = P.BEND_X - P.LID_BEND_X
OUTLINE = [(P.FRONT_X, P.FRONT_Y), (P.LID_BEND_X, P.BEND_Y), (P.OUTER_X - P.LID_IN, P.OUTER_Y), (P.REAR_X - P.LID_IN, P.REAR_Y + P.LID_IN)]

ROOM_R, CEILING_R = 1.8, 1.25
CUT_R = 0.12
PEG_GAP = 0.12  # lid to the part it holds down
PEG_W, PEG_L = 6.0, 1.8  # peg on each motor
FOOT_W, FOOT_T = 12.0, 1.8
SWITCH_FIT, SWITCH_WALL = 0.15, 1.2
SWITCH_TOP = P.DECK_Z + P.SWITCH_PROUD
TOE_LOW = tb.TOE_POST_Z + P.SEAT


def _under(gap=P.SEAT, drop=0.0):
    """Side view of everything above the tub rim and under the lid's top face, `drop` lower."""
    rim = [(P.FRONT_Y + 1, P.tub_z(P.FRONT_Y + 1) + gap), (P.BEND_Y, P.RIM_Z + gap), (-FAR, P.RIM_Z + gap)]
    top = [(-FAR, P.DECK_Z - drop), (P.BEND_Y, P.DECK_Z - drop), (P.FRONT_Y + 1, P.FRONT_Z - P.LID_SLOPE - drop)]
    if top[-1][1] <= rim[0][1]:  # the cavity's roof meets the rim plane before the front edge
        k = (P.BEND_Y, P.DECK_Z - drop, P.RIM_Z + gap)
        y = k[0] + (k[1] - k[2]) / (P.LID_SLOPE - P.TUB_SLOPE)
        return side([(y, k[1] - (y - k[0]) * P.LID_SLOPE), *rim[1:], *top[:2]])
    return side(rim + top)


def _inside():
    """Hollow under the lid round the screw bosses and the switch pocket; it opens downwards, so no roof is trapped."""
    drop = P.LID_T
    roof = side([(-FAR, 0), (-FAR, P.DECK_Z - drop), (P.BEND_Y, P.DECK_Z - drop), (P.FRONT_Y + 1, P.lid_z(P.FRONT_Y + 1) - drop * 1.1),
                 (P.FRONT_Y + 1, 0)])
    corner, toe = corner_post(P.SCREW_X, P.SCREW_Y, P.BOSS_R), disc(P.TOE_SCREW_X, P.TOE_SCREW_Y, P.BOSS_R)
    w, h = (d / 2 + SWITCH_FIT + SWITCH_WALL for d in (P.SWITCH_SLOT, P.SWITCH[1]))
    pocket = Pos(P.SWITCH_X, P.SWITCH_Y - h) * Rectangle(2 * w, 4 * h)
    solid = [corner, mirror(corner, Plane.YZ), toe, mirror(toe, Plane.YZ), pocket]
    hollow = prism(room(OUTLINE, P.SKIRT_T, solid, ROOM_R)) & roof
    ceiling = hollow.edges().filter_by(lambda e: abs(e.center().Z - P.lid_z(e.center().Y) + drop) < P.FIT)
    return fillet(ceiling, CEILING_R)


def _ribs():
    """Washboard grooves across the slope, scooped round, stopping short of the pads."""
    pitch = (P.FRONT_Y - P.BEND_Y) / P.RIB_N
    keep = both(_pad_box(P.FILLET + P.RIB_R, FAR))
    up = Vector(0, sin(atan(P.LID_SLOPE)), cos(atan(P.LID_SLOPE))) * (P.RIB_R - P.RIB_DEEP)
    groove = Pos(*up) * Rot(0, 90, 0) * Cylinder(P.RIB_R, 2 * FAR)
    rows = [P.BEND_Y + i * pitch for i in range(1, P.RIB_N - 1)]
    return [Pos(0, y, P.lid_z(y)) * groove - keep for y in rows]


def _pad_box(grow=0.0, top=P.PAD_TOP):
    half = P.PAD_W / 2 + grow
    return block(P.PAD_X - half, P.PAD_X + half, P.PAD_FRONT - P.PAD_T - grow, P.PAD_FRONT + grow, P.DECK_Z - P.LID_T, top)


def _with_pads(body):
    """Two rounded tabs standing on the slope, blended into it."""
    pad = _pad_box()
    body += both(fillet(pad.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], P.PAD_R))

    def root(e):
        c = e.center()
        beside = abs(abs(c.X) - P.PAD_X) < P.PAD_W / 2 + P.FIT and P.PAD_FRONT - P.PAD_T - P.FIT < c.Y < P.PAD_FRONT + P.FIT
        return beside and abs(c.Z - P.lid_z(c.Y)) < 2 * P.FIT
    return fillet(body.edges().filter_by(root), P.FILLET)


def _bosses():
    """Front boss down to the floor pad and the peg that holds the gearbox down."""
    toe = post(P.TOE_SCREW_X, P.TOE_SCREW_Y, P.BOSS_R, TOE_LOW, P.lid_z(P.TOE_SCREW_Y))
    mid = P.MOTOR_X + (tb.CAN_X + tb.GEARS_X) / 2  # between the two ribs under the motor
    peg = block(mid - PEG_L / 2, mid + PEG_L / 2, -PEG_W / 2, PEG_W / 2, tb.MOTOR_TOP + PEG_GAP, P.DECK_Z)
    return toe + peg


def _with_battery_foot(body):
    """Rib under the deck, blended into it, that stops the pack lifting out of its fence."""
    low, y = P.FLOOR_Z + tb.BAT[2] + PEG_GAP, tb.BAT_Y
    body += block(-FOOT_W / 2, FOOT_W / 2, y - FOOT_T / 2, y + FOOT_T / 2, low, P.DECK_Z - P.LID_T + P.FIT)

    def root(e):
        c = e.center()
        return abs(c.X) < FOOT_W / 2 + P.FIT and abs(c.Y - y) < FOOT_T and abs(c.Z - P.DECK_Z + P.LID_T) < P.FIT
    return fillet(body.edges().filter_by(root), P.FILLET)


def _switch_pocket():
    """Slot for the switch body; its round ends take the glue, like the blobs at both ends in the photos."""
    slot = RectangleRounded(P.SWITCH_SLOT, P.SWITCH[1] + 2 * SWITCH_FIT, P.RELIEF_R)
    return Pos(P.SWITCH_X, P.SWITCH_Y) * extrude(slot, FAR)


def _cuttable(letter):
    """Letter with its inside corners rounded to what a cutter leaves."""
    def fills(v):
        try:
            return letter.fillet_2d(CUT_R, [v]).area > letter.area
        except ValueError:  # smooth vertex on a curve, nothing to round
            return False
    inside = [v for v in letter.vertices() if fills(v)]
    return letter.fillet_2d(CUT_R, inside) if inside else letter


def label_text():
    """Ink on the sticker, upright for someone standing in front of the robot."""
    word = Text(P.TEXT, font_size=P.TEXT_H, rotation=180)
    word = Sketch() + [_cuttable(f) for f in word.faces()]
    word = word.moved(Pos(*(-word.bounding_box().center())))
    return Pos(P.LABEL_X, P.LABEL_Y, P.DECK_Z + P.LABEL_T) * extrude(word, P.INK_T)


def label():
    face = RectangleRounded(P.LABEL_W, P.LABEL_H, P.LABEL_R)
    return Pos(P.LABEL_X, P.LABEL_Y, P.DECK_Z) * extrude(face, P.LABEL_T)


def lid():
    outer = prism(plan(OUTLINE))
    skin = outer & _under()
    skin -= _inside()
    top = outer & side([(-FAR, 0), (-FAR, P.DECK_Z), (P.BEND_Y, P.DECK_Z), (P.FRONT_Y, P.FRONT_Z), (P.FRONT_Y, 0)])
    body = skin + (both(_bosses()) & top)
    return _with_battery_foot(_with_pads(body)) - _switch_pocket() - _ribs()
