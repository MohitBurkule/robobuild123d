"""Mutant: AWS antweight shuffler with a vertical hook disc, rebuilt from the AWS 72 / 74 photos.

`python3 robots/mutant/make_spec.py` writes `spec.json` next to this file, with the hole records measured on the built parts. Units mm.
x = robot's right, y = forward (y 0 is the outer face of the front plates), z = up (z 0 is the camshaft axis).

The proportions come from a camera + box fit of both photos (41 named points, 7.7 px rms, see MEASURED.md).

Shuffle drive, one per pod: N20 -> 28:37 spur gears -> 3 mm camshaft with three eccentric cams 120 deg apart. Every cam
turns inside one foot; a fixed guide rod above the axle runs in the foot's slot, so the foot cannot spin and its sole
walks an ellipse. `gait_check.py` turns the whole coupled linkage through a revolution and measures the clearances.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from robot.specgen import DOWN, UP, buyer, connector, overlapper, recorder, revolute, rounded, screwer, write_spec  # noqa: E402


# ---------------------------------------------------------------- masters: hull (photo fit)
HALF_W = 52.0                 # half width over the side walls
LENGTH = 71.0                 # lid length
TOP, BOTTOM = 22.7, -22.7     # lid top, tub underside
BEND_Z, UNDERCUT = 1.5, 10.4  # front plate: vertical down to BEND_Z, then back by UNDERCUT at the bottom
SLOT = 4.5                    # half width of the weapon slot
SLOT_END = -53.0
WALL = 1.3
LID_T = 1.6
PLATE_T, BEND_R = 0.8, 1.0    # front plate sheet and its inside bend radius
ROUND = 1.1                   # radius in every inside corner of the printed parts
DECK = TOP - LID_T            # top of the tub walls
FLOOR_IN = BOTTOM + WALL
SIDE_IN = HALF_W - WALL
WEB = SLOT + WALL             # pod side of the slot wall

# ---------------------------------------------------------------- shuffle drive
AXLE_Y = -46.0
THROW = 2.0
GUIDE = 17.2                  # guide rod height above the camshaft
FOOT_R = 31.0                 # sole radius
PAD_T = 2.5
FOOT_HALF = 13.0              # half length of a foot
FOOT_W, FOOT_GAP = 6.8, 0.8
FOOT_X0 = 24.4                # inboard face of the first foot
FOOT_WALL = 1.4
PHASES = (-90.0, 30.0, 150.0)
CAM_R = 5.5
RUN = 0.2                     # radial running clearance of printed journals
SHAFT_R, ROD_R = 1.5, 1.0
FLAT = 1.0                    # camshaft flat: distance from the axis
CAP_R, CAP_X = 3.2, (46.9, 53.4)   # outer camshaft bearing: a hex-headed plug pushed in from outside
TONGUE = 3.1                  # half width of the lid tongue that closes the rib slot over the camshaft
RIB = (18.2, 20.2)            # rib that carries the motor face, the inner camshaft bearing and the guide rod
MODULE, Z_PINION, Z_CAM = 0.8, 28, 37
GEAR_X = (20.7, 22.9)
MOTOR_Z = -8.0
MOTOR_Y = AXLE_Y + math.sqrt((MODULE * (Z_PINION + Z_CAM) / 2) ** 2 - MOTOR_Z ** 2)
MOTOR_X = SIDE_IN - 13.9                # N20 origin; can end at +14, gearbox face at -12
TILT = math.degrees(math.asin(THROW / GUIDE))

# ---------------------------------------------------------------- weapon
DISC_Y, DISC_Z = -24.0, 7.6
DISC_R, DISC_T = 27.5, 2.0
BELL_FACE = 1.7
DISC_X = BELL_FACE - DISC_T / 2
TIP_DEG = -17.0
BELL_R = 12.35
BRG = dict(x0=-10.4, w=4.0, r=5.0, bore=1.55)
MOUNT_R, MOUNT_L = (16.5, 18.5), (-8.6, -6.4)     # weapon module plates
MOUNT_Y = (-34.3, -10.0)
TABS = ((-33.0, -27.0), (-19.0, -13.0))           # tabs into the floor and the lid
PIN = (-17.6, TOP + 4.6)      # lock pin through the guard fins (y, z)
TAPS = 7.5                    # radius of the 2004's M3 tap circle
TAP_DEG = (75.0, 195.0, 315.0)

# ---------------------------------------------------------------- lid
WIN_X, WIN_Y = (21.8, 47.6), (-61.8, -30.2)
FIN_H = 20.4
FIN = [(0.0, 1.4), (-3.2, 1.4), (-13.0, FIN_H), (-20.0, FIN_H), (-24.0, 14.8), (-29.0, 9.4), (-35.0, 5.4), (-43.0, 2.2), (SLOT_END, 1.4)]
SCREW_R, HEAD_R, PILOT_R, BOSS_R = 1.0, 1.9, 0.85, 3.0
LID_SCREWS = [(9.4, -6.0), (47.2, -7.0), (47.2, -67.4), (23.0, -66.2)]
PORT = (31.0, -9.6)           # charge lead socket in the right lid
PORT_Z = TOP - 0.8            # centre of the 6 mm tall socket
SWITCH_Y = -63.1

# ---------------------------------------------------------------- rear battery box
BOX_TOP = 17.0
BOX_PLAN = [(-HALF_W, -LENGTH), (-HALF_W, -78.0), (-20.0, -89.0), (31.0, -89.0), (HALF_W, -78.0), (HALF_W, -LENGTH)]
BOX_ROUND = 9.0
BOX_SCREWS = [(44.0, 6.0), (44.0, -15.0)]
BAT = (36.0, 13.0, 20.0)      # x, y, z of the pack as fitted
BAT_X, BAT_Z = 5.0, -3.0
SNUG = 0.2

# ---------------------------------------------------------------- skirts
SKIRT_X = (3.6, HALF_W)
SKIRT_T = 1.2
FLANGE = 9.4                 # plate / skirt tab folded under the floor
SKIRT_TIP_Y = 8.6

BLUE, WHITE, GREEN, GREY, CLEAR = "#1f6fc4", "#f1f1ee", "#35d6a0", "#6f7a76", "#c9d3d6"


# ---------------------------------------------------------------- shape helpers
def r4(v):
    return round(float(v), 4)


def place(shape, at=(0, 0, 0), rot=None):
    d = {"type": "place", "shape": shape, "at": [r4(v) for v in at]}
    if rot is not None:
        d["rot"] = [r4(v) for v in rot]
    return d


def span(x, y, z):
    """Box from three (low, high) ranges."""
    lo, hi = [min(a) for a in (x, y, z)], [max(a) for a in (x, y, z)]
    return place({"type": "box", "size": [r4(b - a) for a, b in zip(lo, hi)]}, [(a + b) / 2 for a, b in zip(lo, hi)])


def prism(points, h):
    return {"type": "prism", "points": [[r4(a), r4(b)] for a, b in points], "height": r4(h)}


def yz(points, x0, x1):
    """(y, z) outline extruded along x."""
    return place(prism(points, x1 - x0), ((x0 + x1) / 2, 0, 0), [90, 0, 90])


def xy(points, z0, z1):
    return place(prism(points, z1 - z0), (0, 0, (z0 + z1) / 2))


def cyl(axis, r, a0, a1, c):
    """Cylinder along x, y or z from a0 to a1; c = the two other coordinates in xyz order."""
    m, shape = (a0 + a1) / 2, {"type": "cylinder", "radius": r4(r), "height": r4(abs(a1 - a0))}
    if axis == "x":
        return place(shape, (m, c[0], c[1]), [0, 90, 0])
    if axis == "y":
        return place(shape, (c[0], m, c[1]), [90, 0, 0])
    return place(shape, (c[0], c[1], m))


def union(*items):
    return {"type": "union", "items": list(items)}


def cut(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


def common(*items):
    return {"type": "intersect", "items": list(items)}


def mirror(shape):
    return {"type": "mirror", "shape": shape, "axis": "x"}


def both(*shapes):
    return [s for q in shapes for s in (q, mirror(q))]


def polar(r, deg, c=(0.0, 0.0)):
    return (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))


# ---------------------------------------------------------------- tub
def side_profile(front=PLATE_T, top=DECK, bottom=BOTTOM):
    """Side view of the tub behind a front skin of thickness `front`."""
    run = UNDERCUT / (BEND_Z - BOTTOM)
    off = front * math.hypot(1, run)
    return [(-LENGTH, bottom), (-off - run * (BEND_Z - bottom), bottom), (-front, BEND_Z + (off - front) / run),
            (-front, top), (-LENGTH, top)]


def cut_corners(pts, r):
    """Chamfer the front corners (1..3) just enough to clear a bend of inside radius r."""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:4], pts[2:]):
        ua, uc = [((q[0] - b[0]) / math.dist(q, b), (q[1] - b[1]) / math.dist(q, b)) for q in (a, c)]
        turn = math.pi - math.acos(max(-1.0, min(1.0, ua[0] * uc[0] + ua[1] * uc[1])))
        t = r * math.tan(turn / 2)
        out += [(b[0] + t * u[0], b[1] + t * u[1]) for u in (ua, uc)]
    return out + [pts[4]]


BIG = 200.0
FOOT_REACH = FOOT_HALF + 6.6  # half length of the floor window: sole swing at floor level


def board_seats():
    """The two boards' own space, cut again after rounding."""
    rx, esc = -LENGTH + WALL + TAPE, SLOT_END - WALL - TAPE
    return [span((-16.1, 16.1), (rx - 0.1, rx + RX_T + 0.1), (RX_Z - 9.6, RX_Z + 9.6)),
            span((-6.1, 6.1), (esc - WESC_T - 0.1, esc + 0.09), (WESC_Z - 11.6, WESC_Z + 9.6))]


