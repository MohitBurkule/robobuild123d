"""Grandmaster Smash: 150 g drum spinner copied from the AWS 72 / 73 / 69 photos.

`python3 robots/grandmaster_smash/make_spec.py` writes `spec.json` next to this file.

Frame: x = robot right, y = forward, z = up, mm. The wheel axle is at z = 0 and the floor at z = -WHEEL_R.
Sizes come from a two-photo camera solve (aws72 + aws73 share one set of dimensions, see REFERENCE.md), scaled by
SCALE so catalogue 2S / N10 parts fit inside the thin body (the current rule is a 150 mm square).

Architecture, read from the photos:
- thin flat tub with a screwed lid; each end is a "picture frame" round its wheel;
- GR1507 outrunner bolted by its 4-arm cross to a clear plate on the tub's left lug; the green drum sits over the bell,
  held by four long M2 screws in its open face; a gold ring with two teeth is screwed on the drum's inner end;
- a clear upright and a steel fork on each front lug, two M3 bolts through the three of them.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).parent
EPS = 0.5                                   # how far a cutter runs past the face it opens

# ---------------------------------------------------------------- masters
SCALE = 1.16                                # model / 100 mm wide robot of the photo solve
HALF_W = 50.0 * SCALE                       # 58
BODY_H = 14.2
SKIN = 1.0                                  # floor and lid
WALL = 1.6
ZT, ZB = BODY_H / 2, -BODY_H / 2
LID_Z = ZT - SKIN                           # underside of the lid = top of the tub walls
FLOOR_IN = ZB + SKIN
Y_REAR, Y_FRONT = -27.9, 18.2
REAR_CUT = (7.5, 3.6)                       # x and y of the slanted rear outer corners (aws72)

WHEEL_R, WHEEL_W, WHEEL_Y = 18.4, 9.0, -4.0
TYRE_T = 2.5
END_BAR = 3.0                               # outer bar of each end frame
RUN = 1.0                                   # running clearance
WHEEL_X = HALF_W - END_BAR - RUN - WHEEL_W / 2
SIDE_X = WHEEL_X - WHEEL_W / 2 - RUN        # outer face of the tub's side wall
SIDE_T = 2.4
FACE_X = SIDE_X - SIDE_T                    # gearbox face
FLOOR_Z = -WHEEL_R

DRUM_Y, DRUM_Z, DRUM_R = 23.6, 5.4, 15.8
DRUM_X0, DRUM_X1 = 9.0, 27.1                # green drum: inner end, open face
NECK_R, RING_X0, RING_T = 15.5, 1.0, 3.0
RING_X1 = RING_X0 + RING_T
RING_R, RING_BORE, TOOTH = 17.1, 10.3, 0.9
RING_SCREW_R, RING_HOLE = (RING_R + RING_BORE) / 2, 1.1   # equal webs inside and outside the screw holes
MOTOR_X = 7.4                               # GR1507 origin; body -10.4 .. +6.7, shaft tip +18.7
BELL_TOP, BASE_BACK, BELL_R, SHAFT_TIP = MOTOR_X + 6.7, MOTOR_X - 10.4, 9.8, MOTOR_X + 18.7
BELL_SCREW_R, BELL_PHASE = 4.5, 45.0   # GR1507 bell taps; all four clear the upright
PLATE_T = 3.0
PLATE_X1, PLATE_X0 = BASE_BACK, BASE_BACK - PLATE_T
FRONT_DRUM = 3.2                            # front face of the tub behind the rotor
FRONT_BAY = 11.0                            # front face of the left bay, beside the motor plate

UP_T, FORK_T = 3.0, 1.5
LUG_IN = 36.0                               # inner face of the front lugs; fork, then upright, stack inboard of it
FORK_X0, UP_X0 = LUG_IN - FORK_T, LUG_IN - FORK_T - UP_T
UP_Y, UP_W, UP_TOP, UP_BOT = 14.2, 7.4, 23.6, FLOOR_Z + 0.6
BOLT_Z = 3.2
BOLT_HOLE = 1.6                             # close-fit M3
M3_PILOT = 1.3                              # M3 bolts cut their thread in the printed lug, 7.5 mm deep
CORNER_R = 1.25                             # every loaded inside corner of the print
EAR_X1 = 47.0                           # the lid runs this far out over the rear bar
RELIEF_R = 1.2                              # round relief so the fork seats square against lug and rib
RIB_T = 2.6                                 # rib on the lug behind fork and upright, takes frontal hits
FORK_LEN, FORK_W, FORK_Z = 42.5, 4.4, -5.0  # arm length, width and root height

BAT = (36.0, 17.0, 11.0)
BAT_AT = (5.4, -17.7, FLOOR_IN + BAT[2] / 2 + 0.1)
RX = (23.0, 16.0, 5.0)
RX_AT = (-26.3, -17.2, FLOOR_IN + RX[2] / 2 + 0.1)
ESC = (22.0, 11.0, 4.0)
ESC_AT = (RX_AT[0] - 0.4, Y_REAR + 8.6, LID_Z - 0.1 - ESC[2] / 2)   # in a printed cradle under the lid, above the receiver
ESC_FIT, ESC_WALL = 0.15, 1.2
SWITCH = (11.8, 3.8, 4.0)
SWITCH_AT = (1.0, -3.3, ZT - 0.3 - SWITCH[2] / 2)   # in the deck window behind the drum (aws72)
FIT = 0.25
POST_R = 2.7
REAR_POSTS = [(-41.0, -23.2), (41.0, -23.2)]
FRONT_POSTS = [(-40.2, 7.4), (40.2, 7.4)]
EAR_Y1 = Y_FRONT                            # the lid ears cover the lugs
LID_GAP = 0.15
GEAR_W, GEAR_H = 10.0, 12.0                 # N10 gearbox in y and z
MOTOR_BACK = FACE_X - 22.5                  # back of its can
M2_PILOT = 0.8                              # M2 thread-forming into a print, 5 mm deep
INSERT_R, INSERT_L = 1.6, 3.0               # catalogue heatset_m2
PLATE_BOLTS = [(5.0, -2.6), (5.0, 3.0)]     # clear of the ring, so the plate comes off with the drum on
PLATE_Y0, PLATE_TOP = 0.8, 6.0              # root of the plate, let into a slot in the tub front
PLATE_SLOT = 0.15
ROOT_C = 1.2                                # corner taken off the root, keeps the floor slot short
LEAD_Z = 2.2                                # height of the lead hole in the bay front
LEAD_Y, LEAD_R = 19.4, 1.9                  # hole that takes the three phase leads through the plate
LUG_T = 4.2                                 # depth of the plate lug behind the plate
BAY_X = -21.0                               # left face of the bay
LEAD_X = (BAY_X + WALL + PLATE_X0 - LUG_T) / 2

GREEN, YELLOW, BLACK, CLEAR, GOLD, STEEL = "#2fd13a", "#c5e02a", "#26282b", "#cfe6e2", "#c9a23a", "#a9afb5"


# ---------------------------------------------------------------- shape helpers
def r4(v):
    return round(float(v), 4)


def place(shape, at=(0, 0, 0), rot=None):
    d = {"type": "place", "shape": shape, "at": [r4(v) for v in at]}
    if rot:
        d["rot"] = [r4(v) for v in rot]
    return d


def block(x0, x1, y0, y1, z0, z1):
    return place({"type": "box", "size": [r4(x1 - x0), r4(y1 - y0), r4(z1 - z0)]},
                 ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def cyl_x(r, x0, x1, y, z):
    return place({"type": "cylinder", "radius": r4(r), "height": r4(x1 - x0)}, ((x0 + x1) / 2, y, z), (0, 90, 0))


def cyl_z(r, z0, z1, x, y):
    return place({"type": "cylinder", "radius": r4(r), "height": r4(z1 - z0)}, (x, y, (z0 + z1) / 2))


def prism_yz(pts, x0, x1):
    return place({"type": "prism", "points": [[r4(a), r4(b)] for a, b in pts], "height": r4(x1 - x0)},
                 ((x0 + x1) / 2, 0, 0), (90, 0, 90))


def prism_xy(pts, z0, z1):
    return place({"type": "prism", "points": [[r4(a), r4(b)] for a, b in pts], "height": r4(z1 - z0)},
                 (0, 0, (z0 + z1) / 2))


def union(*items):
    return {"type": "union", "items": list(items)}


def cut(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


def mirror_x(s):
    return {"type": "mirror", "shape": s, "axis": "x"}


def both(s):
    return [s, mirror_x(s)]


def arc(cy, cz, r, a0, a1, n):
    return [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def polar(n, r, phase=0.0):
    return [(r * math.cos(math.radians(phase + 360 * k / n)), r * math.sin(math.radians(phase + 360 * k / n)))
            for k in range(n)]


# ---------------------------------------------------------------- tub and lid
def plan(inset=0.0):
    """Plan outline of the tub between the wheels: shallow behind the rotor, deeper beside the motor plate (left)."""
    i = inset
    return [(-SIDE_X + i, Y_REAR + i), (SIDE_X - i, Y_REAR + i), (SIDE_X - i, FRONT_DRUM - i),
            (PLATE_X0 - i, FRONT_DRUM - i), (PLATE_X0 - i, FRONT_BAY - i), (BAY_X + i, FRONT_BAY - i),
            (BAY_X + i, FRONT_DRUM - i), (-SIDE_X + i, FRONT_DRUM - i)]


def end_frame():
    """Right-hand wheel frame: rear bar, outer bar, front pad, all one print with the tub."""
    y1 = WHEEL_Y - WHEEL_R - RUN
    return [block(SIDE_X, HALF_W, Y_REAR, y1, ZB, LID_Z), block(EAR_X1, HALF_W, Y_REAR, y1, ZB, ZT),
            block(HALF_W - END_BAR, HALF_W, Y_REAR, Y_FRONT, ZB, ZT),
            block(SIDE_X, HALF_W, WHEEL_Y + WHEEL_R + RUN, Y_FRONT, ZB, LID_Z),
            block(EAR_X1, HALF_W, WHEEL_Y + WHEEL_R + RUN, Y_FRONT, ZB, ZT),
            block(LUG_IN, SIDE_X, FRONT_DRUM - WALL, Y_FRONT, ZB, LID_Z)]


def motor_seat():
    """Right-hand rib behind the gearbox; the lid's tongue stops the can and its key closes the shaft slot."""
    y0 = WHEEL_Y - GEAR_W / 2
    return [block(FACE_X - 2.3, FACE_X - 1.1, y0 - 1.5, y0 - 0.1, FLOOR_IN - EPS, 2.0)]


