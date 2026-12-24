"""The two stickers on the clear lid: the "Team Termite" smiley and the name label.

Drawn as someone in front of the robot reads them (u right, v up, origin at the lid's centre), then turned onto the lid.
Every ink colour is its own area of one film: the areas lie side by side, flush, and all touch the lid.
"""
import math
from functools import lru_cache

from build123d import (Circle, Ellipse, FontStyle, Line, Polygon, Pos, Rectangle, RectangleRounded, Rot, Sketch, Text,
                       ThreePointArc, Vector, extrude, fillet, trace)

from . import params as P

TOP = P.LID_Z + P.LID_T


def film(sketch):
    """Reader's drawing -> film on the lid; the reader stands at +Y."""
    return Pos(0, 0, TOP) * Rot(0, 0, 180) * extrude(sketch, P.FILM_T, dir=(0, 0, 1))


def turn_at(face, point):
    """Degrees the outline of `face` turns at one of its corners."""
    ends = [(e, t) for e in face.edges() for t in (0, 1) if (e @ t - point).length < P.SAME]
    if len(ends) != 2:
        return 0.0
    first, second = ((e % t) * (1 if t == 0 else -1) for e, t in ends)      # both directions leave the corner
    return 180 - first.get_angle(second)


def soft(sketch):
    """Round every corner, in or out, so the ink and the film round it can both be cut; no scraps of edge are left."""
    done = []
    for one in sketch.faces():
        face = Sketch() + one                       # on its own, else a fillet returns the whole sketch
        for corner in [Vector(v) for v in face.vertices()]:
            if turn_at(face, corner) < P.CORNER_TURN:
                continue
            for r in P.KNIFE_R:
                try:
                    vertex = min(face.vertices(), key=lambda v: (Vector(v) - corner).length)
                    trial = fillet([vertex], r)
                except Exception:  # noqa: BLE001 - neighbouring corner too close for this radius
                    continue
                if trial.is_valid and trial.area > 0 and min(e.length for e in trial.edges()) > P.MIN_EDGE:
                    face = trial
                    break
        done.append(face)
    return Sketch() + done


def cut_out(sketch):
    """(ink, hole in the film round it). Corners too narrow for a radius get a knife-sized relief: in the ink where it turns
    in, in the film where the ink turns out."""
    ink, hole = Sketch() + sketch, Sketch() + sketch
    for one in sketch.faces():
        face = Sketch() + one
        for corner in [Vector(v) for v in face.vertices()]:
            if turn_at(face, corner) < P.RELIEF_TURN:
                continue
            relief = Pos(corner.X, corner.Y) * Circle(P.KNIFE_R[0])
            if (face & relief).area > relief.area / 2:
                ink -= relief
            else:
                hole += relief
    return ink, hole


@lru_cache(None)
def glyph(char):
    face = Text(char, font_size=P.WORD_SIZE, font_style=FontStyle.BOLD)
    return soft(face.moved(Pos(*(-face.bounding_box().center()))))


def arched(word, radius, middle, outward):
    """Letters on a circle round the face, `middle` degrees at the word's centre; tops point outward or to the centre."""
    letters = [glyph(c) for c in word]
    widths = [g.bounding_box().size.X + P.WORD_GAP for g in letters]
    turn, along, out = -1 if outward else 1, -sum(widths) / 2, Sketch()
    for letter, width in zip(letters, widths):
        angle = middle + turn * math.degrees((along + width / 2) / radius)
        along += width
        out += Rot(0, 0, angle) * Pos(radius, 0) * Rot(0, 0, -90 if outward else 90) * letter
    return Pos(*P.FACE_AT) * out


def bite():
    return Pos(*P.BITE_AT) * Circle(P.BITE_R)


def saw():
    """Toothed blade showing in the bite: raked triangles on a disc."""
    pitch = 360 / P.SAW_TEETH
    root, tip = P.SAW_ROOT_R, P.SAW_R
    blade = Circle(root)
    foot = root * math.cos(math.radians(pitch / 2)) - P.BITE
    half = root * math.sin(math.radians(pitch / 2))
    for i in range(P.SAW_TEETH):
        blade += Rot(0, 0, i * pitch) * Polygon((foot, -half), (tip, -half), (foot, half), align=None)
    return Pos(*P.SAW_AT) * blade & bite()


def smile():
    end, low = P.SMILE_END, P.SMILE_LOW
    out = trace(ThreePointArc((-end[0], end[1]), (0, low), end), P.SMILE_W)
    dx, dy = P.TICK
    for s in (1, -1):
        out += trace(Line((s * end[0] - dx, end[1] + s * dy), (s * end[0] + dx, end[1] - s * dy)), P.TICK_W)
    return Pos(P.SMILE_U, 0) * out


def eyes():
    return Sketch() + [Pos(u, P.EYE_V) * Ellipse(*P.EYE) for u in P.EYE_U]


@lru_cache(None)
def inks():
    """Colour areas of the smiley sticker, and the hole the black ones need in the others."""
    face = soft(Pos(*P.FACE_AT) * Circle(P.FACE_R) - bite())
    marks = soft(smile()) + eyes()
    hub = Pos(*P.SAW_AT) * Circle(P.SAW_HUB_R) & bite()
    black, hole = cut_out(marks + arched("TEAM", P.TEAM_R, P.TEAM_A, True) + arched("TERMITE", P.TERMITE_R, P.TERMITE_A, False))
    return {"yellow": face - hole, "black": black, "steel": hub, "silver": soft(saw()) - hub}, hole


def backing():
    sheet = Pos(0, (P.STICKER_V0 + P.STICKER_V1) / 2) * Rectangle(2 * P.STICKER_U, P.STICKER_V1 - P.STICKER_V0)
    areas, hole = inks()
    for ink in (*areas.values(), hole):
        sheet -= ink
    return sheet


@lru_cache(None)
def name_text():
    """(print, hole for it in the label)"""
    out = Sketch()
    for line, v in zip(P.NAME, P.NAME_V):
        out += Pos(P.NAME_U, v) * soft(Text(line, font_size=P.NAME_SIZE))
    return cut_out(out)


def label():
    return Pos(0, P.LABEL_V) * RectangleRounded(2 * P.LABEL_U, P.LABEL_H, P.LABEL_R) - name_text()[1]


PARTS = {"sticker_white": lambda: film(backing()), "label": lambda: film(label()), "label_text": lambda: film(name_text()[0]),
         **{f"sticker_{ink}": (lambda ink=ink: film(inks()[0][ink])) for ink in ("yellow", "black", "steel", "silver")}}