def camshaft_way():
    return both(cyl("x", SHAFT_R + RUN, RIB[0] - 1, RIB[1] + 1, (AXLE_Y, 0)), cyl("x", CAP_R, RIB[1] + 1, HALF_W + 1, (AXLE_Y, 0)),
                span((RIB[0] - 1, SIDE_IN), (AXLE_Y - SHAFT_R - RUN, AXLE_Y + SHAFT_R + RUN), (0, BIG)))


def tub():
    prof = cut_corners(side_profile(), BEND_R)
    outer = yz(prof, -HALF_W, HALF_W)
    inside = (FLOOR_IN, BIG)
    hollow = [
        span((-SLOT, SLOT), (SLOT_END, BIG), (FLOOR_IN, BIG)),
        *both(span((WEB, SIDE_IN), (-LENGTH + WALL, BIG), inside)),
        span((-SIDE_IN, SIDE_IN), (-LENGTH + WALL, SLOT_END - WALL), inside),
    ]
    boss_z = (DECK - 9.0, DECK)
    front_boss = (DECK - 10.0, DECK - PLATE_T)
    adds = []
    for x, y in LID_SCREWS:
        z = front_boss if y > -20 else boss_z
        # square bosses, each grown into the nearest walls
        bx = (WEB - 0.1, x + BOSS_R) if x < 20 else (x - BOSS_R, SIDE_IN + 0.1) if x > 40 else (RIB[1] - 0.1, x + BOSS_R)
        by = (y - BOSS_R, y + BOSS_R) if y > -20 else (-LENGTH + WALL - 0.1, y + BOSS_R)
        adds += both(span(bx, by, z))
    for x, z in BOX_SCREWS:
        adds += both(cyl("y", BOSS_R, -LENGTH + WALL - 0.1, -LENGTH + 6.6, (x, z)))
    # skirt / plate screw bosses on the floor
    for x in SKIRT_SCREWS_X:
        adds += both(cyl("z", BOSS_R - 0.4, FLOOR_IN - 0.1, BOTTOM + 7.0, (x, SKIRT_SCREW_Y)))
    # drive ribs: inner camshaft bearing and guide rod seat; they stop where the weapon module's plate starts
    adds += both(span(RIB, (-LENGTH + WALL - 0.1, MOUNT_Y[0] - ROUND - 0.3), (FLOOR_IN - 0.1, DECK)),
                 cyl("x", CAP_R + 2.0, 48.2, SIDE_IN + 0.1, (AXLE_Y, 0)),
                 # gearmotor cradle: two saddles off the floor, open at the top
                 *[span((x, x + 1.8), (MOTOR_Y - 5 - SNUG - 1.2, MOTOR_Y + 5 + SNUG + 1.2), (FLOOR_IN - 0.1, MOTOR_Z + 3.0)) for x in (26.6, 43.0)],
                 # stop in front of the gearbox face, under the output shaft
                 span((MOTOR_X - 13.1, MOTOR_X - 12.0 - SNUG), (MOTOR_Y - 5, MOTOR_Y + 5), (FLOOR_IN - 0.1, MOTOR_Z - SHAFT_R - 0.8)))
    # rear centre bay: receiver on the rear wall, weapon ESC on the slot's end wall, both between printed fingers
    rear, front = -LENGTH + WALL, SLOT_END - WALL
    for sx in (-1, 1):
        # each side is one block: a sill the board stands on, a post at its end, a finger behind it
        block = (rear + FREE, rear + TAPE + RX_T + SNUG + 1.4)
        adds += [span((sx * 7.5, sx * (RIB[0] + 0.1)), block, (FLOOR_IN - 0.1, FLOOR_IN + LIFT - 0.1)),
                 span((sx * (16 + SNUG), sx * (RIB[0] + 0.1)), block, (FLOOR_IN - 0.1, FLOOR_IN + 8.0 + LIFT)),
                 span((sx * 7.5, sx * 10.5), (rear + TAPE + RX_T + SNUG, block[1]), (FLOOR_IN - 0.1, FLOOR_IN + 9.0 + LIFT))]
        # pads on the walls behind both boards
        adds += [span((sx * 8.5, sx * 12.5), (rear - 0.1, rear + TAPE - SNUG), (RX_Z - 3, RX_Z + 3)),
                 span((sx * 0.8, sx * 3.6), (front + 0.1, front - TAPE + SNUG), (WESC_Z - 3, WESC_Z + 3))]
        block = (front - FREE, front - TAPE - WESC_T - SNUG - 1.4)
        adds += [span((sx * 1.7, sx * (7.4 + SNUG)), block, (FLOOR_IN - 0.1, FLOOR_IN + WESC_FOOT - 0.1)),
                 span((sx * (6 + SNUG), sx * (7.4 + SNUG)), block, (FLOOR_IN - 0.1, FLOOR_IN + WESC_FOOT + 7.0)),
                 span((sx * 1.7, sx * 4.7), (front - TAPE - WESC_T - SNUG, block[1]), (FLOOR_IN - 0.1, FLOOR_IN + WESC_FOOT + 7.0))]
    cuts = [
        # windows for the feet in the floor
        *both(span((FOOT_X0 - 1.2, FOOT_X0 + 3 * FOOT_W + 2 * FOOT_GAP + 1.0), (AXLE_Y - FOOT_REACH, AXLE_Y + FOOT_REACH), (BOTTOM - 1, FLOOR_IN + 0.01))),
        # camshaft, guide rod
        # the camshaft drops in from above (open slot in the rib, notch in the boss); the plug closes the outer end
        *camshaft_way(),
        *both(
              span((RIB[0] - 1, RIB[1] + 1), (AXLE_Y - TONGUE - 0.1, AXLE_Y + TONGUE + 0.1), (4.0, BIG)),
              span((RIB[0] - 1, RIB[1] + 1), (AXLE_Y - TONGUE - ROUND - 0.1, AXLE_Y + TONGUE + ROUND + 0.1), (DECK - ROUND - 0.1, BIG)),
              cyl("x", ROD_R, RIB[1] + 1, HALF_W + 1, (AXLE_Y, GUIDE)),
              span((26.5, 44.9), (MOTOR_Y - 5 - SNUG, MOTOR_Y + 5 + SNUG), (MOTOR_Z - 6 - SNUG, MOTOR_Z + 8)),
              *[cyl("x", ROUND, 26.5, 44.9, (MOTOR_Y + k * (5 + SNUG - 0.6), MOTOR_Z - 6 - SNUG + 0.6)) for k in (-1, 1)]),
        # the weapon module (disc, motor, bearing, both plates) drops in from above
        span((SLOT - 0.1, WEB + 0.1), (DISC_Y - BELL_R - 1.3, DISC_Y + BELL_R + 1.3), (DISC_Z, BIG)),
        cyl("x", BELL_R + 1.3, SLOT - 0.1, WEB + 0.1, (DISC_Y, DISC_Z)),
        span((-WEB - 0.1, -SLOT + 0.1), (DISC_Y - 8.6, DISC_Y + 8.6), (DISC_Z, BIG)),
        cyl("x", 8.6, -WEB - 0.1, -SLOT + 0.1, (DISC_Y, DISC_Z)),
        *tab_slots(BOTTOM - 1, FLOOR_IN + 0.01),
        # plate flange recess
        *both(yz([(-FLANGE - ROUND - 0.7, DECK - PLATE_T), (BIG, DECK - PLATE_T), (BIG, BIG), (-FLANGE - ROUND - 0.7 - 6 * PLATE_T, DECK + PLATE_T / 2)], WEB - WALL - 0.1, HALF_W + 1)),
        yz([(-PLATE_T, DECK - 2.2 * PLATE_T), (0, DECK - 2.2 * PLATE_T), (0, BIG), (-2.2 * PLATE_T, DECK - PLATE_T)], -HALF_W - 1, HALF_W + 1),
        # battery lead through the rear wall, looms through the ribs
        cyl("y", 3.0, -LENGTH - 1, -LENGTH + WALL + 1, (BAT_X, 13.6)),
        *both(cyl("x", 2.2, RIB[0] - 1, RIB[1] + 1, (LOOM_Y, LOOM_Z))),
    ]
    for x, y in LID_SCREWS:
        cuts += both(cyl("z", PILOT_R, DECK - 8.0, BIG / 4, (x, y)))
    for x, z in BOX_SCREWS:
        cuts += both(cyl("y", PILOT_R, -LENGTH - 0.1, -LENGTH + 6.8, (x, z)))
    for x in SKIRT_SCREWS_X:
        cuts += both(cyl("z", PILOT_R, BOTTOM - 0.1, BOTTOM + 6.2, (x, SKIRT_SCREW_Y)))
    return cut(union(cut(outer, *hollow), common(union(*adds), yz(prof, -HALF_W, HALF_W))), *cuts)


