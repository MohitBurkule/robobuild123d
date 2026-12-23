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
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ masters
WIDTH = 101.6                       # over the pods: the AWS 67 cube
WHEEL_R, WHEEL_W = 16.5, 9.5
FLOOR = -WHEEL_R
CLR = 1.0                           # running clearance beside the wheels
FIT = 0.25                          # printed pocket clearance per side
WALL, BASE_T, LID_T = 1.4, 1.2, 1.5
HOLE_SKIN = 0.9                     # skin left behind the front-wall holes, so no wire is exposed
HX = 37.5                           # tub half width
Y0, Y1 = -8.5, 36.0                 # tub rear / front face
ZB, ZL = FLOOR + 2.2, 12.5          # tub underside / lid seat
ZF = ZB + BASE_T                    # tub floor
XI, YI0, YI1 = HX - WALL, Y0 + WALL, Y1 - WALL
XO = WIDTH / 2                      # pod outer face
POD_T = 1.8
WX = HX + CLR + WHEEL_W / 2

# drive: N10 gearmotor (origin on its shaft, face 11.25 out, tail 12.75 back, 12 x 10)
MOT_FACE, MOT_CAN, MOT_TAIL, MOT_Y, MOT_Z = 11.25, 11.25, 12.75, 12.0, 10.0
MX = XI - MOT_FACE - 0.27

# drum
DY, DZ, DR = 52.5, -0.3, 12.5
TIP_R = 14.7                        # hook tip radius
TOOTH_T = 1.2
DX0, DX1 = -40.0, 29.5              # drum ends
TOOTH_X = (-31.3, -15.5, 0.3, 16.1)   # rear face of each hook plate
TUBE_R = 10.5                       # drum bore
ROD_R, ROD_AT, LOBE_R = 1.0, 7.8, 2.9
NUT_M2_T = 1.6

# weapon motor: TC1404, origin mid body, base face 6 one way, bell face 6 the other; bell r 9.1
MOT_WALL_X = 37.2                   # inner face of the housing's motor wall
WMX = MOT_WALL_X - 6.05
BELL_X = WMX - 6.0                  # bell end face
BELL_R = 9.1
MOT_WALL_T = 3.0
MOT_PCD = 9.0

# arms
ARM_L = (33.0, 44.5)                # housing side (robot's left)
ARM_R = (-46.5, -41.5)              # dead-shaft side
ARM_Y0 = 20.4
SHAFT_R, SHAFT_OUT = 1.5, 5.0
JOURNAL_R = 0.75                    # the TC1404's own shaft size, through its stator
ARM_BRG, TAIL_BRG = (3.0, 7.0, 3.0), (1.5, 4.0, 2.0)   # 683, 681X: bore, OD, width
SIDE_SCREWS = ((28.2, -10.5), (31.8, -4.9), (31.8, 1.2))   # (y, z), M2x20 through pod + arm into the tub
LEAD_Z = (3.6, 7.6)                # phase-lead channel in the left arm
LEAD_IN_Z = (-8.0, -3.4)            # where it enters the tub, under the receiver

# servo (output towards the robot centre) and its self-righting arm
SERVO = (23.0, 12.0, 22.7)
EAR = (32.0, 2.5, 6.9)              # span, thickness, offset from the body centre
SX, SY, SZ = -16.65, 18.0, ZL - 0.1 - SERVO[1] / 2
SR_Y, SR_Z = SY - 6.0, SZ
SR_X = (SX + SERVO[2] / 2, SX + SERVO[2] / 2 + 4.5)

BAT = (-10.0, 16.9, 36.0, 17.0, 11.0)  # u, y centre, size (2S 350)
RX = (19.95, 15.85, 32.0, 19.0, 2.5)    # receiver / drive ESC board, on two ribs above the weapon ESC
RX_Z = ZF + 11.0 + 0.12                            # its underside
RIBS = ((BAT[0] + BAT[2] / 2 + FIT, 1.2), (34.3, 1.7))   # u, thickness
ESC = (20.7, 16.5, 22.0, 4.0, 11.0)  # weapon ESC on its edge under the receiver: u, y centre, size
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


