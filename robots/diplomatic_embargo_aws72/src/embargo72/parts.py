"""Solids of the AWS 72 build, every dimension from params."""
from __future__ import annotations

import math

import build123d as bd
from embargo import common as C
from embargo.common import BIG, both, box, one, rod_x, slab_x
from embargo.screws import bore_end
from embargo.screws import cut_holes as _cut

from . import params as P
from .fasteners import screws


def cut_holes(name, solid):
    return _cut(screws(), name, solid)


def on_slope(s, depth=0.0):
    """(y, z) of a point s down the sloped face and `depth` under it."""
    return s * P.DOWN[0] - depth * P.OUT[0], P.TOP + s * P.DOWN[1] - depth * P.OUT[1]


def behind_slope(depth, x0, x1, back=BIG):
    """Slab of the nose between `depth` and `back` under the sloped face."""
    return slab_x([on_slope(-BIG, depth), on_slope(BIG, depth), on_slope(BIG, back), on_slope(-BIG, back)], x0, x1)


# ---------------------------------------------------------------- tub
def wells():
    web = P.PARTITION / 2
    # straight above the axle so the wheel lifts out, then following the wheel, then straight again
    reach = P.WHEEL_R + P.RUN
    foot = P.WHEEL_YF + math.sqrt(reach**2 - P.WELL_STEEP**2)
    back = P.PARTITION_Y + web
    front = slab_x([(back, BIG), (P.WELL_YF, BIG), (P.WELL_YF, -P.WELL_BEND), (foot, -P.WELL_STEEP), (foot, -BIG), (back, -BIG)],
                   P.WELL_IN, P.WELL_OUT)
    front = bd.fillet([e for e in front.edges() if e.bounding_box().size.X < P.RUN and abs(e.center().Z) < BIG], P.ROUND)
    lip = P.TOP - (P.WELL_YF + P.WELL_LIP) * (P.TOP - P.BOTTOM) / P.NOSE     # height where the nose is WELL_LIP thick
    front += box(P.WELL_IN, P.WELL_OUT, P.WELL_YF - 1, BIG, lip, BIG)
    rear = C.pocket(P, P.WELL_IN, P.WELL_OUT, -BIG, P.PARTITION_Y - web, -BIG, BIG)
    w = P.WEB_WALL
    hollow = box(P.WELL_IN + w, P.WELL_OUT, P.PARTITION_Y - web + w, P.PARTITION_Y + web - w, -BIG, P.WEB_ROOF)
    return front + rear + hollow


def ears(gap=0.0):
    """The lid's ear on each side and, with no gap, its seat in the tub."""
    r = P.EAR_R + gap
    mid = (P.LID_Z + P.TOP) / 2
    ear = bd.Pos(P.EAR_X, P.MID_Y, mid) * bd.Cylinder(r, P.SKIN) + box(P.BAY_X, P.EAR_X, P.MID_Y - r, P.MID_Y + r, P.LID_Z, P.TOP)
    rim = [e for e in ear.edges() if e.bounding_box().max.Z < mid and e.bounding_box().max.X > P.EAR_X - P.RUN]
    ear = bd.fillet(rim, P.EAR_ROUND[gap < 0])
    return both(ear)


def blade_slot(x):
    w = P.BLADE_SLOT / 2
    s = box(x - w, x + w, P.HINGE_Y - P.SLOT_BACK, BIG, -BIG, P.HINGE_Z + P.SLOT_ROOF)
    return bd.chamfer([e for e in s.edges() if e.center().Z > -BIG and e.center().Y < BIG], P.SLOT_BEVEL)


CHASSIS = C.chassis(P)


def outside():
    """The tub's outside: wheel wells, and a sloped nose that is hollow but for a block round each blade."""
    frame = box(-P.WELL_IN, P.WELL_IN, P.FRAME_YR, P.NOSE, P.BOTTOM, P.TOP)
    pods = both(box(P.WELL_IN, P.HALF_W, P.TAIL_Y, P.NOSE, P.BOTTOM, P.TOP))
    body = (frame + pods) & slab_x(P.SIDE_PROFILE, -BIG, BIG)
    body -= both(wells())
    low = P.BOTTOM + P.SKIN
    cavity = box(-P.BAY_X, P.BAY_X, P.BAY_YF - 1, P.NOSE, low, P.LID_Z) & behind_slope(P.NOSE_SKIN, -P.BAY_X, P.BAY_X)
    body -= bd.fillet([e for e in cavity.edges() if e.center().Y > P.BAY_YF - 1 + P.RUN / 100 and e.center().Z < P.LID_Z], P.ROUND)
    blocks = [box(x - P.BLOCK_W / 2, x + P.BLOCK_W / 2, P.BAY_YF, P.NOSE, low - 1, P.LID_Z + 1) & behind_slope(P.NOSE_SKIN / 2, -BIG, BIG, P.BLOCK_DEEP)
              for x in P.FORK_XS]
    for b in blocks:
        body += b
    return body