RX_T, WESC_T = 2.5, 4.0       # board thicknesses
WESC_FOOT = 6.0               # weapon ESC stands this high: its phase leads leave at the bottom
LIFT, FREE = 1.4, 2.4         # receiver off the floor fillet; posts stand this far off the walls
TAPE = 1.4                    # pads between a board and its wall
RX_Z, WESC_Z = FLOOR_IN + LIFT + 9.5, FLOOR_IN + WESC_FOOT + 11.5
LOOM_Y, LOOM_Z = -66.3, -4.0  # drive motor leads through the ribs, behind the feet


def tab_slots(z0, z1):
    """Slots with full-round ends just past the tab's square corners."""
    c, out = 0.1, []
    for x0, x1 in (MOUNT_R, MOUNT_L):
        r = (x1 - x0) / 2 + c
        for y0, y1 in TABS:
            out += [span((x0 - c, x1 + c), (y0 - c, y1 + c), (z0, z1)), *[cyl("z", r, z0, z1, ((x0 + x1) / 2, y)) for y in (y0 - c, y1 + c)]]
    return out


def tab_relief():
    """Round notches beside each tab root: the plate edge seats flat on the floor and under the lid."""
    return [cyl("x", ROUND, -30, 30, (y, z)) for t in TABS for y in (t[0] - 0.8 * ROUND, t[1] + 0.8 * ROUND) for z in (FLOOR_IN + 0.05, DECK - 0.05)]


def mount_plate(x, y, *extra):
    """Weapon module plate: stands in floor and lid slots, printed flat so the hit load runs in the layers."""
    nose = yz([(y[1] + 1, FLOOR_IN - 1), (y[1] + 1, FLOOR_IN + 6), (y[1], FLOOR_IN + 6), (y[1] - 2.0, FLOOR_IN), (y[1] - 2.0, FLOOR_IN - 1)], x[0] - 1, x[1] + 1)   # clears the undercut front plate
    return union(cut(span(x, y, (FLOOR_IN + 0.05, DECK - 0.05)), nose), *[span(x, t, (BOTTOM + 0.05, TOP - 0.05)) for t in TABS], *extra)


def mount_right():
    csk = [place({"type": "revolve", "profile": [[0, 0], [2.6, 0], [1.4, -1.35], [1.4, -9], [0, -9]]},
                 (MOUNT_R[1], *polar(TAPS, a, (DISC_Y, DISC_Z))), [0, 90, 0]) for a in STATOR_DEG]
    # way out for the phase leads, just under the forward motor screw
    lead = [polar(8.4, -22, (DISC_Y, DISC_Z)), (MOUNT_Y[1] + 1, DISC_Z - 4.4)]
    exit_ = yz([(lead[0][0], lead[0][1] - 1.2), (lead[1][0], lead[1][1] - 1.2), (lead[1][0], lead[1][1] + 1.2), (lead[0][0], lead[0][1] + 1.2)], 0, 30)
    return cut(mount_plate(MOUNT_R, MOUNT_Y), *csk, *tab_relief(), exit_, cyl("x", 1.2, 0, 30, lead[0]), cyl("x", 3.6, 0, 30, (DISC_Y, DISC_Z)),
               # open slot: the plate drops in over the gearmotor's shaft
               cyl("x", SHAFT_R + 0.5, 0, 30, (MOTOR_Y, MOTOR_Z)),
               span((0, 30), (MOTOR_Y - SHAFT_R - 0.5, MOTOR_Y + SHAFT_R + 0.5), (-BIG, MOTOR_Z)))


def bearing_seat():
    return cyl("x", BRG["r"], BRG["x0"], 0, (DISC_Y, DISC_Z))


def mount_left():
    hub = cyl("x", BRG["r"] + 2.0, BRG["x0"] - 0.8, MOUNT_L[1], (DISC_Y, DISC_Z))
    return cut(mount_plate(MOUNT_L, MOUNT_Y, hub), *tab_relief(), bearing_seat(),
               cyl("x", 3.4, -30, 0, (DISC_Y, DISC_Z)), span((-30, 0), (-29.5, -16.5), (-19.0, -3.0)))


SKIRT_SCREWS_X = (12.5, 36.0)
SKIRT_SCREW_Y = -17.0
STATOR_DEG = (135.0, 15.0, 255.0)  # the stator ring's M2.5 taps, seen from the rib


# ---------------------------------------------------------------- lid
def port_seat():
    return span((PORT[0] - 2.25 - 0.1, PORT[0] + 2.25 + 0.1), (PORT[1] - 2.9 - 0.1, PORT[1] + 2.9 + 0.1), (PORT_Z - 3.0, TOP + 1))


