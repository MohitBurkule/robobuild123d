"""Recycler 5 (AWS 65-67): 150 g drum spinner, modelled from its own three photos.

`python3 robots/recycler/make_spec.py` writes spec.json next to this file. Units mm. Front = +y, robot's right = +x
(the photos look at the front, so the robot's right is on the image left). The code measures `u` = distance towards the
robot's LEFT, and the shape helpers place it at x = -u. Wheel axles at z = 0, floor at z = -WHEEL_R.

Read from the photos: a drum of printed segments with thin steel hook plates clamped between them by two tie rods; an
outrunner in a round housing on the robot's left; a dead shaft sticking out of the right arm; a perforated front wall;
a lid with a window over a Blue Arrow servo; the servo's self-righting arm lying over the lid's front edge (the wiki
says it has a srimech); ribbed pink tyres in black outboard pods. Scale: the 4 inch cube of AWS 67 = pod to pod width.
"""

from __future__ import annotations

import json
import subprocess
import sys
from math import cos, hypot, radians, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ masters
WIDTH = 101.6                       # over the pods: the AWS 67 cube
WHEEL_R, WHEEL_W = 16.5, 9.5
FLOOR = -WHEEL_R
CLR = 1.0                           # running clearance beside the wheels
CORNER = 1.05                       # inside corner radius of printed parts
FIT = 0.25                          # printed pocket clearance per side
WALL, BASE_T, LID_T = 1.2, 1.2, 1.2
HOLE_SKIN = 0.9                     # skin left behind the front-wall holes, so no wire is exposed
HX = 37.5                           # tub half width
Y0, Y1 = -8.5, 36.0                 # tub rear / front face
ZB, ZL = FLOOR + 2.2, 12.5          # tub underside / lid seat
ZF = ZB + BASE_T                    # tub floor
XI, YI0, YI1 = HX - WALL, Y0 + WALL, Y1 - WALL
XO = WIDTH / 2                      # pod outer face
POD_T = 1.6
POST_R, HEAD_IN = 3.0, 1.55          # screw posts of the pods, depth of the head recess
WX = HX + CLR + WHEEL_W / 2

# drive: N10 gearmotor (origin on its shaft, face 11.25 out, tail 12.75 back, 12 x 10)
MOT_FACE, MOT_CAN, MOT_TAIL, MOT_Y, MOT_Z = 11.25, 11.25, 12.75, 12.0, 10.0
MX = XI - MOT_FACE - 0.27

# drum
DY, DZ, DR = 52.5, -0.3, 12.5
TIP_R = 14.7                        # hook tip radius
TOOTH_T = 1.0
DX0, DX1 = -40.0, 26.0              # drum ends
TOOTH_X = (-31.3, -15.5, 0.3, 16.1)   # rear face of each hook plate
TUBE_R = 10.9                       # drum bore
ROD_R, ROD_AT, LOBE_R = 1.0, 8.4, 2.9
NUT_M2_T = 1.6

# weapon motor: TC1404, base 6 one way from its centre, bell face 6 the other; it sits in a cup outboard of the drum
BRG_WALL = (27.1, 31.0)             # wall between drum and motor, holds the left drum bearing
CPL = (32.15, 36.4)                  # flexible coupling between drum shaft and motor shaft
BELL_X = CPL[1] + 0.05               # bell face
WMX = BELL_X + 6.0
CAP_L = (WMX + 6.05, WMX + 8.05)    # motor plate closing the cup
BELL_R, CUP_R = 9.1, 10.2
MOT_PCD = 9.0
EAR_AT, EAR_R, EAR_LEN = 13.4, 2.6, 9.6   # screw ears of the motor plate
EAR_DEG = (70, -70, 225)

# arms
ARM_L = (BRG_WALL[0], 44.5)                # housing side (robot's left)
ARM_R = (-46.0, -41.5)              # dead-shaft side
ARM_Y0, ARM_TOP = 21.95, 9.4
SHAFT_R, SHAFT_OUT = 2.0, 4.0
SPIN_GAP = 1.1                     # air round anything that turns with the drum
JOURNAL_R = 0.75                    # the TC1404's own shaft
BRG = (4.0, 8.0, 3.0)               # MR84: bore, OD, width
SIDE_SCREWS = ((28.2, -10.5), (31.8, -4.9), (31.8, 2.1))   # (y, z), M2x20 through pod + arm into the tub
LEAD_Z = (4.3, 7.3)                # phase-lead channel in the left arm
LEAD_Y = (23.2, 25.7)               # channel down the arm tab
LEAD_IN_Z = (-8.0, -3.4)            # where it enters the tub, under the receiver

# servo (output towards the robot centre) and its self-righting arm
SERVO = (23.0, 12.0, 22.7)
EAR = (32.0, 2.5, 6.9)              # span, thickness, offset from the body centre
SX, SY, SZ = -16.65, 18.0, ZL - 0.1 - SERVO[1] / 2
SR_Y, SR_Z = SY - 6.0, SZ
SR_X = (SX + SERVO[2] / 2, SX + SERVO[2] / 2 + 4.5)

BAT = (-11.0, 16.0, 36.0, 17.0, 11.0)  # u, y centre, size (2S 350)
RX = (18.95, 15.85, 32.0, 19.0, 2.5)    # receiver / drive ESC board, on two ribs above the weapon ESC
RX_Z = ZF + 11.0 + 0.12                            # its underside
RIBS = ((BAT[0] + BAT[2] / 2 + FIT, 1.2), (30.9, 1.3))   # u, thickness
ESC = (21.8, 16.5, 22.0, 4.0, 11.0)  # weapon ESC on its edge under the receiver: u, y centre, size
SW_AT = (20.0, 9.8)
SW_SEAT, SW_PITCH = 12.2, 15.0        # ear seat height in the lid recess, ear screw pitch
LID_SCREWS = ((32.2, 31.0), (-32.2, 31.0), (7.4, -3.7), (-7.4, -3.7))