def ribs():
    """Walls that close the motor pockets along y, as the bay is longer than its motors, and the screw posts in the webs."""
    base = P.BOTTOM + P.SKIN / 2
    x0, h = P.MOTOR_X - P.MOTOR_TAIL - P.LID_GAP - P.RIB, P.LID_Z - base
    walls = [both(box(x0, P.BAY_X + P.RIB / 2, y0, y1, base, P.BAT_WALL_TOP)) for y0, y1 in P.MOTOR_WALLS]
    return walls + [bd.Pos(x, y, base + h / 2) * bd.Cylinder(P.POST_R, h) for x, y in P.POSTS]


def tub():
    cuts = [C.lead_gap(P), ears(), *(blade_slot(x) for x in P.FORK_XS)]
    body = C.switch_mount(P, CHASSIS.tub(ribs(), cuts, outside()))
    # blade pin: pressed in the blocks, slides in from the right
    body -= rod_x(P.PIN_BORE / 2, -P.PIN_X - P.LID_GAP, P.PIN_X - P.PIN_ENTRY, P.HINGE_Y, P.HINGE_Z)
    body -= bore_end((0, P.HINGE_Y, P.HINGE_Z), (-1, 0, 0), P.PIN_X + P.LID_GAP, P.PIN_BORE / 2)
    body -= rod_x(P.PIN_FREE / 2, P.PIN_X - P.PIN_ENTRY, BIG, P.HINGE_Y, P.HINGE_Z)
    return one(cut_holes("tub", body))


def lid():
    return one(cut_holes("lid", CHASSIS.lid([*C.radio_ribs(P), ears(-P.LID_GAP)])))


# ---------------------------------------------------------------- red plate (flat frame: x, s, outward)
def lettering_raw(bite=0.0):
    top = P.PLATE_T
    under = top - P.INK - P.INK_WEB - bite
    out = None
    for word, width, s0, s1 in P.TEXT:
        face = bd.Text(word, font_size=s1 - s0, font=P.FONT, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER))
        b = face.bounding_box()
        face = bd.scale(face, by=(width / b.size.X, (s1 - s0) / b.size.Y, 1))
        # stencil bridges: a gap up through every closed letter, so its island stays part of the red plate
        for hole in [w for f in face.faces() for w in f.inner_wires()]:
            face -= bd.Pos(hole.bounding_box().center().X, 0, 0) * bd.Rectangle(P.BRIDGE, BIG)
        # read from the front: the plate's s axis runs down and x runs to the reader's left
        text = bd.Pos(0, (s0 + s1) / 2, top - P.INK) * bd.Rot(0, 0, 180) * bd.extrude(face, P.INK)
        out = text if out is None else out + text
    s_top, s_foot = P.TEXT[0][2], P.TEXT[-1][3]
    out += box(-P.TEXT[0][1] / 2, P.TEXT[0][1] / 2, s_top, s_foot, under, top - P.INK)
    for x, s in P.PLATE_SCREWS:
        out -= bd.Pos(x, s, top) * bd.Cylinder(P.HEAD_CLEAR, BIG)
    return out


def lettering():
    return one(lettering_raw(P.INK_BITE))


def plate():
    s = box(-P.HALF_W, P.HALF_W, 0, P.PLATE_L, 0, P.PLATE_T) + box(-P.HALF_W, P.HALF_W, P.LIP_S, P.PLATE_L, 0, P.PLATE_T + P.LIP_T)
    w = P.PLATE_SLOT / 2
    for x in P.FORK_XS:
        s -= box(x - w, x + w, P.SLOT_S, BIG, -1, BIG)
    s -= lettering_raw()
    place = bd.Pos(0, 0, P.TOP) * bd.Rot(P.TILT, 0, 0)
    return one(place.inverse() * cut_holes("plate", place * s))


# ---------------------------------------------------------------- blades and pin
def blade():
    w = P.BLADE_T / 2
    s = slab_x(P.BLADE_PROFILE, -w, w) - rod_x(P.PIN_FREE / 2, -P.BLADE_T, P.BLADE_T, P.HINGE_Y, P.HINGE_Z)
    return one(s)


def hinge_pin():
    return one(rod_x(P.PIN_D / 2, -P.PIN_X, P.PIN_X))


def tyre():
    return C.tyre(P)


def wheel_hub():
    return C.wheel_hub(P)


PARTS = {f.__name__: f for f in (tub, lid, plate, lettering, blade, hinge_pin, tyre, wheel_hub)}


def build(part: str):
    return PARTS[part]()