def floor_fillet(x0, x1, y):
    """Fillet between the floor and the front wall (wall face at y, floor in front of it), along x."""
    r = CORNER_R
    return cut(block(x0, x1, y - r, y + EPS, FLOOR_IN - EPS, FLOOR_IN + r), cyl_x(r, x0 - EPS, x1 + EPS, y - r, FLOOR_IN + r))


def lug_fillet(x, y0, y1):
    """Fillet between the floor and the bay side of the plate lug (lug face at x), along y."""
    r = CORNER_R
    rod = place({"type": "cylinder", "radius": r, "height": y1 - y0 + 2 * EPS}, (x - r, (y0 + y1) / 2, FLOOR_IN + r), (90, 0, 0))
    return cut(block(x - r, x + EPS, y0, y1, FLOOR_IN - EPS, FLOOR_IN + r), rod)


def lug_rib():
    y1 = UP_Y - UP_W / 2 - 0.1
    return block(UP_X0 + 0.5, LUG_IN + EPS, y1 - RIB_T, y1, ZB, LID_Z)


def tub():
    shell = cut(prism_xy(plan(), ZB, LID_Z), prism_xy(plan(WALL), FLOOR_IN, LID_Z + EPS))
    lug_x0 = PLATE_X0 - LUG_T
    bx, by, bz = BAT_AT
    front = by + BAT[1] / 2 + 0.2
    solid = union(
        shell, *[q for s in end_frame() + motor_seat() for q in both(s)],
        *both(block(FACE_X, SIDE_X, Y_REAR, FRONT_DRUM, ZB, LID_Z)),                       # thicker gearbox walls
        block(lug_x0, PLATE_X0, FRONT_DRUM - WALL, FRONT_BAY, ZB, LID_Z),                     # motor plate lug
        *[cyl_z(POST_R, ZB, LID_Z, x, y) for x, y in REAR_POSTS],
        *both(block(REAR_POSTS[1][0] - POST_R, SIDE_X, Y_REAR, REAR_POSTS[1][1], ZB, LID_Z)),
        *[block(*sorted((bx + s * (BAT[0] / 2 + FIT), bx + s * (BAT[0] / 2 + FIT + 1.2))), by - 3.0, by + 0.8, FLOOR_IN - EPS, 1.0)
          for s in (-1, 1)],                                                                  # battery side stops
        block(bx - 9.0, bx + 9.0, front, front + 1.2, FLOOR_IN - EPS, -1.0))                # battery front stop
    cuts = [cyl_z(INSERT_R - 0.05, LID_Z - INSERT_L - 3.0, LID_Z + EPS, x, y) for x, y in REAR_POSTS + FRONT_POSTS]
    cuts.append(place({"type": "cylinder", "radius": LEAD_R, "height": 2 * WALL + 2 * EPS}, (LEAD_X, FRONT_BAY, LEAD_Z), (90, 0, 0)))
    cuts += [cyl_x(INSERT_R - 0.05, PLATE_X0 - LUG_T - EPS, PLATE_X0 + EPS, y, z) for y, z in PLATE_BOLTS]
    for s in (1, -1):
        wall = sorted((s * (FACE_X - EPS), s * (SIDE_X + EPS)))
        motor = sorted((s * (MOTOR_BACK + 9.0), s * FACE_X))
        cuts += [block(*motor, WHEEL_Y - GEAR_W / 2 - 0.1, WHEEL_Y + GEAR_W / 2 + 0.1, FLOOR_IN, LID_Z + EPS),   # gearbox seat
                 cyl_x(2.15, *wall, WHEEL_Y, 0),                                               # gearbox boss + shaft
                 block(*wall, WHEEL_Y - 2.15, WHEEL_Y + 2.15, 0, LID_Z + EPS)]                 # drop-in slot
        cuts += [cyl_x(M3_PILOT, *sorted((s * (LUG_IN - EPS), s * (SIDE_X + 3.6))), UP_Y, z)
                 for z in (-BOLT_Z, BOLT_Z)]
    r = CORNER_R                                                                              # floor slot, round-ended past the root
    cuts.append(plate_slot(FLOOR_IN - EPS))
    w = (PLATE_X0, PLATE_X1 + PLATE_SLOT)
    floor_y = PLATE_Y0 + ROOT_C - r - 0.2
    c = 1.4                                                                                   # its inner corners, cut at 45 deg
    y1 = FRONT_DRUM + 1.5
    cuts.append(prism_xy([(w[0], y1), (w[0], floor_y + c), (w[0] + c, floor_y), (w[1] - c, floor_y), (w[1], floor_y + c), (w[1], y1)],
                         ZB - EPS, FLOOR_IN + EPS))
    dx, dy = REAR_CUT
    cuts += both(prism_xy([(HALF_W - dx, Y_REAR), (HALF_W - dx, Y_REAR - EPS), (HALF_W + EPS, Y_REAR - EPS), (HALF_W + EPS, Y_REAR + dy),
                           (HALF_W, Y_REAR + dy)], ZB - EPS, ZT + EPS))
    body = union({"type": "round_inside", "shape": solid, "radius": CORNER_R, "axis": "z"}, *both(lug_rib()),
                 floor_fillet(lug_x0 + 1.0, PLATE_X1 + 5.0, FRONT_DRUM - WALL), lug_fillet(lug_x0, FRONT_DRUM - WALL - 0.2, FRONT_BAY - WALL + 0.2))
    corner = cyl_z(RELIEF_R, ZB - EPS, ZT + EPS, LUG_IN - 0.3, UP_Y - UP_W / 2 + 0.2)
    return cut(body, *cuts, *both(corner))