def switch_seat():
    """Pocket for the slide switch, open below, with round reliefs in its corners."""
    hx, hy, k = 5.9 + SNUG, 1.9 + SNUG, 0.6
    reliefs = [cyl("z", ROUND, 0, DECK, (a * (hx - k), SWITCH_Y + b * (hy - k))) for a in (-1, 1) for b in (-1, 1)]
    reliefs += [cyl("x", ROUND, -hx, hx, (SWITCH_Y + b * (hy - k), DECK - k)) for b in (-1, 1)]
    reliefs += [cyl("y", ROUND, SWITCH_Y - hy, SWITCH_Y + hy, (a * (hx - k), DECK - k)) for a in (-1, 1)]
    return union(span((-hx, hx), (SWITCH_Y - hy, SWITCH_Y + hy), (0, DECK)), *reliefs)


def lid():
    plate = span((-HALF_W, HALF_W), (-LENGTH, 0), (DECK, TOP))
    fin = yz([(y, TOP + h) for y, h in FIN] + [(SLOT_END, DECK + 0.1), (FIN[0][0], DECK + 0.1)], SLOT, WEB)
    bridge = span((-WEB, WEB), (SLOT_END - WALL, SLOT_END), (DECK + 0.1, TOP + FIN[-1][1]))   # joins the fins behind the slot
    # legs that hold the two boards down, sleeve round the charge socket
    rear, front = -LENGTH + WALL, SLOT_END - WALL
    legs = [span((sx * 12.5, sx * 14.5), (rear + TAPE, rear + TAPE + RX_T), (RX_Z + 9.5 + 0.1, DECK + 0.1)) for sx in (-1, 1)]
    legs += [span((sx * 4.0, sx * 5.8), (front - TAPE - 1.5, front - TAPE), (WESC_Z + 9.5 + 0.1, DECK + 0.1)) for sx in (-1, 1)]
    sleeve = span((PORT[0] - 3.4, PORT[0] + 3.4), (PORT[1] - 3.65, PORT[1] + 3.65), (PORT_Z - 4.2, DECK + 0.1))
    # switch cradle: the switch clips in from below
    cradle = span((-7.6, 7.6), (rear + FREE, SWITCH_Y + 3.4), (DECK - 4.6, DECK + 0.1))
    # tongues over the camshaft and guide rod, fingers on the gearmotors, screens between foot window and motor
    legs += both(cut(union(span(RIB, (AXLE_Y - TONGUE, AXLE_Y + TONGUE), (4.0 + ROUND, DECK + 0.1))), span((0, 60), (AXLE_Y - ROD_R - 0.05, AXLE_Y + ROD_R + 0.05), (0, GUIDE + ROD_R + 0.1))),
                 span((30.0, 33.0), (MOTOR_Y - 3, MOTOR_Y + 3), (MOTOR_Z + 6.1, DECK + 0.1)),
                 span((23.4, 47.0), (WIN_Y[1] + 1.5, WIN_Y[1] + 2.5), (-16.0, DECK + 0.1)))
    cuts = [switch_seat(),
            span((-SLOT, SLOT), (SLOT_END, 1), (DECK - 1, TOP + 1)),
            *both(span(WIN_X, WIN_Y, (DECK - 1, TOP + 1))),
            cyl("x", 1.5 + 0.15, -WEB - 1, WEB + 1, PIN),
            port_seat(),
            span((PORT[0] - 1.2, PORT[0] + 1.2), (PORT[1] - 2.2, PORT[1] + 2.2), (0, TOP)), *tab_slots(DECK - 1, TOP + 1),
            span((-4.0, 4.0), (SWITCH_Y - 1.4, SWITCH_Y + 1.4), (DECK - 1, TOP + 1))]
    for x, y in LID_SCREWS:
        cuts += both(cyl("z", SCREW_R + 0.2, DECK - 1, TOP + 1, (x, y)))
    return cut(union(plate, *both(fin), *legs, sleeve, cradle, bridge), *cuts)


# ---------------------------------------------------------------- front plates and skirts
def plate_right():
    """One bent sheet: flange under the lid, vertical face, undercut face, flange under the floor."""
    out = side_profile(0.0, DECK, BOTTOM - PLATE_T)
    inn = side_profile(PLATE_T, DECK - PLATE_T, BOTTOM)
    top_y, bot_y = -FLANGE, SKIRT_SCREW_Y - 4.0
    pts = lambda f, z0, z1: [[r4(a), r4(b)] for a, b in ((top_y, z1), f[3], f[2], f[1], (bot_y, z0))]
    holes = [[x, y, DECK, SCREW_R + 0.2] for x, y in LID_SCREWS if y > -20]
    holes += [[x, SKIRT_SCREW_Y, BOTTOM, SCREW_R + 0.2] for x in SKIRT_SCREWS_X]
    return {"type": "model", "file": "sheet.py", "params": {
        "outer": pts(out, BOTTOM - PLATE_T, DECK), "inner": pts(inn, BOTTOM, DECK - PLATE_T), "radius": BEND_R, "thickness": PLATE_T,
        "x0": SLOT + 0.4, "x1": HALF_W, "holes": holes,
        "notches": [[PORT[0] - 3.5 - ROUND, PORT[0] + 3.5 + ROUND, -FLANGE - 1.0, PORT[1] + 3.75 + ROUND, DECK]]}}   # round the charge socket


FOOT_LOW = -FOOT_R - THROW
GROUND = FOOT_LOW


def skirt_right():
    """Ribbed flap: tab under the plate flange, then a curved run down to the floor."""
    z0 = BOTTOM - PLATE_T
    y0, y1 = SKIRT_SCREW_Y - 4.0, SKIRT_TIP_Y
    zt = GROUND + 0.3
    ys = -UNDERCUT - 1.0
    n = 7
    top = []
    for i in range(n + 1):
        t = i / n
        y = ys + (y1 - ys) * t
        z = z0 - (z0 - zt - 1.0) * (1.25 * t - 0.25 * t ** 2) 
        top.append((y, z))
    pts = [(y0, z0)] + top + [(y1, zt)] + [(y - 0.5, max(z - SKIRT_T, zt)) for y, z in reversed(top[1:-1])] + [(ys - 0.4, z0 - SKIRT_T), (y0, z0 - SKIRT_T)]
    s = yz(pts, *SKIRT_X)
    return cut(s, *[cyl("z", SCREW_R + 0.2, z0 - 3, z0 + 1, (x, SKIRT_SCREW_Y)) for x in SKIRT_SCREWS_X])


# ---------------------------------------------------------------- name label on the left plate
LABEL_SIZE = (37.8, 12.9)
LABEL_IN, LABEL_DOWN = 3.1, 2.4        # from the plate's slot side and top edge (photo aws74, plate corners as scale)
NAME_IN, NAME_DOWN = 20.8, 7.6         # centre of the lettering, from the same two edges
LABEL_T = 0.1
NAME, NAME_H = "MUTANT", 7.5


def name_label():
    """Printed strip on the left front plate: white film and black letters side by side in one layer."""
    w, h = LABEL_SIZE
    shift = [r4(LABEL_IN + w / 2 - NAME_IN), r4(NAME_DOWN - LABEL_DOWN - h / 2)]
    base = {"at": [r4(-SLOT - 0.4 - NAME_IN), 0, r4(DECK - NAME_DOWN)], "thickness": LABEL_T, "text": NAME, "height": NAME_H}
    film = lambda pid, color, label, solids, why, **more: {
        "id": pid, "kind": "other", "material": "tape", "process": "laser", "shape": {"type": "model", "file": "nameplate.py", "params": {**base, **more}},
        "at": [0, 0, 0], "retained": "adhesive", "color": color, "label": label, "solids": solids, "solids_reason": why}
    return [film("label", WHITE, "white name strip", 1 + NAME.count("A"), "the strip and the white inside each A", size=[w, h], shift=shift),
            film("label_name", "#15181a", f"{NAME} in black print", len(NAME), "separate printed letters in the strip")]


# ---------------------------------------------------------------- side fins (stop it resting on its side)
def fin_shape(y, sx):
    x = HALF_W - 0.3
    pts = [(x, 9.5), (x, -5.0), (HALF_W + 16.0, -0.5), (HALF_W + 16.0, 1.5)]
    p = place(prism(pts, 1.8), (0, y, 0), [90, 0, 0])
    return p if sx > 0 else mirror(p)