BLACK, BLACK2, PINK, STEEL, GREEN = "#1c1f21", "#25292b", "#e8798c", "#c9ced2", "#1f4a38"


# ------------------------------------------------------------------ shape helpers (first coordinate = u, x = -u)
def place(shape, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": shape, "at": [round(float(v), 4) for v in at], "rot": list(rot)}


def bx(x0, x1, y0, y1, z0, z1):
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    return place({"type": "box", "size": [round(x1 - x0, 4), round(y1 - y0, 4), round(z1 - z0, 4)]},
                 (-(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def cx(r, x0, x1, y, z):
    x0, x1 = sorted((x0, x1))
    return place({"type": "cylinder", "radius": r, "height": round(x1 - x0, 4)}, (-(x0 + x1) / 2, y, z), (0, 90, 0))


def cz(r, z0, z1, x, y):
    return place({"type": "cylinder", "radius": r, "height": round(z1 - z0, 4)}, (-x, y, (z0 + z1) / 2))


def cy(r, y0, y1, x, z):
    return place({"type": "cylinder", "radius": r, "height": round(y1 - y0, 4)}, (-x, (y0 + y1) / 2, z), (90, 0, 0))


def yz(points, x0, x1):
    """(y, z) outline extruded along x."""
    x0, x1 = sorted((x0, x1))
    return place({"type": "prism", "points": [[round(a, 4), round(b, 4)] for a, b in points],
                  "height": round(x1 - x0, 4)}, (-(x0 + x1) / 2, 0, 0), (90, 0, 90))


def channel(*b):
    """Box with rounded edges, for cavities in printed parts."""
    box = bx(*b)
    return {**box, "shape": {"type": "model", "file": "blend.py", "params": {"box": box["shape"]["size"], "radius": CORNER}}}


def well(x0, x1, y0, y1, z0, z1):
    """Straight-down pocket: rounded upright edges, square floor."""
    return {"type": "intersect", "items": [channel(x0, x1, y0, y1, z0 - 3, z1 + 3), bx(x0, x1, y0, y1, z0, z1)]}


def U(*items):
    return {"type": "union", "items": list(items)}


def blend(shape, axis="Z", r=CORNER):
    """Fillet every inside corner (blend.py), so printed parts have no notch where walls, posts and floors meet."""
    return {"type": "model", "file": "blend.py", "params": {"shape": shape, "radius": r, "axis": axis}}


def S(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


# ------------------------------------------------------------------ tub
def tub():
    solid = U(bx(-HX, HX, Y0, Y1, ZB, ZL), bx(ARM_R[1], -HX, 24.0, Y1, ZB, 6.0))    # and the pad under the right arm
    cavity = bx(-XI, XI, YI0, YI1, ZF, ZL + 1)
    cols, adds, cuts = [], [], []        # screw columns are blended into the shell, the fitted pockets are not
    for s in (1, -1):
        tail, term = MX - MOT_CAN - FIT, MX - MOT_TAIL - FIT
        adds.append(S(U(bx(s * (term - 0.0), s * (tail + 5.0), YI0 - 0.1, MOT_Y / 2 + 1.4, ZF - 0.1, 0),
                        bx(s * (XI - 5.0), s * (XI + 0.1), YI0 - 0.1, MOT_Y / 2 + 1.4, ZF - 0.1, 0)),
                      bx(s * tail, s * XI, -MOT_Y / 2 - FIT, MOT_Y / 2 + FIT, -MOT_Z / 2 - FIT, 1),
                      bx(s * (term - 1), s * tail, -4.6, 4.6, -1.3, 1)))
        cuts.append(cx(2.4, s * (XI - 0.5), s * (HX + 0.5), 0, 0))                      # gearbox boss / shaft
        cuts.append(bx(s * (XI - 0.5), s * (HX + 0.5), -2.4, 2.4, 0, ZL + 1))           # and its way in from above
        cuts.append(yz([(-2.4, ZL - 1.6), (2.4, ZL - 1.6), (5.0, ZL + 1), (-5.0, ZL + 1)], s * (XI - 0.5), s * (HX + 0.5)))   # room for the lid tongue's root blend
        # front corner column: takes the side screws and a lid screw
        cols += [bx(s * 28.4, s * (XI + 0.1), 25.8, YI1 + 0.1, ZF - 0.1, 5.2), bx(s * 28.4, s * (XI + 0.1), 28.4, YI1 + 0.1, 5.1, ZL)]
        cuts += [cx(0.8, s * 28.3, s * (HX + 0.1) if s > 0 else ARM_R[1] - 0.1, y, z) for y, z in SIDE_SCREWS]
        cols.append(bx(s * 4.6, s * 10.2, YI0 - 0.1, -1.6, ZF - 0.1, ZL))               # rear lid-screw column
    cuts += [cz(0.8, ZL - 8.0, ZL + 0.1, x, y) for x, y in LID_SCREWS]
    # battery rails (open in the middle of the front side for its lead) and the two receiver ribs
    bxc, byc, bl, bw, _ = BAT
    adds.append(bx(bxc - bl / 2 - FIT - 1.2, bxc - bl / 2 - FIT, byc - 6, byc + 6, ZF - 0.1, ZF + 4))
    for s in (1, -1):
        y = byc + s * (bw / 2 + FIT)
        for u in (bxc - 11.0, bxc + 11.0):
            adds.append(bx(u - 4, u + 4, y, y + s * 1.2, ZF - 0.1, ZF + 4))
    for (u, t), front in zip(RIBS, (RX[1] + RX[3] / 2 + 1.35, 24.6)):      # pillars; the weapon ESC stands between them
        adds += [bx(u, u + t, RX[1] - RX[3] / 2 + 0.6, 12.0, ZF - 0.1, RX_Z), bx(u, u + t, 20.5, front, ZF - 0.1, RX_Z + RX[4] * (front > 25))]
    adds.append(bx(RX[0] + RX[2] / 2 + 0.13, XI + 0.1, 10.0, 15.0, ZF - 0.1, RX_Z + RX[4]))        # end stop of the board
    cuts.append(bx(0, RX[0] + RX[2] / 2 + 0.13, RX[1] - RX[3] / 2 - FIT, RX[1] + RX[3] / 2 + 0.15, RX_Z, RX_Z + 4))
    cuts.append(bx(RX[0] - RX[2] / 2, XI, 6.1, 7.6, RX_Z - FIT, 1))                       # board edge over the drive cradle
    eu, ey, el, et, _ = ESC
    for u in (eu - 6.0, eu + 6.0):
        for s in (1, -1):
            y = ey + s * (et / 2 + 0.15)
            adds.append(bx(u - 3, u + 3, y, y + s * 1.2, ZF - 0.1, ZF + 6))
    adds.append(bx(eu - el / 2 - 1.35, eu - el / 2 - 0.15, ey - 2, ey + 2, ZF - 0.1, ZF + 2))
    adds.append(bx(eu + el / 2 + 0.15, eu + el / 2 + 1.45, ey + 0.5, ey + 3.5, ZF - 0.1, ZF + 6))
    # ear posts: a slot open at the top for each servo ear, the lid closes them
    ear_x = SX + EAR[2]
    ex0, ex1 = ear_x - EAR[1] / 2 - 0.12, ear_x + EAR[1] / 2 + 0.12
    cols.append(bx(ex0 - 1.6, ex1 + 1.6, SY + SERVO[0] / 2 + 0.6, YI1 + 0.1, ZF - 0.1, ZL))
    cuts.append(well(ex0, ex1, 24, YI1 + 0.05, SZ - SERVO[1] / 2 - 0.1, ZL + 1))
    cols.append(bx(ex1, ex1 + 1.6, SY - EAR[0] / 2, SY - SERVO[0] / 2 - 0.4, ZF - 0.1, ZL))
    # notch for the self-righting arm through the front wall top
    cuts.append(channel(SR_X[0] - 0.3, SR_X[1] + 0.6, YI1 - 3, Y1 + 3, ZL - 1.5, ZL + 5))
    # front wall: two staggered rows of holes, closed by a thin skin
    for row, (z, n) in enumerate(((7.4, 7), (1.6, 6))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 9.0
            cuts.append(cy(2.4, Y1 - (WALL - HOLE_SKIN), Y1 + 1, x, z))
    cuts.append(channel(XI - 2, HX + 3, *LEAD_Y, *LEAD_IN_Z))                                # phase leads from the left arm
    return S(U(blend(U(S(solid, cavity), *cols)), *adds), *cuts)


# ------------------------------------------------------------------ lid
def lid():
    plate = bx(-HX, HX, Y0, Y1 + 0.8, ZL, ZL + LID_T)
    adds = [bx(s * (MX - 6.0), s * (MX + 7.5), -2, 2, MOT_Z / 2 + FIT, ZL + 0.1) for s in (1, -1)]
    adds += [bx(s * (XI + 0.0), s * HX, -2.2, 2.2, 2.7, ZL + 0.1) for s in (1, -1)]         # tongues closing the drive slots
    # trough under the arm slot, so the slot does not open onto the battery or wires
    tx0, tx1 = SR_X[0] + 0.05, SR_X[1] + 0.6
    adds.append(S(bx(tx0, tx1 + 1.2, SR_Y - 11.4, YI1 - 2.8, SR_Z - 6.0, ZL + 0.1),
                  bx(tx0 - 1, tx1, SR_Y - 10.2, YI1 + 1, SR_Z - 4.8, ZL + 1)))
    adds.append(bx(tx0, tx1 + 1.2, 11.0, 22.0, ZF + BAT[4] + 0.12, SR_Z - 5.9))        # holds the battery down
    adds += [bx(u, u + 2.0, 19.5, 24.0, RX_Z + RX[4] + 0.12, ZL + 0.1) for u in (RIBS[0][0], RIBS[1][0] - 0.4)]  # and the receiver
    adds.append(bx(tx1, RX[0] - RX[2] / 2 - 0.15, 13.6, 18.0, RX_Z + 0.3, ZL + 0.1))                # end stop of the receiver
    # raised name panel on the robot's left half
    adds.append(bx(3.0, 25.0, 19.0, 31.0, ZL + 0.5, ZL + LID_T + 0.8))
    # switch drops in from above: its ears sit in a recess of the lid, screwed into two bosses
    x, y = SW_AT
    adds.append(bx(x - 12.6, x + 12.6, y - 5.5, y + 5.5, SW_SEAT - 1.4, ZL + 0.1))
    adds += [bx(x + s * 4.0, x + s * (SW_PITCH / 2 + 2.6), y - 2.25, y + 2.25, SW_SEAT - 6.2, SW_SEAT) for s in (1, -1)]
    cuts = [well(SX - 9.5, SX + SERVO[2] / 2 - 1.5, SY - 8.5, SY + 8.0, ZL - 1, ZL + 3),       # servo window
            well(tx0, tx1, SR_Y - 10.2, Y1 + 3, ZL - 1, ZL + 3),                               # arm slot
            channel(x - 11.3, x + 11.3, y - 4.1, y + 4.1, SW_SEAT, ZL + 5), well(x - 5.6, x + 5.6, y - 3.45, y + 3.45, SW_SEAT - 9, ZL + 3)]
    body = blend(S(U(plate, *adds), *cuts[:2]))
    cuts = cuts[2:] + [cz(0.8, SW_SEAT - 9, ZL, x + d, y) for d in (SW_PITCH / 2, -SW_PITCH / 2)]                      # switch lever slot
    for sx, sy in LID_SCREWS:
        cuts += [cz(1.2, ZL - 0.1, ZL + 4, sx, sy)]
    return S(body, *cuts)


# ------------------------------------------------------------------ arms
def side_holes(s):
    return [cx(1.2, s * (HX - 1), s * (XO + 1), y, z) for y, z in SIDE_SCREWS]


FOOT_Z = FLOOR + 0.35


def foot(x0, x1):
    return yz([(DY - 1.0, DZ - 6), (DY + 7.0, DZ - 6), (DY + 11.5, FOOT_Z), (DY + 6.5, FOOT_Z)], x0, x1)


def tab(x0, x1):
    return yz([(ARM_Y0, -13.4), (Y1 - 0.3, -13.4), (Y1 - 0.3, ARM_TOP), (ARM_Y0, ARM_TOP)], x0, x1)


def arm_right():
    """Flat plate: the tub carries a pad (tub()) that brings its side out to the plate."""
    x0, x1 = ARM_R
    web = yz([(ARM_Y0, -13.4), (Y1, -13.4), (DY, DZ - 8.0), (DY, DZ + 8.0), (Y1 + 4, ARM_TOP), (ARM_Y0, ARM_TOP)], x0, x1)
    body = U(web, cx(ROD_AT + LOCK_HOLE_R + 1.6, x0, x1, DY, DZ), foot(x0, x1))
    return S(blend(body, "X"), cx(SHAFT_R + SPIN_GAP, x0 - 1, x1 + 1, DY, DZ), cx(BRG[1] / 2, x1 - BRG[2], x1 + 1, DY, DZ),
             cx(LOCK_HOLE_R, x0 - 1, x1 + 1, DY, DZ + LOCK_R), *side_holes(-1))


LOCK_R, LOCK_HOLE_R = -ROD_AT, 1.3     # hole for the 2 mm weapon locking pin


def ears():
    return [(DY + EAR_AT * cos(radians(a)), DZ + EAR_AT * sin(radians(a))) for a in EAR_DEG]


LEAD_BOX = (CAP_L[0] - 1.2, DY - 15.2, DY - 4.6)     # outer face, y range of the box that takes the phase leads out of the cup


def arm_left():
    """Bearing wall, motor cup open to the outside, and the web back to the tub with the phase leads inside it."""
    x0, x1 = ARM_L
    x2 = CAP_L[0]
    web = yz([(ARM_Y0 + 8, -13.4), (Y1, -13.4), (DY, 1 - DR), (DY, DR - 1), (Y1 + 2, ARM_TOP), (ARM_Y0 + 8, ARM_TOP)],
             HX, x1)
    body = U(tab(HX, x1), web, cx(DR, x0, x2, DY, DZ), foot(x0, HX),
             bx(x1 - 0.1, x2, *LEAD_BOX[1:], -3.1, LEAD_Z[1] + 1.0),
             *[cx(EAR_R, x2 - EAR_LEN, x2, y, z) for y, z in ears()])
    chan = (HX + 1.4, x1 - 1.6)
    cuts = [cx(CUP_R, BRG_WALL[1], x2 + 1, DY, DZ),
            cx(BRG[1] / 2, x0 - 1, x0 + BRG[2], DY, DZ), cx(SHAFT_R + SPIN_GAP, x0, BRG_WALL[1] + 1, DY, DZ),
            channel(*chan, LEAD_Y[0], DY - 13.0, *LEAD_Z),                                          # lead channel inside the arm
            channel(chan[0], LEAD_BOX[0], DY - 14.0, DY - 4.6, -1.6, LEAD_Z[1]),               # out of the motor cup
            channel(HX - 3, HX + 2.9, *LEAD_Y, *LEAD_IN_Z), channel(*chan, *LEAD_Y, LEAD_IN_Z[0], LEAD_Z[1])]
    cuts.append(channel(HX - 3, x1 - 1.7, 36.6, 41.4, -7.0, 2.6))                        # lightening, open to the drum side
    cuts += [cx(0.8, HX - 1, x2 + 1, y, z) for y, z in ears()]
    return S(blend(body, "X"), *cuts, *side_holes(1))


def motor_plate():
    """Round plate the motor bolts to; it closes the cup from outside."""
    x0, x1 = CAP_L
    return S(blend(U(cx(DR, x0, x1, DY, DZ), *[cx(EAR_R, x0, x1, y, z) for y, z in ears()])),
             cx(1.8, x0 - 1, x1 + 1, DY, DZ), *[cx(1.2, x0 - 1, x1 + 1, y, z) for y, z in (*motor_screws(), *ears())])


def motor_screws():
    k = MOT_PCD / 2 * 2 ** -0.5
    return [(DY - k, DZ - k), (DY + k, DZ + k), (DY - k, DZ + k), (DY + k, DZ - k)]


# ------------------------------------------------------------------ pods
def bar_yz(a, b, r, x0, x1):
    """Straight web, 2r wide, between two posts at (y, z)."""
    n = hypot(b[0] - a[0], b[1] - a[1])
    dy, dz = -(b[1] - a[1]) / n * r, (b[0] - a[0]) / n * r
    return yz([(a[0] + dy, a[1] + dz), (b[0] + dy, b[1] + dz), (b[0] - dy, b[1] - dz), (a[0] - dy, a[1] - dz)], x0, x1)


def head_seat(x, s, y, z):
    """Recess for an M2 button head: flat to the head's edge, then a rounded corner."""
    return {"type": "fillet", "shape": cx(1.95 + CORNER, x, x + s * 6, y, z), "radius": CORNER}


def pod(s):
    """Outboard wheel guard: D-shaped plate, a wall ahead of the wheel and three posts the side screws clamp."""
    r = WHEEL_R - 1.3
    arm_face = ARM_L[1] if s > 0 else -ARM_R[0]
    xi = XO - POD_T
    y_wall = WHEEL_R + CLR
    outline = U(cx(r, s * xi, s * XO, 0, 0), bx(s * xi, s * XO, 0, y_wall + 1, -r, r - 3.5),
                yz([(y_wall, -r), (33, -r), (36.8, -r + 5), (36.8, 3.5), (30, r - 3.5), (y_wall, r - 3.5)], s * xi, s * XO))
    front = bx(s * (HX + 0.1), s * (xi + 0.1), y_wall, y_wall + WALL, -r, r - 3.5)
    posts = [cx(POST_R, s * arm_face, s * (xi + 0.1), y, z) for y, z in SIDE_SCREWS]
    posts += [bar_yz(a, b, 0.9 * POST_R, s * arm_face, s * (xi + 0.1)) for a, b in zip(SIDE_SCREWS, SIDE_SCREWS[1:])]
    cuts = [c for y, z in SIDE_SCREWS for c in (cx(1.2, s * (arm_face - 1), s * (XO + 1), y, z),
                                               head_seat(s * (XO - HEAD_IN), s, y, z))]
    return S(blend(U(outline, front, *posts)), *cuts)


# ------------------------------------------------------------------ drum
def lobes(r, x0, x1):
    return [cx(r, x0, x1, DY + s * ROD_AT, DZ) for s in (1, -1)]


WXC = -(TOOTH_X[1] + TOOTH_T + TOOTH_X[2]) / 2             # x of the weapon part's own centre


def local(shape):
    """Drum parts are drawn in the world and stored in the drum frame (origin on the spin axis)."""
    return place(shape, (-WXC, -DY, -DZ))


def segment(x0, x1, lobe=None):
    l0, l1 = lobe or (x0, x1)
    ring = S(cx(DR, x0, x1, DY, DZ), cx(TUBE_R, x0 - 1, x1 + 1, DY, DZ))
    return S(U(ring, *lobes(LOBE_R, l0, l1)), *lobes(ROD_R + 0.1, x0 - 1, x1 + 1))


def hook_plate():
    """One laser profile: ring, two rod lugs and two hooks 180 deg apart (local x = y, local y = z)."""
    def d(r, x=0.0, y=0.0):
        return place({"type": "cylinder", "radius": r, "height": TOOTH_T}, (x, y, 0))

    def big(r, x=0.0, y=0.0):
        return place({"type": "cylinder", "radius": r, "height": 3 * TOOTH_T}, (x, y, 0))
    hook = [[-5.0, 10.6], [-4.4, 11.6], [-1.6, TIP_R - 0.1], [1.4, TIP_R - 0.1], [1.4, 10.6]]
    hooks = [place({"type": "prism", "points": hook, "height": TOOTH_T}, (0, 0, 0), (0, 0, a)) for a in (0, 180)]
    ring = S(d(DR), big(TUBE_R - 0.2))
    p = S(U(ring, *hooks, d(LOBE_R + 0.2, ROD_AT), d(LOBE_R + 0.2, -ROD_AT)), big(1.1, ROD_AT), big(1.1, -ROD_AT))
    return {"type": "round_inside", "shape": p, "radius": 0.5, "axis": "z"}


CAP_X = (DX0 + 5.5, DX0 + 7.0)      # right end cap; the left one mirrors it
CAP_XL = (DX1 - 7.0, DX1 - 5.5)
LOCK_LOBE = (DX0, DX0 + 2.6)


def lock_lobes(r, x0, x1):
    return [cx(r, x0, x1, DY, DZ + s * ROD_AT) for s in (1, -1)]


def pin_segment():
    """Dead-shaft end: rod lobes behind the end cap, a lobe for the locking pin in front of it and one to balance it."""
    x0, x1 = DX0, TOOTH_X[0]
    return local(S(U(segment(x0, x1, (CAP_X[1], x1)), *lock_lobes(LOBE_R, *LOCK_LOBE)), *lock_lobes(LOCK_HOLE_R, x0 - 1, LOCK_LOBE[1] + 1)))


def end_cap(caps, boss, lock=False):
    """Plate clamped on the rod lobes and pressed on the shaft. On the right, two notches pass the locking-pin lobes."""
    p = S(U(cx(TUBE_R, *caps, DY, DZ), cx(3.8, *boss, DY, DZ)), cx(SHAFT_R, DX0, DX1, DY, DZ), *lobes(1.1, DX0, DX1))
    if lock:
        gap = LOBE_R + 0.4
        p = S(p, *lock_lobes(gap, DX0, 0), *[bx(DX0, 0, DY - gap, DY + gap, DZ + s * ROD_AT, DZ + s * 12) for s in (1, -1)])
    return p


def shaft():
    """Turned 4 mm drum shaft, from outside the right arm through both bearings into the coupling."""
    return cx(SHAFT_R, ARM_R[0] - SHAFT_OUT, CPL[0] + 1.9, DY, DZ)


def motor_shaft():
    return cx(JOURNAL_R, CPL[0] + 2.1, WMX + 2.8, DY, DZ)


def coupling():
    """TPU sleeve: 4 mm bore on the drum shaft, 1.5 mm bore on the motor shaft."""
    return S(cx(4.5, *CPL, DY, DZ), cx(SHAFT_R, CPL[0] - 1, CPL[0] + 2.0, DY, DZ), cx(JOURNAL_R, CPL[0], CPL[1] + 1, DY, DZ))


def bearing(brg, x0):
    bore, od, w = brg
    return S(cx(od / 2, x0, x0 + w, DY, DZ), cx(bore / 2, x0 - 1, x0 + w + 1, DY, DZ))


# ------------------------------------------------------------------ wheels
HUB_R = 14.0


def tyre(s):
    x0, x1 = s * (WX - WHEEL_W / 2), s * (WX + WHEEL_W / 2)
    return S(cx(WHEEL_R, x0, x1, 0, 0), cx(HUB_R, x0 - s, x1 + s, 0, 0))


def hub(s):
    xi, xo = WX - WHEEL_W / 2, WX + WHEEL_W / 2
    h = U(S(cx(HUB_R, s * xi, s * xo, 0, 0), cx(HUB_R - 1.5, s * (xi - 1), s * (xo + 1), 0, 0)),
          cx(HUB_R - 1, s * xi, s * (xi + 1.6), 0, 0), cx(3.4, s * xi, s * (xi + 7.6), 0, 0))
    holes = [place({"type": "cylinder", "radius": 2.6, "height": 6}, (-s * xi, 7.4 * c, 7.4 * d), (0, 90, 0))
             for c, d in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return S(h, cx(1.55, s * (xi - 1), s * (xi + 9), 0, 0), *holes)


# ------------------------------------------------------------------ self-righting arm
def sr_arm():
    x0, x1 = SR_X[0], SR_X[1] - 0.3
    zt = ZL + LID_T
    bar = yz([(SR_Y - 3.0, SR_Z + 2.6), (SR_Y + 5.5, zt + 3.0), (39.4, zt + 3.0), (39.9, zt + 2.5), (39.9, 9.4),
              (37.4, 9.4), (37.4, zt + 0.5), (SR_Y + 8.5, zt + 0.5), (SR_Y + 3.6, SR_Z - 1.6)], x0 + 0.5, x1)
    return U(cx(4.0, x0, x1, SR_Y, SR_Z), bar)


# ------------------------------------------------------------------ spec
def part(pid, kind, shape, material, process, color, **kw):
    return {"id": pid, "kind": kind, "material": material, "process": process, "at": [0, 0, 0], "rot": [0, 0, 0],
            "color": color, "shape": shape, **kw}


def build():
    P = [part("chassis", "structure", tub(), "nylon", "fdm", BLACK, print_orientation="+z"),
         part("lid", "structure", lid(), "nylon", "fdm", BLACK2, print_orientation="-z"),
         part("drum_arm_l", "structure", arm_left(), "nylon", "fdm", BLACK, print_orientation="+x"),
         part("drum_arm_r", "structure", arm_right(), "nylon", "fdm", BLACK, print_orientation="-x")]
    spin = {"parent": "weapon", "rotates_with": "rotor_weapon"}
    ends = [DX0, *[v for t in TOOTH_X for v in (t, t + TOOTH_T)], DX1]
    P.append(part("weapon", "weapon", local(segment(ends[4], ends[5])), "nylon", "fdm", BLACK, print_orientation="-x",
                  weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0,
                          "motor": "weapon_motor_stator"},
                  joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [WXC, DY, DZ], "min": 0, "max": 360, "default": 0},
                  rotates_with="rotor_weapon"))
    P[-1]["at"] = [WXC, DY, DZ]
    P.append(part("drum_seg_0", "other", pin_segment(), "nylon", "fdm", BLACK, print_orientation="-x", **spin))
    P.append(part("drum_seg_4", "other", local(segment(ends[8], ends[9], (ends[8], CAP_XL[0]))), "nylon", "fdm", BLACK, print_orientation="+x", **spin))
    for i in (1, 3):
        x0, x1 = ends[2 * i], ends[2 * i + 1]
        P.append(part(f"drum_seg_{i}", "other", local(segment(x0, x1)), "nylon", "fdm", BLACK, print_orientation="-x", **spin))
    for i, t in enumerate(TOOTH_X):
        p = part(f"hook_{i}", "other", hook_plate(), "steel", "laser", STEEL, role="tooth", **spin)
        p["at"], p["rot"] = [-(t + TOOTH_T / 2) - WXC, 0, 0], [90, 0, 90]
        P.append(p)
    P.append(part("drum_endcap", "other", local(end_cap(CAP_X, (CAP_X[0], CAP_X[1] + 2), lock=True)), "aluminium", "cnc", "#a9aaa5", **spin))
    P.append(part("drum_endcap_l", "other", local(end_cap(CAP_XL, (CAP_XL[0] - 2, CAP_XL[1]))), "aluminium", "cnc", "#a9aaa5", **spin))
    for i, s in enumerate((1, -1)):
        P.append(part(f"tie_rod_{i}", "other", local(cx(ROD_R, CAP_X[0] - NUT_M2_T, CAP_XL[1] + NUT_M2_T, DY + s * ROD_AT, DZ)), "titanium",
                      "cots", STEEL, label="M2 titanium studding tie rod", **spin))
        for side, x in (("l", CAP_XL[1] + NUT_M2_T / 2), ("r", CAP_X[0] - NUT_M2_T / 2)):
            P.append({"id": f"tie_nut_{i}{side}", "kind": "nut", "catalog": "nut_m2", "at": [-x - WXC, s * ROD_AT, 0],
                      "rot": [0, 90, 0], **spin})
    P.append(part("drum_shaft", "shaft", local(shaft()), "titanium", "turned", STEEL, **spin))
    for side, x in (("r", ARM_R[1] - BRG[2]), ("l", BRG_WALL[0])):
        P.append(part(f"drum_bearing_{side}", "bearing", bearing(BRG, x), "steel", "cots", STEEL, designation="MR84ZZ",
                      stock="MR84ZZ 4 x 8 x 3", rotates_with="fixed"))
    P.append(part("motor_plate", "structure", motor_plate(), "nylon", "fdm", BLACK2, print_orientation="-x"))
    P.append(part("coupling", "other", coupling(), "tpu", "fdm", "#d23a2a", print_orientation="+x", rotates_with="rotor_weapon"))
    P.append(part("weapon_motor_shaft", "shaft", motor_shaft(), "steel", "cots", STEEL, shaft_of="weapon_motor_can",
                  stock="the TC1404's own 1.5 mm shaft", rotates_with="rotor_weapon"))
    P.append({"id": "weapon_motor_stator", "kind": "weapon_motor", "catalog": "brotherhobby_tc1404_3800kv__fixed",
              "at": [-WMX, DY, DZ], "rot": [0, 0, 0]})
    P.append({"id": "weapon_motor_can", "kind": "other", "catalog": "brotherhobby_tc1404_3800kv__bell", "role": "rotor",
              "at": [-WMX, DY, DZ], "rot": [0, 0, 0], "rotates_with": "rotor_weapon"})
    for s, side in ((1, "l"), (-1, "r")):
        out = "-x" if s > 0 else "+x"
        inw = "+x" if s > 0 else "-x"
        P += [part(f"pod_{side}", "armor", pod(s), "nylon", "fdm", BLACK, print_orientation=inw),
              part(f"wheel_{side}", "wheel", tyre(s), "tpu", "fdm", PINK, tyre_of=f"hub_{side}", print_orientation=out),
              part(f"hub_{side}", "other", hub(s), "nylon", "fdm", BLACK2, print_orientation=out),
              {"id": f"drive_{side}", "kind": "motor", "catalog": "bbb_n10_1000rpm", "at": [-s * MX, 0, 0],
               "rot": [0, 0, 180 if s > 0 else 0]}]
    P.append({"id": "servo", "kind": "servo", "catalog": "servo_cs07", "at": [-SX, SY, SZ], "rot": [90, 0, -90],
              "retained": "pocket", "exposed": True, "exposed_reason": "the lid window over the servo label is on the real robot (all three photos)",
              "retained_reason": "both ears sit in slots of printed posts and the lid closes the slots"})
    P.append(part("sr_arm", "other", sr_arm(), "nylon", "fdm", GREEN, print_orientation="-x", actuated_by="servo",
                  joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, SR_Y, SR_Z], "min": 0, "max": 80, "default": 0}))
    P += [{"id": "battery", "kind": "battery", "catalog": "lipo_2s_350", "at": [-BAT[0], BAT[1], ZF + BAT[4] / 2 + 0.01],
           "rot": [0, 0, 0], "retained": "pocket",
           "retained_reason": "printed floor rails on every side (0.25 mm) and the servo and arm trough above it"},
          {"id": "rx_esc", "kind": "esc", "catalog": "bbb_malenki_nano", "at": [-RX[0], RX[1], RX_Z + RX[4] / 2], "rot": [0, 0, 0],
           "retained": "pocket", "retained_reason": "board edge pocket in two printed ribs; two lid posts close it from above"},
          {"id": "weapon_esc", "kind": "esc", "catalog": "bbb_ant_esc", "at": [-ESC[0], ESC[1], ZF + ESC[4] / 2 + 0.01], "rot": [90, 0, 180],
           "retained": "pocket", "retained_reason": "stands between printed rails, the receiver board closes it from above"},
          {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "at": [-SW_AT[0], SW_AT[1], SW_SEAT - 1.74], "rot": [0, 0, 0],
           "tool_free": True, "marked": True, "label": "POWER ON/OFF", "off_dir": [-1, 0, 0]}]

    F = []
    for s, side in ((1, "l"), (-1, "r")):
        for i, (y, z) in enumerate(SIDE_SCREWS):
            F.append({"id": f"f_side_{side}{i}", "designation": "M2x20", "at": [-s * (XO - HEAD_IN), y, z], "dir": [s, 0, 0],
                      "through": [f"pod_{side}", f"drum_arm_{side}"], "threads_into": "chassis", "tool": "hex1.3",
                      "removable": True, "head": "button"})
    for i, (y, z) in enumerate(motor_screws()[:2]):
        F.append({"id": f"f_wmot{i}", "designation": "M2x4", "at": [-CAP_L[1], y, z], "dir": [1, 0, 0],
                  "through": ["motor_plate"], "threads_into": "weapon_motor_stator", "tool": "hex1.3", "removable": True,
                  "head": "button"})
    for i, (y, z) in enumerate(ears()):
        F.append({"id": f"f_plate{i}", "designation": "M2x8", "at": [-CAP_L[1], y, z], "dir": [1, 0, 0], "through": ["motor_plate"],
                  "threads_into": "drum_arm_l", "tool": "hex1.3", "removable": True, "head": "button"})
    for i, (x, y) in enumerate(LID_SCREWS):
        top = ZL + LID_T
        F.append({"id": f"f_lid{i}", "designation": "M2x8", "at": [-x, y, top], "dir": [0, 0, -1], "through": ["lid"],
                  "threads_into": "chassis", "tool": "hex1.3", "removable": True, "head": "button"})
    for i, d in enumerate((SW_PITCH / 2, -SW_PITCH / 2)):
        F.append({"id": f"f_sw{i}", "designation": "M2x6", "at": [-SW_AT[0] - d, SW_AT[1], SW_SEAT + 0.51], "dir": [0, 0, -1],
                  "through": ["switch"], "threads_into": "lid", "tool": "hex1.3", "removable": True, "head": "button",
                  "reason": "the ears seat on two bosses and the screws clamp them down; the body side walls only locate the switch"})
    W = [("w_bat_sw", "battery.xt30", "switch.in", "power", 22), ("w_sw_rx", "switch.out", "rx_esc.bat", "power", 24),
         ("w_sw_wesc", "switch.out", "weapon_esc.bat", "power", 22), ("w_m1", "rx_esc.m1", "drive_l.terminals", "motor", 26),
         ("w_m2", "rx_esc.m2", "drive_r.terminals", "motor", 26), ("w_wsig", "rx_esc.wpn", "weapon_esc.rx", "signal", 28),
         ("w_servo", "rx_esc.wpn", "servo.signal", "signal", 28), ("w_phases", "weapon_esc.motor", "weapon_motor_stator.phases", "motor", 24)]
    wires = [dict(zip(("id", "from", "to", "kind", "awg"), w), slack_mm=10) for w in W]
    wires[-1]["rotor_ok"] = ("the phase leads leave the fixed stator base inside the housing cup and run in the arm's "
                             "channel; they never pass the drum")
    wires[-2]["rotor_ok"] = "the servo lead passes under the lid's printed trough, whose floor and wall separate it from the arm"
    C = [("lid", "chassis", "screw", "lid screwed down on four printed columns; the wall tops locate it", None),
         ("drum_arm_l", "chassis", "screw", "arm tab bolted sideways through the tub side wall into the corner column", None),
         ("drum_arm_r", "chassis", "screw", "arm tab bolted sideways through the tub side wall into the corner column", None),
         ("pod_l", "drum_arm_l", "screw", "wheel pod posts clamped on the arm tab by the same three side screws", None),
         ("pod_r", "drum_arm_r", "screw", "wheel pod posts clamped on the arm tab by the same three side screws", None),
         ("motor_plate", "drum_arm_l", "screw", "round motor plate spigots into the cup and is held by three M2 screws in its ears", None),
         ("weapon_motor_stator", "motor_plate", "screw", "outrunner stator base bolted with M2 screws to the motor plate", None),
         ("weapon_motor_shaft", "weapon_motor_can", "press_fit", "the motor's own shaft, fixed in its bell; it carries the flexible coupling", 0.02),
         ("coupling", "weapon_motor_shaft", "press_fit", "TPU sleeve glued on the motor shaft: a flexible coupling, it passes torque and takes up misalignment", 0.02),
         ("coupling", "drum_shaft", "press_fit", "TPU sleeve glued on the 4 mm drum shaft: a flexible coupling", 0.02),
         ("drum_endcap_l", "drum_seg_4", "press_fit", "aluminium end cap pressed in the drum bore against the rod lobes, clamped by the rods", 0.05),
         ("drum_endcap", "drum_seg_0", "press_fit", "aluminium end cap pressed in the drum bore against the rod lobes, clamped by the rods", 0.05),
         ("drum_shaft", "drum_endcap", "press_fit", "end cap boss pressed on the 4 mm shaft with retaining compound", 0.02),
         ("drum_shaft", "drum_endcap_l", "press_fit", "end cap boss pressed on the 4 mm shaft with retaining compound", 0.02),
         ("drum_shaft", "drum_bearing_r", "shaft", "MR84ZZ inner race on the 4 mm shaft", None),
         ("drum_shaft", "drum_bearing_l", "shaft", "MR84ZZ inner race on the 4 mm shaft", None),
         ("drum_bearing_r", "drum_arm_r", "press_fit", "MR84ZZ pressed into its seat in the right arm", 0.05),
         ("drum_bearing_l", "drum_arm_l", "press_fit", "MR84ZZ pressed into its seat in the wall between drum and motor cup", 0.05),
         ("servo", "chassis", "interlock", "servo ears held in the slots of two printed posts, closed on top by the lid", None),
         ("sr_arm", "servo", "shaft", "self-righting arm pressed on the servo's output spline; the servo turns it", None),
         ("battery", "chassis", "interlock", "battery boxed by printed floor rails 0.25 mm per side, held down by the lid trough", None),
         ("rx_esc", "chassis", "interlock", "receiver board notched into two printed ribs (0.25 mm per side), held down by two lid posts", None),
         ("weapon_esc", "chassis", "interlock", "weapon ESC on edge between printed rails (0.15 mm per side), closed above by the receiver", None),
         ("switch", "lid", "screw", "switch ears seated in the lid recess and screwed down into two printed bosses", None)]
    stack = ["drum_seg_0", "hook_0", "drum_seg_1", "hook_1", "weapon", "hook_2", "drum_seg_3", "hook_3", "drum_seg_4"]
    for a, b in zip(stack, stack[1:]):
        C.append((a, b, "interlock", "face to face in the drum stack, clamped by the two M2 tie rods and their nuts", None))
    for i in (0, 1):
        C += [(f"tie_rod_{i}", h, "pin", "M2 tie rod through the plate's lug; it drives the hook plate in shear", None)
              for h in stack]
        C += [(f"tie_nut_{i}{e}", f"tie_rod_{i}", "press_fit", "M2 nut on the tie rod end, threadlocked, clamps the drum stack", None)
              for e in "lr"]
        C += [(f"tie_rod_{i}", cap, "pin", "M2 tie rod through the end cap; the nut clamps the cap on the stack", None)
              for cap in ("drum_endcap", "drum_endcap_l")]
    for s in "lr":
        C += [(f"drive_{s}", "chassis", "interlock", "N10 in a printed cradle (0.25 mm per side), face on the side wall, held down by the lid rib", None),
              (f"hub_{s}", f"drive_{s}", "press_fit", "hub D-bore pressed on the 3 mm gearmotor D-shaft; the flat carries the torque", 0.1),
              (f"wheel_{s}", f"hub_{s}", "press_fit", "TPU tyre stretched over the hub rim; traction load carried by the stretch", 0.1)]
    conns = []
    for a, b, m, why, i in C:
        c = {"a": a, "b": b, "method": m, "reason": why}
        if i:
            c["interference_mm"] = i
        conns.append(c)
    return {"weapon_lock": {"type": "removable_pin", "holes": ["drum_arm_r", "drum_seg_0"],
                            "note": "2 mm red steel pin through the right arm into the drum's end lobe, pulled before a fight"},
            "name": "recycler", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller", "generator": "make_spec.py",
            "reference_copy": {"robot": "Recycler 5", "source": "AWS wiki photos (AWS 65-67), https://aws.fandom.com/wiki/Recycler"},
            "proven_design": {"robot": "Recycler 5 (AWS 65-67)", "source": "https://aws.fandom.com/wiki/Recycler"},
            "parts": P, "fasteners": F, "wires": wires, "connections": conns,
            "reference": [{"image": "reference/recycler.aws67.webp", "mask": "reference/recycler.aws67_mask.png",
                           "view": "iso", "approximate": True}],
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2}}


if __name__ == "__main__":
    out = HERE / "spec.json"
    out.write_text(json.dumps(build(), indent=1))
    subprocess.run([sys.executable, "-m", "robot", "fasteners", str(out), "--fill"], check=True, stdout=subprocess.DEVNULL)   # hole records
    print("wrote", out)