def plate_slot(z0):
    """Slot in the tub front (and lid edge) that the motor plate's root drops into."""
    return block(PLATE_X0, PLATE_X1 + PLATE_SLOT, PLATE_Y0 - PLATE_SLOT, FRONT_DRUM + 1.5, z0, ZT + EPS)


def esc_cradle():
    """Weapon ESC hangs under the lid: two printed walls along it, end stops, and a lip under each long edge."""
    ex, ey, ez = ESC_AT
    hx, hy, low = ESC[0] / 2 + ESC_FIT, ESC[1] / 2 + ESC_FIT, ez - ESC[2] / 2 - 0.05
    out = []
    for s in (-1, 1):
        def side(y0, y1, x, z0, z1):
            return block(ex - x, ex + x, *sorted((ey + s * y0, ey + s * y1)), z0, z1)
        out += [side(hy, hy + ESC_WALL, hx if s > 0 else 5.0, low - 0.8, LID_Z + EPS), side(hy - 0.5, hy + ESC_WALL, 3.0, low - 0.8, low)]
    return out + [block(*sorted((ex + e * hx, ex + e * (hx + ESC_WALL))), ey + hy - 1.5, ey + hy + ESC_WALL, low + 1.0, LID_Z + EPS)
                  for e in (-1, 1)]