# ---------------------------------------------------------------- battery box
def inset(plan, d):
    """Plan of the box cavity: same corners pulled in by the wall."""
    return [(-HALF_W + d, -LENGTH + 1), (-HALF_W + d, -78.0 + d * 0.7), (-20.0 + d * 0.2, -89.0 + d), (31.0 - d * 0.35, -89.0 + d),
            (HALF_W - d, -78.0 + d * 0.7), (HALF_W - d, -LENGTH + 1)]


def box_side(d):
    y1, z0, z1, r = -89.0 + d, BOTTOM + d, BOX_TOP - d, BOX_ROUND - d
    arc = [polar(r, a, (y1 + r, z1 - r)) for a in range(180, 89, -15)]
    return [(-LENGTH + (1 if d else 0), z0), (y1, z0)] + arc + [(-LENGTH + (1 if d else 0), z1)]


def battery_box():
    hull = common(xy(BOX_PLAN, BOTTOM, BOX_TOP), yz(box_side(0), -HALF_W, HALF_W))
    cavity = common(xy(inset(BOX_PLAN, WALL), BOTTOM + WALL, BOX_TOP - WALL), yz(box_side(WALL), -HALF_W, HALF_W))
    bx, by, bz = BAT
    ribs = []
    ycell = (-BIG / 2, -LENGTH - SNUG)
    for s in (-1, 1):
        x = BAT_X + s * (bx / 2 + SNUG)
        ribs.append(span((x, x + s * 1.4), ycell, (BAT_Z - 6, BAT_Z + 6)))
        z = BAT_Z + s * (bz / 2 + SNUG)
        for xx in (BAT_X - 11, BAT_X + 11):
            ribs.append(span((xx - 1.5, xx + 1.5), ycell, (z, z + s * 1.4)))
    ribs += [span((x - 0.7, x + 0.7), (-BIG / 2, -LENGTH - by - 2 * SNUG), (BAT_Z - 9.5, BAT_Z + 9.5)) for x in (BAT_X - 11, BAT_X + 11)]
    tubes = []
    cuts = []
    for x, z in BOX_SCREWS:
        tubes += both(cyl("y", BOSS_R + 0.6 + WALL, -BIG / 2, -LENGTH, (x, z)))
        cuts += both(cyl("y", SCREW_R + 0.2, -BIG / 2, -LENGTH + 1, (x, z)), cyl("y", BOSS_R + 0.6, -BIG / 2, BOX_HEAD_Y, (x, z)))
    return cut(union(cut(hull, cavity), common(union(*ribs, *tubes), hull)), *cuts)


BOX_HEAD_Y = -LENGTH - 4.0


# ---------------------------------------------------------------- drive parts
def gear(z, w, bore, phase=0.0, web=None):
    """Spur gear, axis z: tooth flanks as straight-sided trapezoids at the pitch thickness less 0.12 mm backlash."""
    rp, ra, rf = MODULE * z / 2, MODULE * (z / 2 + 0.9), MODULE * (z / 2 - 1.2)
    pts = []
    for k in range(z):
        c = 360.0 / z * k + phase
        for r, half in ((rf, 0.36), (rp, 0.22), (ra, 0.11), (ra, -0.11), (rp, -0.22), (rf, -0.36)):
            pts.append(polar(r, c - half * 360.0 / z))
    cuts = [bore]
    if web:
        cuts += [cyl("z", web[2], -BIG / 4, BIG / 4, polar(web[1], 360 / web[0] * i + 30)) for i in range(web[0])]
    return cut(prism(pts, w), *cuts)


def d_bore(r, flat):
    return cut({"type": "cylinder", "radius": r, "height": 60.0}, span((flat, BIG), (-BIG, BIG), (-BIG, BIG)))


def cam_shape():
    """Eccentric, axis z, origin on the camshaft, lobe along +x."""
    c = {"type": "cylinder", "radius": CAM_R, "height": FOOT_W}
    return cut(place(c, (THROW, 0, 0)), d_bore(SHAFT_R, FLAT))


def foot_arc(r, half, n=12):
    a = math.degrees(math.asin(half / r))
    return [polar(r, 90 - a + 2 * a * i / n) for i in range(n + 1)]


def foot_shape():
    """Foot profile in (y, z) about the cam centre, extruded along x and centred."""
    r = FOOT_R - PAD_T
    top = foot_arc(r, FOOT_HALF)
    prof = top + [(-a, -b) for a, b in top]
    h, w = FOOT_HALF - FOOT_WALL, FOOT_WALL / 2
    ring = CAM_R + RUN + FOOT_WALL
    edge = r - FOOT_WALL - 3.0
    slot = 1.0 + 0.2
    lo = [(w, -ring), (h, -ring + 6), (h, -edge), (w, -edge - 2.2)]
    up = [(slot + FOOT_WALL, ring + 0.6), (h, ring - 5), (h, edge), (slot + FOOT_WALL, edge + 1.8)]
    X = (-BIG / 4, BIG / 4)
    windows = [yz(p, *X) for p in (lo, up)] + [yz([(-a, b) for a, b in p], *X) for p in (lo, up)]
    return cut(yz(prof, -FOOT_W / 2, FOOT_W / 2), cyl("x", CAM_R + RUN, *X, (0, 0)),
               span(X, (-slot, slot), (GUIDE - THROW - 1.6, r - 4.0)), *windows)


def pad_shape(s):
    arc = foot_arc(FOOT_R, FOOT_HALF)
    inner = foot_arc(FOOT_R - PAD_T, FOOT_HALF)
    return yz([(s * a, s * b) for a, b in arc + inner[::-1]], -FOOT_W / 2, FOOT_W / 2)


def foot_pose(phase):
    """Cam centre (y, z) and foot tilt about x for a cam phase, with the slot held by the guide rod."""
    dy, dz = THROW * math.cos(math.radians(phase)), THROW * math.sin(math.radians(phase))
    return (AXLE_Y + dy, dz), math.degrees(math.atan2(dy, GUIDE - dz))


# ---------------------------------------------------------------- weapon
def disc_shape():
    """Laser-cut two-hook disc in world (y, z) about the axis; mapped to local x = -z, y = y (part rot 0, 90, 0)."""
    pts = []
    for k in range(2):
        tip = TIP_DEG + 180 * k
        n = 28
        for i in range(n + 1):
            t = i / n
            pts.append(polar(16.5 + (DISC_R - 16.5) * t ** 0.4, tip - 146 + 146 * t))
        pts += [polar(17.5, tip + 1.0), polar(17.0, tip + 12.0)]
    holes = [cyl("z", 1.55, -9, 9, (0, 0))]
    holes += [cyl("z", 1.6, -9, 9, polar(TAPS, a)) for a in TAP_DEG]
    lock = (PIN[0] - DISC_Y, PIN[1] - DISC_Z)
    a0 = math.degrees(math.atan2(lock[1], lock[0]))
    holes += [cyl("z", 1.65, -9, 9, polar(math.hypot(*lock), a0 + 180 * k)) for k in range(2)]
    for k in range(2):  # lightening slots behind each hook
        for a, r, q in ((TIP_DEG - 42, 18.6, 3.6), (TIP_DEG - 70, 17.4, 2.8), (TIP_DEG + 4.5, 20.6, 3.4), (TIP_DEG + 32.0, 18.0, 2.0)):
            holes.append(cyl("z", q, -9, 9, polar(r, a + 180 * k)))   # the last two: the hook's gullet, the heel's root radius
    flat = cut(prism(pts, DISC_T), *holes)
    return place(flat, rot=[0, 0, 90])


# ---------------------------------------------------------------- spec
cots = buyer("at", "rot", at_as=list, rot_as=list)
rotor = buyer("at", "rot", order="id kind catalog parent rotates_with at rot *", at_as=list, rot_as=list, parent="weapon", rotates_with="weapon", role="rotor")