def U(*items):
    return {"type": "union", "items": list(items)}


def S(base, *cuts):
    return {"type": "subtract", "base": base, "cut": list(cuts)}


# ------------------------------------------------------------------ tub
def tub():
    solid = bx(-HX, HX, Y0, Y1, ZB, ZL)
    cavity = bx(-XI, XI, YI0, YI1, ZF, ZL + 1)
    adds, cuts = [], []
    for s in (1, -1):
        tail, term = MX - MOT_CAN - FIT, MX - MOT_TAIL - FIT
        adds.append(S(U(bx(s * (term - 0.0), s * (tail + 5.0), YI0 - 0.1, MOT_Y / 2 + 1.4, ZF - 0.1, 0),
                        bx(s * (XI - 5.0), s * (XI + 0.1), YI0 - 0.1, MOT_Y / 2 + 1.4, ZF - 0.1, 0)),
                      bx(s * tail, s * XI, -MOT_Y / 2 - FIT, MOT_Y / 2 + FIT, -MOT_Z / 2 - FIT, 1),
                      bx(s * (term - 1), s * tail, -4.6, 4.6, -1.3, 1)))
        cuts.append(cx(2.4, s * (XI - 0.5), s * (HX + 0.5), 0, 0))                      # gearbox boss / shaft
        # front corner column: takes the side screws and a lid screw
        adds.append(bx(s * 28.4, s * (XI + 0.1), 25.8, YI1 + 0.1, ZF - 0.1, ZL))
        cuts.append(bx(s * 28.3, s * (XI - 1.2), 25.3, 28.0, 4.5, ZL + 1))             # lighten above the screws
        cuts += [cx(0.8, s * 28.3, s * (HX + 0.1), y, z) for y, z in SIDE_SCREWS]
        adds.append(bx(s * 4.6, s * 10.2, YI0 - 0.1, -1.0, ZF - 0.1, ZL))               # rear lid-screw column
    cuts += [cz(0.8, ZL - 8.0, ZL + 0.1, x, y) for x, y in LID_SCREWS]
    # battery rails (open in the middle of the front side for its lead) and the two receiver ribs
    bxc, byc, bl, bw, _ = BAT
    adds.append(bx(bxc - bl / 2 - FIT - 1.2, bxc - bl / 2 - FIT, byc - 6, byc + 6, ZF - 0.1, ZF + 4))
    for s in (1, -1):
        y = byc + s * (bw / 2 + FIT)
        for u in (bxc - 11.0, bxc + 11.0):
            adds.append(bx(u - 4, u + 4, y, y + s * 1.2, ZF - 0.1, ZF + 4))
    rib = [bx(u, u + t, RX[1] - RX[3] / 2 + 0.6, RX[1] + RX[3] / 2 + 1.4, ZF - 0.1, RX_Z + RX[4]) for u, t in RIBS]
    adds.append(S(U(*rib), bx(0, HX, RX[1] - RX[3] / 2 - FIT, RX[1] + RX[3] / 2 + 0.15, RX_Z, RX_Z + 9),
                  bx(0, 20, byc - 5, byc + 5, ZF + 2, RX_Z - 2), bx(20, HX, 11, 25.2, ZF + 1, RX_Z - 1.2)))
    cuts.append(bx(RX[0] - RX[2] / 2, XI, 6.1, 7.6, RX_Z - FIT, 1))                       # board edge over the drive cradle
    eu, ey, el, et, _ = ESC
    for u in (eu - 6.0, eu + 6.0):
        for s in (1, -1):
            y = ey + s * (et / 2 + 0.15)
            adds.append(bx(u - 3, u + 3, y, y + s * 1.2, ZF - 0.1, ZF + 6))
    adds.append(bx(eu + el / 2 + 0.15, eu + el / 2 + 1.45, ey + 0.5, ey + 3.5, ZF - 0.1, ZF + 6))
    # ear posts: a slot open at the top for each servo ear, the lid closes them
    ear_x = SX + EAR[2]
    ex0, ex1 = ear_x - EAR[1] / 2 - 0.12, ear_x + EAR[1] / 2 + 0.12
    adds.append(S(bx(ex0 - 1.6, ex1 + 1.6, SY + SERVO[0] / 2 + 0.6, YI1 + 0.1, ZF - 0.1, ZL),
                  bx(ex0, ex1, 20, SY + EAR[0] / 2 + 0.2, SZ - SERVO[1] / 2 - 0.1, ZL + 1)))
    adds.append(bx(ex1, ex1 + 1.6, SY - EAR[0] / 2, SY - SERVO[0] / 2 - 0.4, ZF - 0.1, ZL))
    # notch for the self-righting arm through the front wall top
    cuts.append(bx(SR_X[0] - 0.1, SR_X[1] + 0.6, YI1 - 0.5, Y1 + 0.5, ZL - 1.0, ZL + 1))
    # front wall: two staggered rows of holes, closed by a thin skin
    for row, (z, n) in enumerate(((7.4, 7), (1.6, 6))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 9.0
            cuts.append(cy(2.4, Y1 - (WALL - HOLE_SKIN), Y1 + 1, x, z))
    cuts.append(bx(XI - 1, HX + 1, 21.8, 25.2, *LEAD_IN_Z))                                # phase leads from the left arm
    return S(U(S(solid, cavity), *adds), *cuts)


# ------------------------------------------------------------------ lid
def lid():
    plate = bx(-HX, HX, Y0, Y1 + 0.8, ZL, ZL + LID_T)
    adds = [bx(s * (MX - 6.0), s * (MX + 7.5), -2, 2, MOT_Z / 2 + FIT, ZL + 0.1) for s in (1, -1)]
    # trough under the arm slot, so the slot does not open onto the battery or wires
    tx0, tx1 = SR_X[0] + 0.05, SR_X[1] + 0.6
    adds.append(S(bx(tx0, tx1 + 1.2, SR_Y - 11.4, YI1 - FIT, SR_Z - 6.0, ZL + 0.1),
                  bx(tx0 - 1, tx1, SR_Y - 10.2, YI1 + 1, SR_Z - 4.8, ZL + 1)))
    adds.append(bx(tx0 + 0.6, tx1 - 0.6, 11.0, 22.0, ZF + BAT[4] + 0.12, SR_Z - 5.9))        # holds the battery down
    adds += [bx(u, u + 2.0, 19.5, 24.0, RX_Z + RX[4] + 0.12, ZL + 0.1) for u in (RIBS[0][0], RIBS[1][0] - 0.4)]  # and the receiver
    adds.append(bx(tx1, RX[0] - RX[2] / 2 - 0.15, 13.6, 18.0, RX_Z + 0.3, ZL + 0.1))                # end stop of the receiver
    # raised name panel on the robot's left half
    adds.append(bx(3.0, HX - 1.5, 19.0, Y1 + 0.8, ZL + 0.5, ZL + LID_T + 0.8))
    # switch drops in from above: its ears sit in a recess of the lid, screwed into two bosses
    x, y = SW_AT
    adds.append(bx(x - 11.4, x + 11.4, y - 4.2, y + 4.2, SW_SEAT - 4.4, ZL + 0.1))
    cuts = [bx(SX - 9.5, SX + SERVO[2] / 2 - 1.5, SY - 8.5, SY + 8.0, ZL - 1, ZL + 3),       # servo window
            bx(tx0, tx1, SR_Y - 10.2, Y1 + 2, ZL - 1, ZL + 3),                               # arm slot
            bx(x - 10.2, x + 10.2, y - 3.1, y + 3.1, SW_SEAT, ZL + 3), bx(x - 5.5, x + 5.5, y - 3.1, y + 3.1, SW_SEAT - 9, ZL + 3)]
    cuts += [cz(0.8, SW_SEAT - 9, ZL, x + d, y) for d in (SW_PITCH / 2, -SW_PITCH / 2)]                      # switch lever slot
    for sx, sy in LID_SCREWS:
        cuts += [cz(1.2, ZL - 0.1, ZL + 4, sx, sy)]
    return S(U(plate, *adds), *cuts)


# ------------------------------------------------------------------ arms
def side_holes(s):
    return [cx(1.2, s * (HX - 1), s * (XO + 1), y, z) for y, z in SIDE_SCREWS]


FOOT_Z = FLOOR + 0.35


def foot(x0, x1):
    return yz([(DY - 1.0, DZ - 6), (DY + 7.0, DZ - 6), (DY + 11.5, FOOT_Z), (DY + 6.5, FOOT_Z)], x0, x1)


def tab(x0, x1):
    return yz([(ARM_Y0, -13.4), (Y1 - 0.3, -13.4), (Y1 - 0.3, 9.0), (ARM_Y0, 9.0)], x0, x1)


def arm_right():
    x0, x1 = ARM_R
    web = yz([(ARM_Y0 + 8, -13.4), (Y1, -13.4), (DY, DZ - 8.0), (DY, DZ + 8.0), (Y1 + 4, 9.0), (ARM_Y0 + 8, 9.0)], x0, x1)
    body = U(tab(x0, -HX), web, cx(10.6, x0, x1, DY, DZ), foot(x0, x1))
    return S(body, cx(SHAFT_R + 0.6, x0 - 1, x1 + 1, DY, DZ), cx(ARM_BRG[1] / 2, x1 - ARM_BRG[2], x1 + 1, DY, DZ), cx(1.1, x0 - 1, x1 + 1, DY, DZ + LOCK_R), *side_holes(-1))


LOCK_R = -ROD_AT


def arm_left():
    x0, x1 = ARM_L
    wall = MOT_WALL_X + MOT_WALL_T
    web = yz([(ARM_Y0 + 8, -13.4), (Y1, -13.4), (DY - 6, DZ - 11), (DY - 6, DZ + 11), (Y1 + 2, 9.0), (ARM_Y0 + 8, 9.0)],
             HX, x1)
    body = U(tab(HX, x1), web, cx(DR, x0, x1, DY, DZ), foot(HX, x1))
    cuts = [cx(BELL_R + 1.1, x0 - 1, MOT_WALL_X, DY, DZ), cx(DR - 2.2, wall, x1 + 1, DY, DZ),
            bx(HX + 1.4, x1 - 1.6, 23.2, DY - 8.0, *LEAD_Z),                 # lead channel inside the arm
            bx(MOT_WALL_X - 3.0, HX + 1.5, DY - 14.0, DY - 8.0, -1.6, LEAD_Z[1]), bx(HX + 1.4, x1 - 1.6, DY - 12.0, DY - 8.0, -1.6, LEAD_Z[1]),    # out of the motor cup
            bx(HX - 0.5, HX + 1.5, 21.8, 25.2, *LEAD_IN_Z), bx(HX + 1.4, x1 - 1.6, 21.8, 25.2, LEAD_IN_Z[0], LEAD_Z[1]),
            cx(TAIL_BRG[1] / 2, MOT_WALL_X - 1, MOT_WALL_X + TAIL_BRG[2], DY, DZ)]
    cuts += [cx(1.2, MOT_WALL_X - 1, wall + 1, y, z) for y, z in motor_screws()]
    return S(body, *cuts, *side_holes(1))


def motor_screws():
    k = MOT_PCD / 2 * 2 ** -0.5
    return [(DY - k, DZ - k), (DY + k, DZ + k), (DY - k, DZ + k), (DY + k, DZ - k)]


# ------------------------------------------------------------------ pods
def pod(s):
    """Outboard wheel guard: D-shaped plate, a wall ahead of the wheel and three posts the side screws clamp."""
    r = WHEEL_R - 1.6
    arm_face = ARM_L[1] if s > 0 else -ARM_R[0]
    xi = XO - POD_T
    y_wall = WHEEL_R + CLR
    outline = U(cx(r, s * xi, s * XO, 0, 0), bx(s * xi, s * XO, 0, y_wall + 1, -r, r - 3.5),
                yz([(y_wall, -r), (33, -r), (36.5, -r + 5), (36.5, 2.0), (30, r - 3.5), (y_wall, r - 3.5)], s * xi, s * XO))
    front = bx(s * (HX + 0.1), s * (xi + 0.1), y_wall, y_wall + WALL, -r, r - 3.5)
    posts = [cx(3.7, s * arm_face, s * (xi + 0.1), y, z) for y, z in SIDE_SCREWS]
    cuts = [c for y, z in SIDE_SCREWS for c in (cx(1.2, s * (arm_face - 1), s * (XO + 1), y, z),
                                               cx(2.1, s * (XO - 2.4), s * (XO + 1), y, z))]
    return S(U(outline, front, *posts), *cuts)


# ------------------------------------------------------------------ drum
def lobes(r, x0, x1):
    return [cx(r, x0, x1, DY + s * ROD_AT, DZ) for s in (1, -1)]


WXC = -(DX0 + TOOTH_X[0]) / 2             # x of the weapon part's own centre


def local(shape):
    """Drum parts are drawn in the world and stored in the drum frame (origin on the spin axis)."""
    return place(shape, (-WXC, -DY, -DZ))


def segment(x0, x1, lobe=None):
    l0, l1 = lobe or (x0, x1)
    ring = S(cx(DR, x0, x1, DY, DZ), cx(TUBE_R, x0 - 1, x1 + 1, DY, DZ))
    return S(U(ring, *lobes(LOBE_R, l0, l1)), *lobes(ROD_R + 0.1, x0 - 1, x1 + 1))


BELL_WALL_X = 19.4


def bell_segment():
    x0 = TOOTH_X[-1] + TOOTH_T
    ring = S(cx(DR, x0, DX1, DY, DZ), cx(TUBE_R, x0 - 1, DX1 + 1, DY, DZ))
    return S(U(ring, *lobes(LOBE_R, x0, BELL_WALL_X)), *lobes(ROD_R + 0.1, x0 - 1, BELL_WALL_X + 1))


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


CAP_X = (DX0 + 5.0, DX0 + 7.0)
LOCK_LOBE = (DX0, DX0 + 2.6)


def lock_lobes(r, x0, x1):
    return [cx(r, x0, x1, DY, DZ + s * ROD_AT) for s in (1, -1)]


def pin_segment():
    """Dead-shaft end: rod lobes behind the end cap, a lobe for the locking pin in front of it and one to balance it."""
    x0, x1 = DX0, TOOTH_X[0]
    return local(S(U(segment(x0, x1, (CAP_X[1], x1)), *lock_lobes(LOBE_R, *LOCK_LOBE)), *lock_lobes(1.1, x0 - 1, LOCK_LOBE[1] + 1)))


def end_cap():
    """Plate clamped on the rod lobes; two rim notches let it pass the locking-pin lobes."""
    return S(U(cx(TUBE_R, *CAP_X, DY, DZ), cx(3.6, CAP_X[0], CAP_X[1] + 2.0, DY, DZ)), cx(SHAFT_R, DX0, DX0 + 9, DY, DZ), *lobes(1.1, DX0, DX0 + 9),
             *lock_lobes(LOBE_R + 0.4, DX0, DX0 + 9),
             *[bx(DX0, DX0 + 9, DY - LOBE_R - 0.4, DY + LOBE_R + 0.4, DZ + s * ROD_AT, DZ + s * 12) for s in (1, -1)])


def shaft():
    """One turned shaft: 3 mm from outside the right arm to the bell, then the motor's own 1.5 mm journal."""
    return U(cx(SHAFT_R, ARM_R[0] - SHAFT_OUT, BELL_X - 2.0, DY, DZ), cx(JOURNAL_R, BELL_X - 2.1, MOT_WALL_X + TAIL_BRG[2] - 0.1, DY, DZ))


def bearing(brg, x0):
    bore, od, w = brg
    return S(cx(od / 2, x0, x0 + w, DY, DZ), cx(bore / 2, x0 - 1, x0 + w + 1, DY, DZ))


def bell_ring():
    """Turned coupling ring between the motor bell and the last printed segment."""
    return S(cx(TUBE_R, BELL_X, DX1, DY, DZ), cx(BELL_R, BELL_X - 1, DX1 + 1, DY, DZ))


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
    P.append(part("weapon", "weapon", pin_segment(), "nylon", "fdm", BLACK, print_orientation="-x",
                  weapon={"kind": "drum", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0,
                          "motor": "weapon_motor", "locking_bar": "lock_pin"},
                  joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [WXC, DY, DZ], "min": 0, "max": 360, "default": 0},
                  rotates_with="rotor_weapon"))
    P[-1]["at"] = [WXC, DY, DZ]
    P.append(part("drum_seg_4", "other", local(bell_segment()), "nylon", "fdm", BLACK, print_orientation="+x", **spin))
    for i in (1, 2, 3):
        x0, x1 = ends[2 * i], ends[2 * i + 1]
        P.append(part(f"drum_seg_{i}", "other", local(segment(x0, x1)), "nylon", "fdm", BLACK, print_orientation="-x", **spin))
    for i, t in enumerate(TOOTH_X):
        p = part(f"hook_{i}", "other", hook_plate(), "steel", "laser", STEEL, role="tooth", **spin)
        p["at"], p["rot"] = [-(t + TOOTH_T / 2) - WXC, 0, 0], [90, 0, 90]
        P.append(p)
    P.append(part("drum_endcap", "other", local(end_cap()), "aluminium", "cnc", "#a9aaa5", **spin))
    P.append(part("bell_ring", "other", local(bell_ring()), "aluminium", "turned", "#a9aaa5", **spin))
    for i, s in enumerate((1, -1)):
        P.append(part(f"tie_rod_{i}", "other", local(cx(ROD_R, CAP_X[0] - NUT_M2_T, BELL_WALL_X + NUT_M2_T, DY + s * ROD_AT, DZ)), "steel",
                      "cots", STEEL, label="M2 studding tie rod", **spin))
        for side, x in (("l", BELL_WALL_X + NUT_M2_T / 2), ("r", CAP_X[0] - NUT_M2_T / 2)):
            P.append({"id": f"tie_nut_{i}{side}", "kind": "nut", "catalog": "nut_m2", "at": [-x - WXC, s * ROD_AT, 0],
                      "rot": [0, 90, 0], **spin})
    P.append(part("drum_shaft", "shaft", local(shaft()), "titanium", "turned", STEEL, shaft_of="weapon_motor_bell", **spin))
    P.append(part("arm_bearing", "bearing", bearing(ARM_BRG, ARM_R[1] - ARM_BRG[2]), "steel", "cots", STEEL, designation="683ZZ", stock="683ZZ 3 x 7 x 3",
                  rotates_with="fixed"))
    P.append(part("tail_bearing", "bearing", bearing(TAIL_BRG, MOT_WALL_X), "steel", "cots", STEEL, designation="681X", stock="681x 1.5 x 4 x 2",
                  rotates_with="fixed"))
    P.append(part("lock_pin", "locking_bar", cx(1.0, ARM_R[0] - 3, LOCK_LOBE[1] - 0.6, DY, DZ + LOCK_R), "steel", "cots", "#d23a2a",
                  label="2 mm silver steel locking pin", tethered=True))
    P.append({"id": "weapon_motor", "kind": "weapon_motor", "catalog": "brotherhobby_tc1404_3800kv__fixed",
              "at": [-WMX, DY, DZ], "rot": [0, 0, 0]})
    P.append({"id": "weapon_motor_bell", "kind": "other", "catalog": "brotherhobby_tc1404_3800kv__bell", "role": "rotor",
              "at": [-WMX - WXC, 0, 0], "rot": [0, 0, 0], **spin})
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
            F.append({"id": f"f_side_{side}{i}", "designation": "M2x20", "at": [-s * (XO - 2.4), y, z], "dir": [s, 0, 0],
                      "through": [f"pod_{side}", f"drum_arm_{side}"], "threads_into": "chassis", "tool": "hex1.3",
                      "removable": True, "head": "button"})
    for i, (y, z) in enumerate(motor_screws()[:2]):
        F.append({"id": f"f_wmot{i}", "designation": "M2x6", "at": [-MOT_WALL_X - MOT_WALL_T, y, z], "dir": [1, 0, 0],
                  "through": ["drum_arm_l"], "threads_into": "weapon_motor", "tool": "hex1.3", "removable": True,
                  "head": "button"})
    for i, (x, y) in enumerate(LID_SCREWS):
        top = ZL + LID_T + (0.8 if x > 10 and y > 19 else 0)
        F.append({"id": f"f_lid{i}", "designation": "M2x8", "at": [-x, y, top], "dir": [0, 0, -1], "through": ["lid"],
                  "threads_into": "chassis", "tool": "hex1.3", "removable": True, "head": "button"})
    for i, d in enumerate((SW_PITCH / 2, -SW_PITCH / 2)):
        F.append({"id": f"f_sw{i}", "designation": "M2x4", "at": [-SW_AT[0] - d, SW_AT[1], SW_SEAT + 0.51], "dir": [0, 0, -1],
                  "through": ["switch"], "threads_into": "lid", "tool": "hex1.3", "removable": True, "head": "button"})
    W = [("w_bat_sw", "battery.xt30", "switch.in", "power", 22), ("w_sw_rx", "switch.out", "rx_esc.bat", "power", 24),
         ("w_sw_wesc", "switch.out", "weapon_esc.bat", "power", 22), ("w_m1", "rx_esc.m1", "drive_l.terminals", "motor", 26),
         ("w_m2", "rx_esc.m2", "drive_r.terminals", "motor", 26), ("w_wsig", "rx_esc.wpn", "weapon_esc.rx", "signal", 28),
         ("w_servo", "rx_esc.wpn", "servo.signal", "signal", 28), ("w_phases", "weapon_esc.motor", "weapon_motor.phases", "motor", 24)]
    wires = [dict(zip(("id", "from", "to", "kind", "awg"), w), slack_mm=10) for w in W]
    wires[-1]["rotor_ok"] = ("the phase leads leave the fixed stator base inside the housing cup and run in the arm's "
                             "channel; they never pass the drum")
    wires[-2]["rotor_ok"] = "the servo lead passes under the lid's printed trough, whose floor and wall separate it from the arm"
    C = [("lid", "chassis", "screw", "lid screwed down on four printed columns; the wall tops locate it", None),
         ("drum_arm_l", "chassis", "screw", "arm tab bolted sideways through the tub side wall into the corner column", None),
         ("drum_arm_r", "chassis", "screw", "arm tab bolted sideways through the tub side wall into the corner column", None),
         ("pod_l", "drum_arm_l", "screw", "wheel pod posts clamped on the arm tab by the same three side screws", None),
         ("pod_r", "drum_arm_r", "screw", "wheel pod posts clamped on the arm tab by the same three side screws", None),
         ("weapon_motor", "drum_arm_l", "screw", "outrunner stator base bolted with M2 screws to the housing wall", None),
         ("bell_ring", "weapon_motor_bell", "press_fit", "aluminium ring pressed over the outrunner bell with retaining compound; it drives the drum", 0.05),
         ("bell_ring", "drum_seg_4", "press_fit", "aluminium ring pressed into the bell segment's bore with retaining compound", 0.05),
         ("drum_endcap", "weapon", "press_fit", "aluminium end cap pressed in the drum bore against the rod lobes, clamped by the rods", 0.05),
         ("drum_shaft", "drum_endcap", "press_fit", "end cap boss pressed on the 3 mm shaft with retaining compound", 0.02),
         ("drum_shaft", "weapon_motor_bell", "press_fit", "the shaft's 1.5 mm journal replaces the motor's own shaft, pressed in the bell", 0.02),
         ("drum_shaft", "arm_bearing", "shaft", "683ZZ inner race on the 3 mm shaft: the drum's outboard support", None),
         ("arm_bearing", "drum_arm_r", "press_fit", "683ZZ pressed into its seat in the right arm", 0.05),
         ("drum_shaft", "tail_bearing", "shaft", "681X inner race on the 1.5 mm journal behind the stator", None),
         ("tail_bearing", "drum_arm_l", "press_fit", "681X pressed into its seat in the housing wall, trapped by the motor base", 0.05),
         ("lock_pin", "drum_arm_r", "pin", "steel locking pin through the right arm into the end cap; tethered, fitted before handling", None),
         ("servo", "chassis", "interlock", "servo ears held in the slots of two printed posts, closed on top by the lid", None),
         ("sr_arm", "servo", "shaft", "self-righting arm pressed on the servo's output spline; the servo turns it", None),
         ("battery", "chassis", "interlock", "battery boxed by printed floor rails 0.25 mm per side, held down by the lid trough", None),
         ("rx_esc", "chassis", "interlock", "receiver board notched into two printed ribs (0.25 mm per side), held down by two lid posts", None),
         ("weapon_esc", "chassis", "interlock", "weapon ESC on edge between printed rails (0.15 mm per side), closed above by the receiver", None),
         ("switch", "lid", "screw", "switch ears seated in the lid recess and screwed down into two printed bosses", None)]
    stack = ["weapon", "hook_0", "drum_seg_1", "hook_1", "drum_seg_2", "hook_2", "drum_seg_3", "hook_3", "drum_seg_4"]
    for a, b in zip(stack, stack[1:]):
        C.append((a, b, "interlock", "face to face in the drum stack, clamped by the two M2 tie rods and their nuts", None))
    for i in (0, 1):
        C += [(f"tie_rod_{i}", h, "pin", "M2 tie rod through the plate's lug; it drives the hook plate in shear", None)
              for h in stack]
        C += [(f"tie_nut_{i}{e}", f"tie_rod_{i}", "press_fit", "M2 nut on the tie rod end, threadlocked, clamps the drum stack", None)
              for e in "lr"]
        C.append((f"tie_rod_{i}", "drum_endcap", "pin", "M2 tie rod through the end cap; the nut clamps the cap on the stack", None))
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
    return {"name": "recycler", "profile": "aws2025", "robot_type": "drum", "locomotion": "roller", "generator": "make_spec.py",
            "proven_design": {"robot": "Recycler 5 (AWS 65-67)", "source": "https://aws.fandom.com/wiki/Recycler"},
            "parts": P, "fasteners": F, "wires": wires, "connections": conns,
            "reference": [{"image": "reference/recycler.aws67.webp", "mask": "reference/recycler.aws67_mask.png",
                           "view": "iso", "approximate": True}],
            "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2}}


if __name__ == "__main__":
    out = HERE / "spec.json"
    out.write_text(json.dumps(build(), indent=1))
    print("wrote", out)