def lid():
    sx, sy, sz = SWITCH_AT
    hx, hy = SWITCH[0] / 2 + 0.15, SWITCH[1] / 2 + 0.15
    ears = both(block(LUG_IN, SIDE_X - LID_GAP, FRONT_DRUM - EPS, EAR_Y1, LID_Z, ZT))
    ears += both(block(SIDE_X - 2.0, EAR_X1 - LID_GAP, Y_REAR + LID_GAP, WHEEL_Y - WHEEL_R - RUN, LID_Z, ZT))
    ears += both(block(SIDE_X - 2.0, EAR_X1 - LID_GAP, WHEEL_Y + WHEEL_R + RUN, Y_FRONT, LID_Z, ZT))
    pads = [block(BAT_AT[0] + s * 9 - 1, BAT_AT[0] + s * 9 + 1, BAT_AT[1] - 6, BAT_AT[1] + 6, BAT_AT[2] + BAT[2] / 2 + 0.05,
                  LID_Z + EPS) for s in (-1, 1)]                                              # hold the pack down
    pads += [block(s * 34 - 5, s * 34 + 5, WHEEL_Y - 1, WHEEL_Y + 1, GEAR_H / 2 + 0.03, LID_Z + EPS) for s in (-1, 1)]
    for s in (-1, 1):
        pads += [block(*sorted((s * (MOTOR_BACK - 1.7), s * (MOTOR_BACK - 0.1))), WHEEL_Y - 3, WHEEL_Y + 3, 4.0, LID_Z + EPS),
                 block(*sorted((s * (FACE_X + 0.1), s * (SIDE_X - LID_GAP))), WHEEL_Y - 2.0, WHEEL_Y + 2.0, 2.3, LID_Z + EPS)]
    holder = block(sx - hx - 1.2, sx + hx + 1.2, sy - hy - 1.2, sy + hy + 1.2, sz - SWITCH[2] / 2, LID_Z + EPS)
    under = sz - SWITCH[2] / 2 - 0.05
    lips = [block(sx - 2, sx + 2, *sorted((sy + s * (hy - 0.5), sy + s * (hy + 1.2))), under - 0.8, under) for s in (-1, 1)]
    lips += [block(sx - 2, sx + 2, *sorted((sy + s * hy, sy + s * (hy + 1.2))), under - 0.8, under + 1) for s in (-1, 1)]
    collar = cut(holder, block(sx - hx, sx + hx, sy - hy, sy + hy, sz - SWITCH[2], ZT + EPS))
    window = block(sx - hx, sx + hx, sy - hy, sy + hy, LID_Z - EPS, ZT + EPS)
    deck = {"type": "round_inside", "shape": union(prism_xy(plan(LID_GAP), LID_Z, ZT), *ears), "radius": CORNER_R, "axis": "z"}
    return cut(union(cut(deck, window), *pads, *esc_cradle(), collar, *lips), plate_slot(LID_Z - EPS),
               *[cyl_z(1.2, LID_Z - EPS, ZT + EPS, x, y) for x, y in REAR_POSTS + FRONT_POSTS])


# ---------------------------------------------------------------- weapon (local frame: origin on the axis, x = world x)
def drum():
    f = 3.0
    prof = [(0, RING_X1), (NECK_R, RING_X1), (NECK_R, DRUM_X0 - 1.0), (DRUM_R, DRUM_X0), (DRUM_R, DRUM_X1 - f)]
    prof += [(DRUM_R - f + f * math.cos(math.radians(a)), DRUM_X1 - f + f * math.sin(math.radians(a)))
             for a in (18, 36, 54, 72, 90)] + [(0, DRUM_X1)]
    body = place({"type": "revolve", "profile": [[r4(r), r4(x)] for r, x in prof]}, (0, 0, 0), (0, 90, 0))
    cuts = [cyl_x(BELL_R + 0.6, RING_X1 - EPS, BELL_TOP, 0, 0), cyl_x(2.5, BELL_TOP - EPS, DRUM_X1 + EPS, 0, 0)]
    for y, z in bell_screws():
        cuts.append(cyl_x(1.1, BELL_TOP - EPS, DRUM_X1 + EPS, y, z))
    for y, z in ring_screws():
        cuts.append(cyl_x(M2_PILOT, RING_X1 - EPS, RING_X1 + 8.4, y, z))
    return cut(body, *cuts)