def printed(pid, shape, up, color=BLUE, mat="nylon", kind="structure", keep=(), within=None, **kw):
    """`keep`: seats cut again after the corners are rounded."""
    if kind == "structure":
        shape = {"type": "model", "file": "rounded.py", "params": {"shape": shape, "radius": ROUND, "keep": list(keep), "chains": pid == "lid", "balls": pid == "tub", "within": within}}
    return {"id": pid, "kind": kind, "material": mat, "process": "fdm", "shape": shape, "at": [0, 0, 0],
            "print_orientation": up, "color": color, **kw}


def drive(side):
    s = 1 if side == "r" else -1
    flip = (lambda q: q) if s > 0 else mirror
    shaft_x = (RIB[0] - 1.6, HALF_W - 1.9)
    spin = lambda pid, y, z: {"joint": revolute([0, y, z], pivot_as=list),
                              "rotates_with": pid}
    cs, rides = f"camshaft_{side}", {"parent": f"camshaft_{side}", "rotates_with": f"camshaft_{side}"}
    shaft = cut({"type": "cylinder", "radius": SHAFT_R, "height": r4(shaft_x[1] - shaft_x[0])},
                span((FLAT, 5), (-5, 5), (-(shaft_x[1] - shaft_x[0]) / 2 + 3.7, BIG)))
    # local z -> +-x; local x -> world -z (R side) so a cam phase of -90 (down) is no extra turn
    parts = [{"id": cs, "kind": "shaft", "material": "steel", "process": "turned", "secondary_ops": ["flat"], "shape": flip(place(shaft, rot=[0, 90, 0])),
              "at": [s * sum(shaft_x) / 2, AXLE_Y, 0], "color": "#8a8f94", **spin(cs, 0, 0)}]
    parts[0]["joint"]["pivot"] = [0, AXLE_Y, 0]
    ax = sum(shaft_x) / 2
    for i, ph in enumerate(PHASES):
        x = FOOT_X0 + FOOT_W / 2 + i * (FOOT_W + FOOT_GAP)
        turn = ph + 90.0
        cam = cam_shape()
        # keep the D flat aligned on the shaft: build the lobe at the phase, the bore unturned
        lobe = place({"type": "cylinder", "radius": CAM_R, "height": FOOT_W}, (*polar(THROW, turn), 0))
        cam = cut(lobe, d_bore(SHAFT_R, FLAT))
        parts.append({"id": f"cam_{side}{i}", "kind": "other", "material": "nylon", "process": "fdm", "print_orientation": "+x" if s > 0 else "-x",
                      "shape": flip(place(cam, rot=[0, 90, 0])), "at": [s * (x - ax), 0, 0], "color": "#2b2f33", **rides})
        (cy, cz), tilt = foot_pose(ph)
        parts.append({"id": f"foot_{side}{i}", "kind": "other", "material": "petg", "process": "fdm", "print_orientation": "+x",
                      "shape": foot_shape(), "at": [r4(s * x), r4(cy), r4(cz)], "rot": [r4(tilt), 0, 0], "color": WHITE,
                      "joint": revolute([0, AXLE_Y, GUIDE], low=r4(-TILT - tilt), high=r4(TILT - tilt), pivot_as=list)})
        for n, q in (("top", 1), ("sole", -1)):
            parts.append({"id": f"pad_{side}{i}_{n}", "kind": "other", "material": "tpu", "process": "fdm", "print_orientation": "+x",
                          "shape": pad_shape(q), "parent": f"foot_{side}{i}", "at": [0, 0, 0], "color": GREEN})
    gx = sum(GEAR_X) / 2
    w = GEAR_X[1] - GEAR_X[0]
    mesh = math.degrees(math.atan2(MOTOR_Z, MOTOR_Y - AXLE_Y))     # direction camshaft -> pinion in (y, z)
    # gears are drawn in world (y, z): prism (a, b) -> (y, z) by rot [90, 0, 90]
    lay_yz = lambda q: place(q, rot=[90, 0, 90])
    dcut = place(d_bore(SHAFT_R, FLAT), rot=[0, 0, -90])
    parts.append({"id": f"gear_{side}", "kind": "other", "material": "nylon", "process": "fdm", "print_orientation": "+x" if s > 0 else "-x",
                  "shape": flip(lay_yz(gear(Z_CAM, w, dcut, mesh, (5, 8.6, 3.6)))), "at": [s * (gx - ax), 0, 0], "color": "#b3262a", **rides})
    parts.append(cots(f"drive_{side}", "motor", "pololu_hpcb6v_30to1", [s * MOTOR_X, r4(MOTOR_Y), MOTOR_Z],
                      [90, 0, 180] if s > 0 else [-90, 0, 0]))
    pg = f"pinion_{side}"
    parts.append({"id": pg, "kind": "other", "material": "nylon", "process": "fdm", "print_orientation": "+x" if s > 0 else "-x",
                  "shape": flip(lay_yz(gear(Z_PINION, w, d_bore(SHAFT_R, FLAT), mesh + 180 + 180 / Z_PINION))),
                  "at": [s * gx, r4(MOTOR_Y), MOTOR_Z], "color": "#1b1d1f", **spin(pg, MOTOR_Y, MOTOR_Z)})
    parts[-1]["joint"]["pivot"] = [0, r4(MOTOR_Y), MOTOR_Z]
    parts.append({"id": f"guide_{side}", "kind": "pin", "material": "steel", "process": "bought", "stock": "2 mm steel rod",
                  "shape": place({"type": "cylinder", "radius": ROD_R, "height": r4(HALF_W + 1.5 - RIB[0])}, rot=[0, 90, 0]),
                  "at": [s * (HALF_W + 1.5 + RIB[0]) / 2, AXLE_Y, GUIDE], "color": "#2a2c2e"})
    hexhead = place(prism([polar(3.6, 60 * i) for i in range(6)], CAP_X[1] - HALF_W), (0, 0, (CAP_X[1] + HALF_W) / 2))
    plug = cut(union(place({"type": "cylinder", "radius": CAP_R, "height": r4(HALF_W - CAP_X[0] + 0.1)}, (0, 0, (HALF_W + 0.1 + CAP_X[0]) / 2)), hexhead),
               place({"type": "cylinder", "radius": SHAFT_R + RUN, "height": 10.0}, (0, 0, shaft_x[1] + 0.2 - 5.0)))
    parts.append({"id": f"axle_plug_{side}", "kind": "other", "material": "nylon", "process": "fdm", "print_orientation": "-x" if s > 0 else "+x",
                  "shape": flip(place(plug, rot=[0, 90, 0])), "at": [0, AXLE_Y, 0], "color": "#2fae6b"})
    return parts