SCREW_SEAT = DRUM_X1                        # the four long bell screws sit on the open face (aws72)


def bell_screws():
    """The GR1507 bell's own four M2 taps on 9 mm, in the drum frame (see MOTOR_ROT)."""
    out = []
    for k in range(4):
        a = math.radians(BELL_PHASE + 90 * k)
        y, z = BELL_SCREW_R * math.cos(a), BELL_SCREW_R * math.sin(a)
        out.append((z, -y))                 # rotation by -90 deg about x
    return out


def ring_screws():
    return polar(4, RING_SCREW_R, 45)


def ring():
    """Laser-cut gold ring with two teeth."""
    tooth = [(-3.2, RING_R - 1.5), (-3.2, RING_R + 0.3), (1.6, RING_R + TOOTH), (3.0, RING_R + TOOTH), (3.0, RING_R - 1.5)]
    teeth = [[(y, z) for y, z in tooth], [(-y, -z) for y, z in tooth]]
    disc = union(cyl_x(RING_R, RING_X0, RING_X1, 0, 0), *[prism_yz(t, RING_X0, RING_X1) for t in teeth])
    return cut({"type": "round_inside", "shape": disc, "radius": 0.3, "axis": "x"},
               cyl_x(RING_BORE, RING_X0 - EPS, RING_X1 + EPS, 0, 0),
               *[cyl_x(RING_HOLE, RING_X0 - EPS, RING_X1 + EPS, y, z) for y, z in ring_screws()])


def motor_plate():
    """Clear plate: 4-arm motor cross at the front, root let into the tub and two M2 screws into its lug, one lead hole."""
    outline = arc(DRUM_Y, DRUM_Z, 10.5, 100, -92, 24) + [(PLATE_Y0 + 8.0, ZB + 0.3), (PLATE_Y0 + ROOT_C, ZB + 0.3),
                                                             (PLATE_Y0, ZB + 0.3 + ROOT_C), (PLATE_Y0, PLATE_TOP)]
    holes = [cyl_x(1.15, PLATE_X0 - EPS, PLATE_X1 + EPS, DRUM_Y + y, DRUM_Z + z) for y, z in stator_screws()]
    holes += [cyl_x(1.15, PLATE_X0 - EPS, PLATE_X1 + EPS, y, z) for y, z in PLATE_BOLTS]
    return cut(prism_yz(outline, PLATE_X0, PLATE_X1), *holes, cyl_x(LEAD_R, PLATE_X0 - EPS, PLATE_X1 + EPS, LEAD_Y, DRUM_Z))


def motor_shaft():
    """The GR1507's 5 mm shaft with its M5 x 0.8 thread over the last 8 mm."""
    r, root, pitch, tip = 2.5, 2.1, 0.8, SHAFT_TIP
    prof = [(0, MOTOR_X - 8.4), (r, MOTOR_X - 8.4)]
    for k in range(10):
        x = tip - 8.0 + pitch * k
        prof += [(r, x - 0.2), (root, x), (r, x + 0.2)]
    prof += [(r, tip), (0, tip)]
    return place({"type": "revolve", "profile": [[r4(a), r4(b)] for a, b in prof]}, (0, 0, 0), (0, 90, 0))


def stator_screws():
    return [(6.0, 0.0), (0.0, 6.0), (0.0, -6.0)]      # the fourth arm (toward the tub) carries the leads


# ---------------------------------------------------------------- wheels, uprights, forks
def hub():
    r = WHEEL_R - TYRE_T
    body = cut(cyl_x(r, -4, 4, 0, 0), cyl_x(r - 2.2, -4 - EPS, -1.2, 0, 0), cyl_x(r - 2.2, 1.2, 4 + EPS, 0, 0))
    body = union(body, cyl_x(3.6, -4, 4, 0, 0))
    spokes = [cyl_x(3.3, -2, 2, y, z) for y, z in polar(5, 8.4, 18)]
    bore = {"type": "intersect", "items": [cyl_x(1.5, -4 - EPS, 2.9, 0, 0), block(-9, 9, -1.0, 9, -9, 9)]}
    return cut(body, *spokes, bore)


def tyre():
    r = WHEEL_R - TYRE_T
    grooves = [cyl_x(0.45, -WHEEL_W, WHEEL_W, y, z) for y, z in polar(36, WHEEL_R + 0.05)]
    return cut(cyl_x(WHEEL_R, -WHEEL_W / 2, WHEEL_W / 2, 0, 0), cyl_x(r - 0.15, -WHEEL_W, WHEEL_W, 0, 0), *grooves)


def upright():
    c = 1.5
    y0, y1 = UP_Y - UP_W / 2, UP_Y + UP_W / 2
    pts = [(y0 + c, UP_BOT), (y1 - c, UP_BOT), (y1, UP_BOT + c), (y1, UP_TOP - c), (y1 - c, UP_TOP), (y0 + c, UP_TOP),
           (y0, UP_TOP - c), (y0, UP_BOT + c)]
    return cut(prism_yz(pts, UP_X0, UP_X0 + UP_T),
               *[cyl_x(BOLT_HOLE, UP_X0 - EPS, UP_X0 + UP_T + EPS, UP_Y, z) for z in (-BOLT_Z, BOLT_Z)])