def build():
    parts = [printed("tub", tub(), "+z", keep=[*camshaft_way(), *board_seats()], within=yz(cut_corners(side_profile(), BEND_R), -HALF_W, HALF_W)), printed("lid", lid(), "+z", color="#2a80d6", keep=[port_seat(), switch_seat()]),
             printed("battery_box", battery_box(), "+y", color="#2473c2")]
    for side in "rl":
        f = (lambda q: q) if side == "r" else mirror
        parts.append({"id": f"front_plate_{side}", "kind": "armor", "material": "aluminium", "process": "sheet_bent", "shape": f(plate_right()),
                      "at": [0, 0, 0], "color": GREY})
        parts.append(printed(f"skirt_{side}", f(skirt_right()), "+x" if side == "r" else "-x", color=CLEAR, mat="petg", kind="skirt"))
        parts += drive(side)
    for pid, y, sx in (("fin_rf", -14.0, 1), ("fin_rr", -63.0, 1), ("fin_lf", -14.0, -1)):
        parts.append(printed(pid, fin_shape(y, sx), "+z", kind="other", fused_with="tub"))
    parts += name_label()
    parts += [
        {"id": "weapon", "kind": "weapon", "material": "steel", "process": "laser", "shape": disc_shape(), "at": [DISC_X, DISC_Y, DISC_Z],
         "rot": [0, 90, 0], "color": "#c3c8cc", "rotates_with": "weapon",
         "weapon": {"kind": "disc", "spin_axis": [0, 0, 1], "teeth": 2, "cells": 2, "reduction": 1.0, "motor": "weapon_motor_stator",
                    "locking_bar": "lock_pin", "spin_dir": "ccw"},
         "joint": revolute([DISC_X, DISC_Y, DISC_Z], pivot_as=list)},
        cots("weapon_motor_stator", "weapon_motor", "repeat_2004_stator", [r4(BELL_FACE + 7.4), DISC_Y, DISC_Z], [0, 0, 180], stator_face="-x",
             rotates_with="fixed", mass_g=8.5),
        rotor("weapon_motor_can", "other", "repeat_2004_can", [0, 0, r4(BELL_FACE + 7.4 - DISC_X)], [0, 90, 0], mass_g=9.5),
        {"id": "weapon_shaft", "kind": "shaft", "material": "steel", "process": "cots", "stock": "the 2004's own 3 mm rotor shaft", "shaft_of": "weapon_motor_can",
         "parent": "weapon", "rotates_with": "weapon", "mass_g": 0.01, "color": "#8a8f94",
         "shape": place({"type": "cylinder", "radius": SHAFT_R, "height": 21.0}, rot=[0, 0, 0]), "at": [0, 0, r4(BELL_FACE - 12.7 + 10.5 - DISC_X)]},
        printed("mount_r", mount_right(), "+x"), printed("mount_l", mount_left(), "+x", keep=[bearing_seat()]),
        {"id": "weapon_bearing", "kind": "bearing", "material": "steel", "process": "cots", "designation": "623ZZ", "stock": "623ZZ 3 x 10 x 4",
         "shape": cut({"type": "cylinder", "radius": BRG["r"], "height": BRG["w"]}, {"type": "cylinder", "radius": BRG["bore"], "height": 9}),
         "at": [BRG["x0"] + BRG["w"] / 2, DISC_Y, DISC_Z], "rot": [0, 90, 0], "rotates_with": "fixed", "color": "#555a5e"},
        {"id": "lock_pin", "kind": "locking_bar", "material": "steel", "process": "cots", "stock": "3 mm steel rod", "tethered": True, "role": "transport lock, out for the fight",
         "shape": place({"type": "cylinder", "radius": 1.5, "height": 17.0}, rot=[0, 90, 0]), "at": [0, *PIN], "color": "#d23a2a"},
        cots("el_battery", "battery", "lipo_2s_450", [BAT_X, r4(-LENGTH - SNUG - BAT[1] / 2), BAT_Z], [90, 0, 0], retained="pocket"),
        cots("el_rx", "esc", "bbb_malenki_nano", [0, r4(-LENGTH + WALL + TAPE + RX_T / 2), RX_Z], [90, 0, 0]),
        cots("el_wesc", "esc", "bbb_brushless_esc_20a", [0, r4(SLOT_END - WALL - TAPE - WESC_T / 2), WESC_Z], [90, 90, 0]),
        cots("el_switch", "switch", "switch_slide_12x4", [0, SWITCH_Y, r4(DECK - 2.2)], rot=None, tool_free=True, marked=True),
        cots("charge_port", "connector", "jst_phr2", [*PORT, PORT_Z], [90, -90, 0], color="#d02a2a"),
    ]
    screws, wires, con, overlap = [], [], [], []
    screw = screwer("reason", into=screws, order="id designation at dir through threads_into head tool removable reason *", at_as=rounded,
                    dir_as=list, material=None, head="button", tool="hex1.3")
    join = connector(into=con)
    allow = overlapper(into=overlap)
    route = recorder("id", "from", "to", "awg", "kind", "slack", "via", order="id from to awg kind slack_mm via *", into=wires, formats={"via": rounded})

    def wire(wid, a, b, awg, kind, slack, *via, **kw):
        route(wid, a, b, awg, kind, slack, via, **kw)

    for sd, s in (("r", 1), ("l", -1)):
        for i, (x, y) in enumerate(LID_SCREWS):
            screw(f"fs_lid_{sd}{i}", "M2x8", (s * x, y, TOP), DOWN, ["lid"] + ([f"front_plate_{sd}"] if y > -20 else []), "tub",
                  "thread-forming lid screw, visible on the photos; clamps the lid (and the front plate's top flange) on the tub")
        for i, (x, z) in enumerate(BOX_SCREWS):
            screw(f"fs_box_{sd}{i}", "M2x10", (s * x, BOX_HEAD_Y, z), [0, 1, 0], ["battery_box"], "tub",
                  "thread-forming screw from the rear through the battery box into the tub's rear wall boss")
        for i, x in enumerate(SKIRT_SCREWS_X):
            screw(f"fs_skirt_{sd}{i}", "M2x8", (s * x, SKIRT_SCREW_Y, BOTTOM - PLATE_T - SKIRT_T), UP,
                  [f"skirt_{sd}", f"front_plate_{sd}"], "tub", "clamps the skirt tab and the plate's lower flange under the floor")
    for i, a in enumerate(TAP_DEG):
        y, z = polar(TAPS, a, (DISC_Y, DISC_Z))
        screw(f"fs_disc_{i}", "M3x5", (DISC_X - DISC_T / 2, y, z), [1, 0, 0], ["weapon"], "weapon_motor_can", "disc on the bell's own M3 tap circle", tool="hex2",
              access_before=["mount_l", "tub", "lid", "weapon_bearing"])
    for i, a in enumerate(STATOR_DEG):
        y, z = polar(TAPS, a, (DISC_Y, DISC_Z))
        screw(f"fs_motor_{i}", "M2.5x5", (MOUNT_R[1], y, z), [-1, 0, 0], ["mount_r"], "weapon_motor_stator", "motor base on the module plate, the 2004's own M2.5 tap circle",
              head="countersunk", tool="hex1.5", access_before=["tub", "lid", "pinion_r", "gear_r", "drive_r", "camshaft_r"])

    aisle = SLOT_END - WALL - TAPE - WESC_T - 2.8      # free lane between the two boards
    low = FLOOR_IN + 3.2
    wire("w_bat_sw", "el_battery.xt30", "el_switch.in", 20, "power", 15, (BAT_X, -LENGTH + WALL / 2, 13.6))
    wire("w_sw_rx", "el_switch.out", "el_rx.bat", 22, "power", 10, (-10, aisle, 9), (-14, aisle, -13))
    wire("w_sw_wesc", "el_switch.out", "el_wesc.bat", 20, "power", 10)
    for sd, s, port in (("l", -1, "m2"), ("r", 1, "m1")):    # behind the feet, then along the side wall under the axle
        wire(f"w_m_{sd}", f"el_rx.{port}", f"drive_{sd}.terminals", 26, "motor", 10, (s * RIB[0], LOOM_Y, LOOM_Z), (s * 30, LOOM_Y, LOOM_Z),
             (s * 48.3, LOOM_Y - 0.6, LOOM_Z - 1), (s * 49.4, LOOM_Y + 1.5, LOOM_Z - 2), (s * 49.4, LOOM_Y + 8, MOTOR_Z - 1), (s * 49.3, -34, MOTOR_Z - 1), connector="bullet2")
    wire("w_sig", "el_rx.wpn", "el_wesc.rx", 28, "signal", 10, (13, aisle, -14), (9, aisle, 8))
    wire("w_wm", "el_wesc.motor", "weapon_motor_stator.phases", 22, "motor", 8, (0, aisle, low), (10.5, aisle, low), (10.5, -30, low),
         (15.1, -12, -9), (16.7, -8.8, 2.6), (16.8, -13, 3.7), connector="bullet2")
    wire("w_chg", "charge_port.wire", "el_battery.xt30", 26, "power", 10, (31, -8, 14), (15, -7, 9), (10, -6.5, -8), (12, -14, -15), (12, aisle, -14),
         (10, aisle, 9), (BAT_X, -LENGTH + WALL / 2, 13.6))
    for side in "rl":
        cs = f"camshaft_{side}"
        join(cs, "tub", "shaft", "3 mm camshaft drops into the drive rib's slot, 0.2 mm radial clearance; the lid tongue closes the slot, the plug and the gear stop it sliding", clearance_mm=0.2)
        join(f"guide_{side}", "tub", "press_fit", "2 mm steel guide rod pressed through the side wall, its inner end held by the lid's forked tongue; it takes the foot's side load", interference_mm=0.05)
        join(f"axle_plug_{side}", "tub", "press_fit", "hex-headed plug pressed into the side wall from outside: outer camshaft bearing and end stop", interference_mm=0.05, mechanical_key=True)
        join(f"axle_plug_{side}", cs, "shaft", "the camshaft's end turns in the plug with 0.2 mm radial clearance", clearance_mm=0.2)
        join(f"gear_{side}", cs, "press_fit", "D-bore on the shaft's flat carries the drive torque, light press holds it axially", interference_mm=0.05, mechanical_key=True)
        join(f"pinion_{side}", f"drive_{side}", "press_fit", "D-bore pressed on the N20's 3 mm D-shaft", interference_mm=0.05, mechanical_key=True)
        join(f"drive_{side}", "tub", "interlock", "gearmotor lies in two printed saddles that take the torque on its flats; a finger on the screwed lid holds it down")
        for i in range(3):
            join(f"cam_{side}{i}", cs, "press_fit", "D-bore on the shaft's flat: the flat sets the 120 degree phase and carries the torque", interference_mm=0.05, mechanical_key=True)
            join(f"foot_{side}{i}", f"cam_{side}{i}", "shaft", "the eccentric turns inside the foot's bore with 0.2 mm radial clearance", clearance_mm=0.2)
            join(f"foot_{side}{i}", f"guide_{side}", "shaft", "the fixed rod runs in the foot's slot and stops the foot turning", clearance_mm=0.2)
            for n in ("top", "sole"):
                join(f"pad_{side}{i}_{n}", f"foot_{side}{i}", "glue", "TPU tread pad bonded over the whole curved sole with flexible CA after sanding; replaced between fights")
    join("weapon_bearing", "mount_l", "press_fit", "623ZZ pressed 4 mm deep into the printed hub of the module plate, against its back lip", interference_mm=0.05)
    for m in ("mount_r", "mount_l"):
        join(m, "tub", "interlock", "module plate stands with two tabs in floor slots; its edges carry the hit load straight into floor and lid", mechanical_key=True)
        join(m, "lid", "interlock", "two tabs in the lid slots; the screwed lid clamps the plate against the floor", mechanical_key=True)
    join("lock_pin", "lid", "pin", "transport lock through both guard fins and the disc, on a tether; pulled out before every fight")
    join("weapon_shaft", "weapon_motor_can", "press_fit", "the 2004's own rotor shaft, pressed in the bell; the motor's circlip behind the stator retains it axially", interference_mm=0.02, mechanical_key=True)
    join("weapon_shaft", "weapon_bearing", "shaft", "the 2004's own 3 mm rotor shaft runs through the inner race with a slide fit", clearance_mm=0.05)
    join("el_battery", "battery_box", "interlock", "pack fills the ribbed cell of the box and the tub's rear wall closes it")
    join("el_rx", "tub", "interlock", "board stands on a sill between printed pads on the rear wall and two printed fingers; two lid legs hold it down")
    join("el_wesc", "tub", "interlock", "board stands on a sill between printed pads on the slot end wall and two printed fingers; two lid legs hold it down")
    join("el_switch", "lid", "snap", "slide switch clipped from below into the lid's cradle, slider reached through the lid slot", mechanical_key=True)
    join("charge_port", "lid", "snap", "socket snaps into the lid's printed sleeve and rests on its floor; the mating plug is only in place on the bench", mechanical_key=True)
    join("label", "front_plate_l", "tape", "self-adhesive name strip on the flat upper face of the plate; it carries no load")
    join("label_name", "front_plate_l", "tape", "black print of the same strip, drawn as its own film on the plate; it carries no load")
    for s in "rl":
        for i in range(3):
            allow(f"cam_{s}{i}", f"foot_{s}{i}", 4.2, "coupled motion: the foot orbits with its eccentric; the checks turn one while the other stands still. "
                  "gait_check.py measures the real linkage (0.2 mm journal clearance at every phase)")
    for who in ("weapon_motor_can", "weapon_shaft"):
        allow(who, "weapon_bearing", 0.3, "the rotor's 3 mm shaft runs inside the 623ZZ bore; the revolved envelope grid is coarser than the fit")
    allow("weapon_shaft", "weapon_motor_can", 1.7, "one piece in the bought motor: the catalog bell already draws the shaft that is listed here as its own part")
    for s in "rl":
        allow(f"gear_{s}", f"pinion_{s}", 0.6, "lifting a module out: the loose gear rolls over the pinion's teeth, the straight pull test holds both still "
              "(running mesh is checked under gears)")
        allow(f"drive_{s}", f"pinion_{s}", 0.4, "D bore on the motor's D shaft: the shaft turns with the pinion, the catalog motor is drawn as one still body")
    # how it goes together: weapon module and drive modules are built on the bench and dropped into the open tub
    weapon_mod = ["mount_l", "weapon_bearing", "weapon", "weapon_motor_stator"]
    teardown = [{"parts": ["mount_r", *weapon_mod, "fs_motor_2"], "dir": [0, 0, 1], "reason": "weapon module lifts out of the floor slots once the lid is off"}]
    modules = [{"id": "weapon_module", "root": "mount_r", "parts": weapon_mod, "note": "disc, motor and bearing between two plates"}]
    bench = [{"parts": ["mount_l", "weapon_bearing"], "dir": [-1, 0, 0], "reason": "left plate and bearing slide off the shaft end"},
             {"parts": ["weapon"], "dir": [-1, 0, 0], "reason": "disc and bell pull off the stator"}]
    for sd, s in (("r", 1), ("l", -1)):
        feet = [f"foot_{sd}{i}" for i in range(3)]
        teardown += [{"parts": [f"camshaft_{sd}", *feet], "dir": [0, 0, 1], "reason": "camshaft with cams, feet and gear lifts out once the plug and the guide rod are pulled"},
                     {"parts": [f"drive_{sd}", f"pinion_{sd}"], "dir": [0, 0, 1], "reason": "gearmotor lifts out of its saddles with the pinion on"}]
        modules += [{"id": f"walker_{sd}", "root": f"camshaft_{sd}", "parts": feet, "note": "cams and feet threaded on the D-shaft on the bench"},
                    {"id": f"motor_{sd}", "root": f"drive_{sd}", "parts": [f"pinion_{sd}"], "note": "pinion pressed on the gearmotor"}]
    return {"teardown": teardown, "modules": modules, "module_teardown": bench, "name": "mutant", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "walker",
            "ground_z": r4(GROUND), "parts": parts, "fasteners": screws, "wires": wires, "connections": con, "allow_overlap": overlap,
            "gears": [{"a": f"pinion_{s}", "b": f"gear_{s}", "teeth_a": Z_PINION, "teeth_b": Z_CAM, "module": MODULE} for s in "rl"],
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
            "reference_copy": {"robot": "Mutant", "source": "AWS wiki photos aws72, aws74 (blue build)"},
            "reference": [{"image": f"reference/mutant.aws{n}.webp", "mask": f"reference/mutant.aws{n}_mask.png", "view": "iso", "approximate": True}
                          for n in (72, 74)]}   # aws76 is the white build, a different robot body: background only, see MEASURED.md


if __name__ == "__main__":
    write_spec(HERE, build(), holes=True)