def fork():
    """Steel strip: a two-bolt tab, a straight arm to the floor, a barbed chisel tip."""
    py, pz = UP_Y, FORK_Z
    tz = FLOOR_Z + 0.8
    ty = py + math.sqrt(FORK_LEN ** 2 - (tz - pz) ** 2)
    ux, uz = (ty - py) / FORK_LEN, (tz - pz) / FORK_LEN
    def on(s, h):
        return py + ux * s - uz * h, pz + uz * s + ux * h
    h = FORK_W / 2
    arm = [on(0, -h), on(FORK_LEN - 5, -h), (ty, tz), on(FORK_LEN - 0.6, 0.7), on(FORK_LEN - 13, h + 2.0),
           on(FORK_LEN - 13.8, h), on(0, h)]
    tab = [(UP_Y - UP_W / 2, ZB + 0.9), (UP_Y + UP_W / 2, ZB + 0.9), (UP_Y + UP_W / 2, ZT - 0.2), (UP_Y - UP_W / 2, ZT - 0.2)]
    strip = union(prism_yz(tab, FORK_X0, LUG_IN), prism_yz(arm, FORK_X0, LUG_IN))
    return cut({"type": "round_inside", "shape": strip, "radius": 0.2, "axis": "x"},
               *[cyl_x(BOLT_HOLE, FORK_X0 - EPS, LUG_IN + EPS, UP_Y, z) for z in (-BOLT_Z, BOLT_Z)])


# ---------------------------------------------------------------- spec
def build():
    pivot = [0, DRUM_Y, DRUM_Z]
    spin = {"parent": "weapon", "rotates_with": "weapon"}
    parts = [
        {"id": "chassis", "kind": "structure", "material": "petg", "process": "fdm", "shape": tub(), "at": [0, 0, 0],
         "color": GREEN, "print_orientation": "+z"},
        {"id": "lid", "kind": "cover", "material": "petg", "process": "fdm", "shape": lid(), "at": [0, 0, 0],
         "color": "#35dd42", "print_orientation": "-z"},
        {"id": "motor_plate", "kind": "structure", "material": "pc", "process": "laser", "shape": motor_plate(),
         "at": [0, 0, 0], "color": CLEAR, "stock": "3 mm clear polycarbonate"},
        {"id": "weapon", "kind": "weapon", "material": "petg", "process": "fdm", "shape": drum(), "at": pivot,
         "color": GREEN, "print_orientation": "-x", "rotates_with": "weapon", "solid_fraction": 0.85,
         "weapon": {"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0,
                    "motor": "weapon_motor_stator"},
         "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": pivot, "min": 0, "max": 360, "default": 0}},
        {"id": "ring", "kind": "other", "material": "hardox", "process": "laser", "shape": ring(), "at": [0, 0, 0],
         "color": GOLD, "stock": "hardened wear plate, painted gold", "secondary_ops": ["drilled"], **spin},
        {"id": "weapon_motor_stator", "kind": "weapon_motor", "catalog": "gr1507", "at": [MOTOR_X, DRUM_Y, DRUM_Z],
         "rot": [-90, 0, 0], "exposed": True,
         "exposed_reason": "direct-drive drum: the motor's back stands in the open between ring and plate on the real "
                           "robot (aws69, aws73)"},
        {"id": "weapon_motor_can", "kind": "other", "role": "rotor", "catalog": "gr1507_can", "at": [MOTOR_X, 0, 0],
         "rot": [-90, 0, 0], **spin},
        {"id": "weapon_shaft", "kind": "shaft", "material": "steel", "process": "cots", "solid_fraction": 0.05,
         "stock": "GR1507 5 mm shaft (part of the motor)", "label": "GR1507's own 5 mm shaft (its mass is in the motor)",
         "shape": motor_shaft(), "at": [0, 0, 0], "shaft_of": "weapon_motor_stator",
         "color": "#777777", **spin},
        {"id": "el_battery", "kind": "battery", "catalog": "lipo_2s_350", "at": list(BAT_AT), "rot": [0, 0, 0],
         "retained": "press_fit"},
        {"id": "el_rx", "kind": "esc", "catalog": "malenki_nano", "at": list(RX_AT), "rot": [0, 0, 0], "retained": "tape"},
        {"id": "el_wesc", "kind": "esc", "catalog": "bbb_ant_esc", "at": list(ESC_AT), "rot": [0, 0, 0],
         "retained": "snap"},
        {"id": "el_switch", "kind": "switch", "catalog": "switch_slide_12x4", "at": list(SWITCH_AT), "retained": "snap",
         "tool_free": True, "marked": True, "off_dir": [-1, 0, 0]},
    ]
    fasteners, conns, overlap = [], [], []
    module = ["motor_plate", "weapon_motor_stator", "weapon_motor_can", "weapon", "ring"]

    def insert(i, at, rot, host):
        parts.append({"id": i, "kind": "insert", "catalog": "heatset_m2", "at": [r4(v) for v in at], "rot": rot,
                      **(spin if host == "weapon" else {})})
        conns.append({"a": i, "b": host, "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
                      "reason": "knurled brass insert melted into its printed bore"})
        overlap.append({"a": i, "b": host, "max_depth_mm": 0.2, "reason": "heat-set insert: 3.2 OD melted into a 3.1 bore"})

    def screw(i, d, at, direction, through, into, why, head="button", tool="hex1.3", before=()):
        fasteners.append({"id": i, "designation": d, "head": head, "at": [r4(v) for v in at], "dir": direction,
                          "through": through, "threads_into": into, "tool": tool, "removable": True, "reason": why,
                          **({"access_before": list(before)} if before else {})})

    # Build order: uprights, motor plate, motor, then the drum with its ring already on.
    rotor = ["weapon", "ring", "weapon_motor_can", "weapon_shaft"] 
    motor = ["weapon_motor_stator", *rotor]
    for k, (x, y) in enumerate(REAR_POSTS + FRONT_POSTS):
        insert(f"ins_lid{k}", (x, y, LID_Z - INSERT_L / 2), [0, 0, 0], "chassis")
        screw(f"fs_lid{k}", "M2x6", (x, y, ZT), [0, 0, -1], ["lid"], f"ins_lid{k}", "lid and battery cover to the tub")
    for k, (y, z) in enumerate(PLATE_BOLTS):
        insert(f"ins_plate{k}", (PLATE_X0 - INSERT_L / 2, y, z), [0, 90, 0], "chassis")
        screw(f"fs_plate{k}", "M2x6", (PLATE_X1, y, z), [-1, 0, 0], ["motor_plate"], f"ins_plate{k}",
              "motor plate on the tub lug: carries the weapon reaction", before=motor)
    for k, (y, z) in enumerate(stator_screws()):
        screw(f"fs_wm{k}", "M2x5", (PLATE_X0, DRUM_Y + y, DRUM_Z + z), [1, 0, 0], ["motor_plate"], "weapon_motor_stator",
              "stator cross to the motor plate")
    for k, (y, z) in enumerate(bell_screws()):
        screw(f"fs_drum{k}", "M2x16", (SCREW_SEAT, DRUM_Y + y, DRUM_Z + z), [-1, 0, 0], ["weapon"], "weapon_motor_can",
              "drum to the bell: the four screws in the photo's drum face")
    for k, (y, z) in enumerate(ring_screws()):
        screw(f"fs_ring{k}", "M2x8", (RING_X0, DRUM_Y + y, DRUM_Z + z), [1, 0, 0], ["ring"], "weapon",
              "tooth ring to the drum neck",
              before=["motor_plate", "chassis", "weapon_motor_stator"])
    for n, s in (("r", 1), ("l", -1)):
        flip = (lambda q: q) if s > 0 else mirror_x
        parts += [
            {"id": f"motor_{n}", "kind": "motor", "catalog": "bbb_n10_1000rpm", "at": [r4(s * (FACE_X - 11.25)), WHEEL_Y, 0],
             "rot": [90, 0, 0 if s > 0 else 180]},
            {"id": f"hub_{n}", "kind": "pulley", "material": "petg", "process": "fdm", "color": YELLOW, "shape": flip(hub()),
             "at": [s * WHEEL_X, WHEEL_Y, 0], "print_orientation": "+x" if s > 0 else "-x", "parent": "chassis",
             "rotates_with": f"wheel_{n}",
             "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [s * WHEEL_X, WHEEL_Y, 0], "min": 0, "max": 360,
                       "default": 0}},
            {"id": f"wheel_{n}", "kind": "wheel", "material": "tpu", "process": "fdm", "color": BLACK, "shape": tyre(),
             "at": [0, 0, 0], "print_orientation": "+x", "parent": f"hub_{n}", "tyre_of": f"hub_{n}",
             "rotates_with": f"wheel_{n}"},
            {"id": f"upright_{n}", "kind": "plate", "material": "pc", "process": "laser", "color": CLEAR,
             "min_web_mm": 2.0, "min_web_reason": "photo solve: the real 7.6 mm (scaled) strip carries M3 bolts, 2.1 mm each side",
             "shape": flip(upright()), "at": [0, 0, 0], "stock": "3 mm clear polycarbonate"},
            {"id": f"fork_{n}", "kind": "fork", "material": "steel", "process": "laser", "color": STEEL,
             "shape": flip(fork()), "at": [0, 0, 0], "stock": "1.5 mm sheet"},
        ]
        for k, z in enumerate((-BOLT_Z, BOLT_Z)):
            screw(f"fs_up_{n}{k}", "M3x12", (s * UP_X0, UP_Y, z), [s, 0, 0], [f"upright_{n}", f"fork_{n}"],
                  "chassis", "fork and upright to the front lug", "button", "hex2", motor if s > 0 else ())
        conns += [
            {"a": f"motor_{n}", "b": "chassis", "method": "interlock", "reason": "gearbox boss sits in the side wall keyhole, cradle rib and the lid tongue behind the can hold it, lid pad closes the top"},
            {"a": f"hub_{n}", "b": f"motor_{n}", "method": "press_fit", "interference_mm": 0.05, "mechanical_key": True,
             "reason": "D-bore pressed on the 3 mm D-shaft of the gearmotor, the flat carries the torque"},
            {"a": f"wheel_{n}", "b": f"hub_{n}", "method": "press_fit", "interference_mm": 0.3,
             "reason": "TPU tyre stretched over the printed hub rim, 0.3 mm on the diameter"},
            {"a": f"upright_{n}", "b": "chassis", "method": "screw", "mechanical_key": True,
             "reason": "two M3 bolts threaded 7.5 mm into the lug, its back edge bears on the lug rib"},
            {"a": f"fork_{n}", "b": "chassis", "method": "screw", "mechanical_key": True,
             "reason": "clamped by the same two M3 bolts, its tab bears on the lug rib"}]
        overlap.append({"a": f"wheel_{n}", "b": f"hub_{n}", "max_depth_mm": 0.3, "reason": "stretched TPU tyre on its hub"})
        overlap.append({"a": f"motor_{n}", "b": f"hub_{n}", "max_depth_mm": 0.4, "reason": "the hub's D-flat sits pressed on the shaft's flat"})
    conns += [
        {"a": "lid", "b": "ins_lid0", "method": "screw", "reason": "four M2 screws into heat-set inserts in the tub"},
        {"a": "motor_plate", "b": "ins_plate0", "method": "screw", "mechanical_key": True,
         "reason": "root slotted into the tub front and two M2 screws into heat-set inserts in the lug"},
        {"a": "weapon_motor_stator", "b": "motor_plate", "method": "screw", "reason": "three M2 screws into the stator cross"},
        {"a": "weapon", "b": "weapon_motor_can", "method": "screw", "mechanical_key": True,
         "reason": "four M2 screws into the bell's own taps, bore centred on the motor shaft"},
        {"a": "ring", "b": "weapon", "method": "screw", "mechanical_key": True,
         "reason": "four M2 screws threaded 5 mm into the drum neck"},
        {"a": "weapon_motor_can", "b": "weapon_motor_stator", "method": "shaft",
         "reason": "the motor's own shaft runs in its two ball bearings, held by the factory circlip at the base"},
        {"a": "weapon_shaft", "b": "weapon_motor_can", "method": "press_fit", "interference_mm": 0.02, "mechanical_key": True,
         "reason": "the GR1507's own shaft, pressed into its bell at the factory"},
        {"a": "el_battery", "b": "chassis", "method": "interlock", "reason": "pack boxed in by the tub ribs, lid pads close the top"},
        {"a": "el_rx", "b": "chassis", "method": "tape", "reason": "foam-taped to the tub floor, 23 x 16 mm of contact"},
        {"a": "el_wesc", "b": "lid", "method": "snap", "reason": "pushed up into the printed cradle under the lid, a lip snaps under each long edge"},
        {"a": "el_switch", "b": "lid", "method": "snap", "reason": "pushed up into the printed collar under the deck window, two lips snap under its body"}]
    zc = 3.8
    wires = [
        {"id": "w_bat_sw", "from": "el_battery.xt30", "to": "el_switch.in", "awg": 22, "kind": "power", "slack_mm": 8},
        {"id": "w_sw_rx", "from": "el_switch.out", "to": "el_rx.bat", "awg": 22, "kind": "power", "slack_mm": 8},
        {"id": "w_sw_wesc", "from": "el_switch.out", "to": "el_wesc.bat", "awg": 22, "kind": "power", "slack_mm": 8},
        {"id": "w_rx_wesc", "from": "el_rx.wpn", "to": "el_wesc.rx", "awg": 30, "kind": "signal", "slack_mm": 8},
        {"id": "w_rx_ml", "from": "el_rx.m2", "to": "motor_l.terminals", "awg": 28, "kind": "motor", "slack_mm": 8},
        {"id": "w_rx_mr", "from": "el_rx.m1", "to": "motor_r.terminals", "awg": 28, "kind": "motor", "slack_mm": 8},
        {"id": "w_wesc_m", "from": "el_wesc.motor", "to": "weapon_motor_stator.phases", "awg": 24, "kind": "motor",
         "count": 3, "slack_mm": 10, "external": True, "connector": "bullet2",
         "exposed_reason": "the last 8 mm runs in the motor plate's slot from the tub lug to the stator, as on the real robot",
         "via": [[-14.0, -4.0, zc], [LEAD_X, 6.0, 3.0], [LEAD_X, FRONT_BAY + 1.0, LEAD_Z], [-13.0, LEAD_Y, DRUM_Z],
                 [PLATE_X0, LEAD_Y, DRUM_Z]]},
    ]
    return {
        "name": "Grandmaster Smash", "generator": "make_spec.py", "profile": "aws2025", "robot_type": "drum",
        "locomotion": "roller", "can_run_inverted": False,
        "reference_copy": {"robot": "Grandmaster Smash", "source": "AWS wiki photos aws69, aws72, aws73 (reference/)"},
        "proven_design": {"robot": "Grandmaster Smash", "source": "https://aws.fandom.com/wiki/Grandmaster_Smash"},
        "weapon_lock": {"type": "external_pin", "note": "pit pin through ring and motor plate, pulled before a fight"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2, "indicator": "el_rx"},
        "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150},
                   {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150}],
        "reference": [{"image": "reference/grandmaster_smash.aws72.webp", "mask": "reference/grandmaster_smash.aws72_mask.png",
                       "view": "iso", "approximate": True}],
        "modules": [{"id": "weapon_module", "root": "motor_plate", "parts": module}],
        "teardown": [{"parts": module, "dir": [0, 0, 1], "why": "two plate screws free the bench-built weapon module"},
                     {"parts": module[1:], "dir": [0, 1, 0], "why": "motor and rotor leave together once the plate is off"},
                     {"parts": ["lid", "el_wesc"], "dir": [0, 0, 1], "why": "the lid lifts with the weapon ESC snapped under it, on its own wires"},
                     *[{"parts": [f"motor_{n}", f"hub_{n}"], "dir": [0, 0, 1],
                        "why": "hub is pressed on the motor on the bench, the pair drops into the open-topped slot"} for n in "rl"]],
        "parts": parts, "fasteners": fasteners, "connections": conns, "allow_overlap": overlap, "wires": wires}


if __name__ == "__main__":
    (HERE / "spec.json").write_text(json.dumps(build(), indent=1) + "\n")
    print("wrote", HERE / "spec.json")
