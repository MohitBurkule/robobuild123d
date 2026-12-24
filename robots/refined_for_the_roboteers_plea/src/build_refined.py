"""Refined for the Roboteers Pleasure: parametric source of spec.json.  Run: python3 src/build_refined.py

Every length was solved from the reference photos (see camera_solve.py: ~20 matching points per photo, perspective camera).
Frame while authoring: x = robot's right, y = forward, z = height above the FLOOR; `G` moves it to the spec frame, whose
z = 0 is the wheel axle. Mechanism: a 9 g servo turns a 7 tooth pinion, which swings the 18 tooth gear + arm (one print)
about the cheek axle; a TC1404 outrunner on the LEFT of the arm head spins the beak saw directly."""
import math
import sys
from pathlib import Path

from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

OUT = Path(__file__).resolve().parents[1] / "spec.json"

# ---- masters ----------------------------------------------------------------------------------------------------------
WHEEL_R, WHEEL_W, WHEEL_IN, WHEEL_Y = 13.3, 10.5, 40.0, -36.6
G = -WHEEL_R
CLR, RUN = 0.2, 0.4                     # pocket / running clearance
WALL, SKIN = 1.4, 1.8                   # tub wall, plough skin
FLOOR = 2.5                             # underside of the tub above the floor
TUB_NOSE = 21.6                         # the tub stops here even where the plough cavity is deeper
NOSE_GAP, RIB_T, RIB_X = 0.2, 2.4, (-28.0, -15.0, 15.0, 28.0)   # plough ribs that lean on the tub nose
TOE = 14.0                              # the plough is solid this far back from the lip edge
DECK, DECK_T = 18.9, 2.0                # underside and thickness of the top plate
TOP = DECK + DECK_T
BACK, HW, HW_REAR = -48.7, 34.2, 38.5   # tub rear face, half widths beside the electronics and at the wheels
STEP_Y = -26.0                          # where the tub widens to HW_REAR
# plough: truncated pyramid (half width, y, z)
LIP, HIP, RIM = (33.6, 45.5, 0.15), (45.2, 25.2, 10.4), (36.3, 14.8, 25.7)
PL_BACK, PL_BOT = -22.6, 0.15
# gear train
MOD, PA, ZG, ZP, SHIFT, BACKLASH = 1.9, 25.0, 18, 7, 0.3, 0.25
AX_Y, AX_Z, GEAR_W = -12.0, 23.9, 12.0
CD = MOD * (ZG + ZP) / 2
PIN_Z = 11.7
PIN_Y = AX_Y + math.sqrt(CD ** 2 - (AX_Z - PIN_Z) ** 2)
CHEEK_IN = GEAR_W / 2 + RUN
CHEEK_T = 2.8
NUT_IN = 1.4                             # depth of the hex trap in the right cheek
CHEEK_OUT = CHEEK_IN + CHEEK_T
AXLE_D = 3.0
ARM_T, ARM_MAX = 8.0, 85.0
# weapon
SAW_Y, SAW_Z = -10.3, 104.0
SAW_T, MOTOR_L, BELL_R = 1.5, 12.0, 9.1
SAW_X = -(ARM_T / 2 + MOTOR_L + SAW_T / 2)
BASE_PCD, BELL_PCD = 9.0, 5.0
# bought parts
SERVO = (23.0, 12.0, 22.7)              # long, thick, deep; the output is SERVO_OUT from one end
SERVO_OUT, SERVO_EAR, SERVO_EAR_T, SERVO_EAR_Z = 5.9, 32.0, 2.5, 6.9
BAT = (36.0, 17.0, 11.0)
WESC = (22.0, 11.0, 4.0)
RXESC = (32.0, 19.0, 2.5)
SW = (11.8, 3.8, 4.0)
N10_HALF, N10_W, N10_H = 11.25, 12.0, 10.0
AXE_T, AXE_SWING = 2.0, 32.0
INS_R, INS_L, M2_CLR = 1.6, 3.0, 1.2
BOSS_R = 3.0
TAB_T = 2.0
# top plate screws
S1, S2, S3 = (34.1, -3.0), (36.0, -20.4), (33.6, -45.7)
BLACK, RED, WHITE = "#1b1c1f", "#d8261c", "#f1f1ec"


# ---- shape helpers -----------------------------------------------------------------------------------------------------
def place(s, at=(0, 0, 0), rot=(0, 0, 0)):
    return {"type": "place", "shape": s, "at": [round(float(v), 4) for v in at], "rot": list(rot)}


def block(x, y, z):
    """Axis-aligned box from (lo, hi) pairs."""
    return place({"type": "box", "size": [round(b - a, 4) for a, b in (x, y, z)]}, [(a + b) / 2 for a, b in (x, y, z)])


def tidy(pts):
    return [[round(float(a), 4), round(float(b), 4)] for a, b in pts]


def plan(pts, z):
    """x-y outline extruded over z = (lo, hi)."""
    return place({"type": "prism", "points": tidy(pts), "height": round(z[1] - z[0], 4)}, (0, 0, sum(z) / 2))


def side(pts, x):
    """y-z outline extruded over x = (lo, hi)."""
    return place({"type": "prism", "points": tidy((-z, y) for y, z in pts), "height": round(x[1] - x[0], 4)},
                 (sum(x) / 2, 0, 0), (0, 90, 0))


def front(pts, y):
    """x-z outline extruded over y = (lo, hi)."""
    return place({"type": "prism", "points": tidy(pts), "height": round(y[1] - y[0], 4)}, (0, sum(y) / 2, 0), (90, 0, 0))


def ring_pts(g):
    return list(g.exterior.coords)[:-1]


def soft(g, r):
    """Round every inside corner of a 2D outline to radius r (what a nozzle, a laser or a stress check wants)."""
    return g.buffer(r, quad_segs=6).buffer(-r, quad_segs=6).simplify(0.01)


def rod_x(r, x, y, z):
    return place({"type": "cylinder", "radius": r, "height": round(x[1] - x[0], 4)}, (sum(x) / 2, y, z), (0, 90, 0))


def rod_z(r, x, y, z):
    return place({"type": "cylinder", "radius": r, "height": round(z[1] - z[0], 4)}, (x, y, sum(z) / 2))


def union(*i):
    return {"type": "union", "items": list(i)}


def meet(*i):
    return {"type": "intersect", "items": list(i)}


def cut(base, *c):
    return {"type": "subtract", "base": base, "cut": list(c)}


def both(f):
    """[f(right), f(left)] for a feature written once with a side sign."""
    return [f(1), f(-1)]


def span(s, a, b):
    return tuple(sorted((s * a, s * b)))


def gear(z, shift, phase, add, n_flank=4):
    """Involute outline (y, z about the gear centre); `phase` = angle of one tooth centre."""
    pa, rp = math.radians(PA), MOD * z / 2
    rb, ra, rf = rp * math.cos(pa), rp + MOD * (add + shift), rp - MOD * (1.2 - shift)
    inv = lambda a: math.tan(a) - a
    half_p = (math.pi / 2 + 2 * shift * math.tan(pa) - BACKLASH / MOD) / z
    r0 = max(rb, rf + 0.3)
    rs = [r0 + (ra - r0) * i / n_flank for i in range(n_flank + 1)]
    half = [half_p + inv(pa) - inv(math.acos(min(1.0, rb / r))) for r in rs]
    out = []
    for k in range(z):
        c = phase + 2 * math.pi * k / z
        out.append((rf, c - half[0]))
        out += [(r, c - h) for r, h in zip(rs, half)]
        out += [(r, c + h) for r, h in zip(rs[::-1], half[::-1])]
        out.append((rf, c + half[0]))
    return [(r * math.cos(a), r * math.sin(a)) for r, a in out], ra


def smooth(pts, n=3):
    """Closed Catmull-Rom sampling of a traced organic outline."""
    m, out = len(pts), []
    for i in range(m):
        a, b, c, d = (pts[(i + k - 1) % m] for k in range(4))
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t
                                    + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3) for q in (0, 1)))
    return out


# ---- organic outlines traced from aws74 through the solved camera (y, z) ------------------------------------------------
# param: organic arm and beak saw outlines back-projected from the photo
ARM_EDGE = [(-6.9, 40), (-7.4, 46), (-10.2, 57.5), (-13.2, 70), (-13.0, 79), (-10.1, 88), (-4.5, 96.5), (-15.5, 96.5),
            (-22.5, 91.0), (-28.5, 88), (-35.5, 87.2), (-37.4, 85), (-36.2, 79.2), (-29, 77.2), (-25.8, 73.5), (-25.6, 66),
            (-24.1, 52.4), (-20.5, 42), (-19, 36), (-9, 34)]
SAW = [(3.4, 105.0), (0.1, 108.9), (-6.3, 110.3), (-12.2, 110.6), (-14.0, 112.8), (-16.0, 110.4),
       (-16.7, 107.4), (-19.2, 106.9), (-19.0, 104.7), (-16.9, 103.2), (-19.0, 99.4), (-16.5, 97.6),
       (-13.6, 97.5), (-12.9, 94.7), (-10.5, 95.3), (-7.2, 97.3), (-4.5, 101.4), (-1.1, 104.7)]
# the axe fit of aws76, traced with the arm swung AXE_SWING forward of rest
AXE_ARM = [(9.4, 46.0), (27.4, 76.5), (36.9, 89.6), (43.5, 96.0), (40.5, 98.6), (33.7, 98.0), (28.5, 90.5), (12.9, 69.5), (6.6, 60.9),
           (-1.8, 44.2), (-9.0, 30.0), (4.0, 28.0)]
AXE_BLADE = [(52.4, 84.2), (53.3, 85.2), (40.0, 98.1), (36.4, 97.7), (29.6, 87.0), (31.7, 85.5), (34.5, 89.8), (37.3, 90.3)]
AXE_BOLTS = [(35.0, 94.2), (31.9, 88.3)]
# tooth lengths trimmed by up to 1.5 mm so the saw balances with its beak slot
SAW_SLOT = [(-1.0, 107.1), (0.0, 106.8)]     # the see-through slot in the beak; also takes the lock pin
# param: end


# ---- parts -------------------------------------------------------------------------------------------------------------
def slope_y(z, inset=0.0):
    """y of the plough's front face at height z, moved inward (normal to the face) by `inset`."""
    run = (LIP[1] - RIM[1]) / (RIM[2] - LIP[2])
    return RIM[1] + (RIM[2] - z) * run - inset * math.hypot(1, run)


def flank_x(z, inset=0.0):
    """Half width of the plough's sloping flank at height z >= the hip."""
    run = (HIP[0] - RIM[0]) / (RIM[2] - HIP[2])
    return min(HIP[0] - inset, RIM[0] + (RIM[2] - z) * run - inset * math.hypot(1, run))


def corner(half_x, y, inset):
    """Plan outline of the pyramid's corner chamfer line through lip and hip, moved in by `inset`."""
    dx, dy = HIP[0] - LIP[0], LIP[1] - HIP[1]
    k = inset * (math.hypot(dx, dy) - dy) / dx
    j = inset * (math.hypot(dx, dy) - dx) / dy
    return (HIP[0] - inset, HIP[1] - k), (LIP[0] - j, LIP[1] - inset)


def pyramid(inset, z, back):
    """The plough's outer envelope moved inward by `inset`: side slope x flank slope x plan chamfer."""
    lo, hi = z
    (cx, cy), (lx, ly) = corner(HIP[0], HIP[1], inset)
    prof = side([(back, lo), (slope_y(lo, inset), lo), (slope_y(hi, inset), hi), (back, hi)], (-HIP[0], HIP[0]))
    fl = [(flank_x(HIP[2], inset), HIP[2]), (flank_x(hi, inset), hi)]
    cross = front([(HIP[0] - inset, lo), *fl, *((-x, zz) for x, zz in fl[::-1]), (-HIP[0] + inset, lo)], (back, LIP[1] + 1))
    # corner facets lean in with height: hull of the chamfer edge at the hip and the rim corner
    outline = plan([(cx, back), (cx, cy), (lx, ly), (-lx, ly), (-cx, cy), (-cx, back)], z)
    return meet(prof, cross, outline)


NOTCH_HW, NOTCH_LOW, NOTCH_R = 8.0, 18.2, 5.6       # PHOTO aws76: round scallop just wide enough for the arm, at its bottom and its root radius
NOTCH_OUT = unary_union([Point(0, NOTCH_LOW + NOTCH_R).buffer(NOTCH_R, quad_segs=6),
                         Polygon([(-NOTCH_R, NOTCH_LOW + NOTCH_R), (NOTCH_R, NOTCH_LOW + NOTCH_R), (NOTCH_HW, RIM[2] + 1), (-NOTCH_HW, RIM[2] + 1)])])
TAPE_T, TAPE_Z = 0.1, (1.2, 11.5)       # PHOTO: clear packing tape on the lower part of the plough's face
LAND = 1.2                              # flat land left where a horizontal cut meets a sloping skin


def plough():
    rim_y = slope_y(RIM[2]) - 2.0
    shell = cut(meet(pyramid(0, (PL_BOT, RIM[2]), PL_BACK), block((-60, 60), (PL_BACK - 1, slope_y(1.0)), (-1, 40))),
                block((-60, 60), (PL_BACK - 1, LIP[1] - 9), (-1, 0.8)),                   # flanks clear the floor, the lip skids
                pyramid(SKIN, (PL_BOT - 1, RIM[2] + 1), PL_BACK - 1),
                block((-60, 60), (PL_BACK - 1, rim_y - 0.01), (TOP + 0.3, 40)),          # flank rims end at the plate
                block((LAND - flank_x(DECK), flank_x(DECK) - LAND), (PL_BACK - 1, S2[1] + 8), (DECK - 1.5, 40)),
                block((LAND - flank_x(TOP + .3), flank_x(TOP + .3) - LAND), (PL_BACK - 1, rim_y - .01), (DECK, 40)),
                block((-8, 8), (0, slope_y(17) - LAND), (14, 40)),                       # no knife edges where a cut meets a slope
                side([(S2[1] + 11, TOP + .4), (S2[1] + 7.2, DECK), (PL_BACK - 1, DECK), (PL_BACK - 1, 40), (S2[1] + 11, 40)], (-60, 60)))
    notch = side([(0, 16), (40, 16), (40, 40), (0, 40)], (-12, 12))
    scallop = front(ring_pts(NOTCH_OUT), (0, 40))
    tab = both(lambda s: cut(block(span(s, S2[0] - 2.65, flank_x(DECK) - .4), (S2[1] - 3.1, S2[1] + 3.1), (DECK - TAB_T, DECK)),
                             rod_z(M2_CLR, s * S2[0], S2[1], (DECK - 4, DECK + 1))))
    # ribs fill the hollow in front of the tub, so a hit on the lip goes into the tub nose instead of bending the skin
    ribs = [meet(pyramid(SKIN - 0.4, (0.8, RIM[2]), PL_BACK),
                 block((x - RIB_T / 2, x + RIB_T / 2), (TUB_NOSE + NOSE_GAP, LIP[1]), (0.8, DECK - 1))) for x in RIB_X]
    ribs.append(meet(pyramid(SKIN - 0.4, (0.8, RIM[2]), PL_BACK), block((-60, 60), (LIP[1] - TOE, LIP[1]), (0.8, DECK - 1))))
    return cut(union(shell, *tab, *ribs), meet(notch, scallop))


def tape():
    """Band of clear packing tape on the plough's front face, cut along its corner chamfers."""
    (z0, z1), run = TAPE_Z, (LIP[1] - RIM[1]) / (RIM[2] - LIP[2])
    skin = side([(slope_y(z0), z0), (slope_y(z1), z1), (slope_y(z1, -TAPE_T), z1), (slope_y(z0, -TAPE_T), z0)], (-HIP[0], HIP[0]))
    k = (HIP[0] - LIP[0]) / (LIP[1] - HIP[1])                                # the face widens upwards along the chamfer
    w = [LIP[0] + (LIP[1] - slope_y(z)) * k - LAND for z in TAPE_Z]
    return meet(skin, front([(w[0], z0), (w[1], z1), (-w[1], z1), (-w[0], z0)], (0, LIP[1] + 1)))


def tub_outline(inset, z):
    a, b = HW - inset, HW_REAR - inset
    y1 = 24.0
    return plan([(a, y1), (a, STEP_Y - inset), (b, STEP_Y - inset), (b, BACK + inset), (-b, BACK + inset),
                 (-b, STEP_Y - inset), (-a, STEP_Y - inset), (-a, y1)], z)


def tub_front(inset, z):
    """Half space behind the plough's front skin (RUN clear of it)."""
    k = SKIN + RUN + inset
    return side([(BACK - 1, z[0]), (slope_y(z[0], k), z[0]), (slope_y(z[1], k), z[1]), (BACK - 1, z[1])], (-60, 60))


GEAR_BACK = AX_Y - MOD * (ZG / 2 + 0.8) - 1.0


FIL = 1.6                               # leg of the 45 degree fillets at loaded inside corners


def post(s, at, wall_x, z, y_max=99):
    """Screw post grown out of a side wall, blended into it with 1.2 mm radii."""
    x, y = at
    root = Polygon([(wall_x - WALL - .4, y - 9), (wall_x - .1, y - 9), (wall_x - .1, y + 9), (wall_x - WALL - .4, y + 9)])
    neck = Polygon([(x, y - BOSS_R), (wall_x - .1, y - BOSS_R), (wall_x - .1, y + BOSS_R), (x, y + BOSS_R)])
    g = soft(unary_union([Point(x, y).buffer(BOSS_R, quad_segs=8), root, neck]), 1.2)
    g = g.intersection(Polygon([(0, max(y - 6, BACK + .1)), (99, max(y - 6, BACK + .1)), (99, min(y + 6, y_max)), (0, min(y + 6, y_max))]))
    return plan([(s * a, b) for a, b in ring_pts(g)[::int(s)]], z)


def chassis():
    zi = FLOOR + WALL
    full = (FLOOR, DECK)
    shell = cut(meet(tub_outline(0, full), tub_front(0, full), block((-60, 60), (BACK, TUB_NOSE), full)),
                meet(tub_outline(WALL, (zi, DECK + 1)), tub_front(WALL, (zi, DECK + 1)),
                     block((-60, 60), (BACK, TUB_NOSE - WALL), (zi, DECK + 1))),
                block((WALL - HW, HW - WALL), (10, slope_y(DECK, SKIN + RUN) - LAND), (DECK - 2, DECK + 1)))
    top = AX_Z + 5.0
    cheek = both(lambda s: union(side([(PIN_Y - 9.5, zi - .1), (PIN_Y - 9.5, TOP), (AX_Y + 5, top - 1), (AX_Y + 2.5, top),
                                       (AX_Y - 2.5, top), (AX_Y - 5, top - 1), (AX_Y - 11, TOP), (AX_Y - 11, zi - .1)],
                                      span(s, CHEEK_IN, CHEEK_OUT))))
    cheek[1] = cut(cheek[1], block((-CHEEK_OUT - 1, -CHEEK_IN - 1.2), (SERVO_AT[1] - SERVO[0] / 2 - CLR, 40), (zi - 1, 40)))
    lid_boss = both(lambda s: union(post(s, S1, HW, (DECK - 6.3, DECK)), post(s, S3, HW_REAR, (FLOOR, DECK), WHEEL_Y - N10_W / 2 - CLR)))
    # 45 degree fillets where the side walls meet the floor
    lid_boss += both(lambda s: union(front([(s * (HW - WALL + .1), zi - .1), (s * (HW - WALL + .1), zi + FIL), (s * (HW - WALL - FIL), zi - .1)], (WESC_AT[1] + WESC[1] / 2 + .5, 20)),
                                     front([(s * (HW_REAR - WALL + .1), zi - .1), (s * (HW_REAR - WALL + .1), zi + FIL), (s * (HW_REAR - WALL - FIL), zi - .1)], (BACK + .2, STEP_Y - .2))))
    post_z = (FLOOR, DECK - TAB_T)
    ear = both(lambda s: union(rod_z(BOSS_R, s * S2[0], S2[1], post_z),
                               block(span(s, HW - WALL, S2[0]), (S2[1] - BOSS_R, S2[1] + BOSS_R), post_z)))
    # walls that keep wires out of the gear slot
    slot = both(lambda s: block(span(s, CHEEK_IN, CHEEK_IN + 1.2), (GEAR_BACK, 23), (zi - .1, DECK - .3)))
    slot.append(block((-CHEEK_IN - 1.2, CHEEK_IN + 1.2), (GEAR_BACK - 1.2, GEAR_BACK), (zi - .1, DECK - .3)))
    # drive motors: two ribs each, the front plate butts on the side wall
    my, mz = WHEEL_Y, WHEEL_R
    mx1 = HW_REAR - WALL
    mx0 = mx1 - N10_HALF - 13.0
    ribs = both(lambda s: union(
        block(span(s, mx0 + 5.7, HW_REAR - .1), (my + N10_W / 2 + CLR, my + N10_W / 2 + CLR + 1.4), (zi - .1, mz - 1.5)),
        block(span(s, mx0 + 5.7, mx1 - 9), (my - N10_W / 2 - CLR - 1.4, my - N10_W / 2 - CLR), (zi - .1, DECK - 1)),
        block(span(s, mx0 - CLR - 1.4, mx0 - CLR), (my - 6, my - 2.5), (zi - .1, DECK - 3)),
        block(span(s, mx0 + 5.7, mx1 - 5), (my - 5, my + 5), (zi - .1, mz - N10_H / 2 - .05))))
    # battery bay on the right, servo cradle and weapon ESC bay on the left
    bx, by = BAT_AT[0], BAT_AT[1]
    bay = [block((bx - BAT[1] / 2 - CLR - 1.2, bx - BAT[1] / 2 - CLR), (by - 14, by + 14), (zi - .1, 12)),
           *(block((bx + BAT[1] / 2 + CLR, bx + BAT[1] / 2 + CLR + 1.2), (by + d - 4, by + d + 4), (zi - .1, 12)) for d in (-11, 11)),
           block((bx + 2, bx + 8), (by + BAT[0] / 2 + CLR, by + BAT[0] / 2 + CLR + 1.2), (zi - .1, 12))]
    sx, sy = SERVO_AT[0], SERVO_AT[1]
    ear_x = sx + SERVO_EAR_Z
    ew = SERVO_EAR_T / 2 + CLR
    bed = PIN_Z - SERVO[1] / 2 - .05
    cradle = [block((sx - 9, sx + 9), (sy - 9, sy + 9), (zi - .1, bed)),
              *(block(span(1, *x), y, (zi - .1, PIN_Z + 4)) for x in ((ear_x - ew - 1.4, ear_x - ew),)
                for y in ((sy - 16, sy - SERVO[0] / 2 - CLR), (sy + SERVO[0] / 2 + CLR, sy + 16.2)))]
    wx, wy = WESC_AT[0], WESC_AT[1]
    ebay = [block((wx - 9, wx + 9), (wy + d - .6, wy + d + .6), (zi - .1, zi + 4)) for d in both(lambda s: s * (WESC[1] / 2 + CLR + .6))]
    ebay += [block((wx + d - .6, wx + d + .6), (wy - 6, wy - 2.6) if d > 0 else (wy - 1.4, wy + 1.4), (zi - .1, zi + 4)) for d in both(lambda s: s * (WESC[0] / 2 + .15 + .6))]
    # switch pocket in the middle of the rear wall, slider through the floor
    s0 = BACK + WALL
    sw = [block(span(s, SW[0] / 2 + CLR, SW[0] / 2 + CLR + 1.4), (s0 - .1, s0 + SW[1] + .3), (zi - .1, zi + SW[2] + 1)) for s in (1, -1)]
    sw.append(block((-SW[0] / 2 - 1.6, SW[0] / 2 + 1.6), (s0 + SW[1] + .3, s0 + SW[1] + 1.5), (zi - .1, zi + SW[2])))
    # shelf the rear fork's flange is clamped on
    shelf = both(lambda s: block(span(s, 6.5, 9.5), (s0 - .1, s0 + 6.5), (DECK - 4.6, DECK - 2.6)))
    solid = union(shell, *cheek, *lid_boss, *ear, *ribs, *bay, *cradle, *ebay, *sw, *shelf, *(meet(w, tub_front(0, full)) for w in slot))
    trap = place({"type": "prism", "points": tidy((5.6 / math.sqrt(3) * math.cos(math.radians(60 * k + 30)), 5.6 / math.sqrt(3) * math.sin(math.radians(60 * k + 30)))
                                                  for k in range(6)), "height": 4}, (CHEEK_OUT - NUT_IN + 2, AX_Y, AX_Z), (0, 90, 0))
    holes = [trap, rod_x(AXLE_D / 2 + .1, (-CHEEK_OUT - 1, CHEEK_OUT + 1), AX_Y, AX_Z),
             block((-GEAR_W / 2 - RUN, GEAR_W / 2 + RUN), (GEAR_BACK, 40), (FLOOR + WALL, 40)),
             block((-GEAR_W / 2 - RUN, GEAR_W / 2 + RUN), (PIN_Y - 7.5, PIN_Y + 7.5), (0, zi + 1)),
             rod_x(4.2, (-CHEEK_OUT - 1, -CHEEK_IN + 1), PIN_Y, PIN_Z),
             block((-CHEEK_OUT - 1, -CHEEK_IN + 1), (PIN_Y - 4.2, PIN_Y + 4.2), (PIN_Z, DECK + 1)),   # servo and pinion drop in from above
             *(rod_x(2.1, x, PIN_Y, PIN_Z) for x in ((CHEEK_IN - 1, CHEEK_OUT + 1), (HW - WALL - .5, HW + 1))),
             block((CHEEK_OUT, HW - WALL - FIL), (PIN_Y - 2.1, PIN_Y + 2.1), (PIN_Z - 2.1, DECK + 1)),                      # driver path to the pinion screw
             block((ear_x - ew, ear_x + ew), (SERVO_AT[1], 40), (bed, DECK + 1)),
             block((-3.5, 3.5), (s0 + SW[1] / 2 - 1, s0 + SW[1] / 2 + 1), (0, zi + .1))]
    for s in (1, -1):
        holes += [block(span(s, HW - WALL - 1, S2[0]), (S2[1] - 3.3, S2[1] + 3.3), (DECK - TAB_T - .02, DECK + 1)),
                  rod_x(2.4, span(s, HW_REAR - WALL - 1, HW_REAR + 1), my, mz),
                  block(span(s, HW_REAR - WALL - 1, HW_REAR + 1), (my - 2.4, my + 2.4), (mz, DECK + 1)),     # motor boss drops in from above
                  rod_z(INS_R, s * S2[0], S2[1], (DECK - TAB_T - INS_L - 2, DECK)),
                  *(rod_z(INS_R, s * p[0], p[1], (DECK - INS_L - 2, DECK + 1)) for p in (S1, S3))]
    return cut(solid, *holes)


def lid():
    ear_y = (S2[1] - 5.0, S2[1] + 6.5)
    front_y = slope_y(RIM[2]) - 2.0 - RUN
    w = flank_x(TOP, SKIN + .2)
    e = S2[0] + 4.5
    r = HW_REAR
    half = [(w, front_y), (w, ear_y[1]), (e, ear_y[1] - 3), (e, ear_y[0]), (r, ear_y[0] - 1), (r, BACK)]
    ow, wy = CHEEK_OUT + RUN, 6.0
    gap2 = [(ow, 40), (ow, AX_Y + wy), (CHEEK_OUT + 3, AX_Y + wy), (CHEEK_OUT + 3, AX_Y - wy), (ow, AX_Y - wy), (ow, GEAR_BACK),
            (-ow, GEAR_BACK), (-ow, AX_Y - wy), (-CHEEK_OUT - 3, AX_Y - wy), (-CHEEK_OUT - 3, AX_Y + wy), (-ow, AX_Y + wy), (-ow, 40)]
    plate = plan(ring_pts(soft(Polygon(half + [(-x, y) for x, y in half[::-1]]).difference(Polygon(gap2)), 1.2)), (DECK, TOP))
    slots = [place({"type": "box", "size": [12.5, 2.6, 6]}, (s * 23, 8 - 7.0 * k, DECK + 1), (0, 0, s * 20))
             for s in (1, -1) for k in range(4)]
    fork = [block((-8.2, 8.2), (FORK_Y - 2.2, FORK_Y + 2.2), (DECK - 1, TOP + 1))]
    holes = [rod_z(M2_CLR, s * p[0], p[1], (DECK - 1, TOP + 1)) for s in (1, -1) for p in (S1, S2, S3)]
    # ribs that hold down the board on the battery, the servo and the motors
    gap = DECK - (BAT_AT[2] + BAT[2] / 2 + RXESC[2] + .05)
    ribs = [block((BAT_AT[0] - 1, BAT_AT[0] + 1), (BAT_AT[1] - 13, BAT_AT[1] + 13), (DECK - gap + .05, DECK + .1)),
            block((SERVO_AT[0] - 1, SERVO_AT[0] + 1), (SERVO_AT[1] - 8, SERVO_AT[1] + 8), (PIN_Z + SERVO[1] / 2 + .05, DECK + .1))]
    bx, by, bz = BAT_AT
    rx_lo = bz + BAT[2] / 2 + .3
    ribs += [block((bx + d - 3, bx + d + 3), y, (rx_lo, DECK + .1)) for d in (0,)
             for y in ((by + 16.15, by + 17.35),)]
    ribs += [block(x, (by + d - 3, by + d + 3), (rx_lo, DECK + .1)) for d, x in ((-4, (bx + 9.65, bx + 10.85)), (-9, (bx - 10.85, bx - 9.65)), (9, (bx - 10.85, bx - 9.65)))]
    ribs += both(lambda s: block(span(s, 27, 33), (WHEEL_Y - 3, WHEEL_Y + 3), (WHEEL_R + N10_H / 2 + .1, DECK + .1)))      # gearboxes
    ribs.append(block((WESC_AT[0] - 1, WESC_AT[0] + 1), (WESC_AT[1] - 4, WESC_AT[1] + 4), (WESC_AT[2] + WESC[2] / 2 + .1, DECK + .1)))
    return cut(union(cut(plate, *slots), *ribs), *fork, *holes)


FORK_Y = BACK + WALL + 3.6
SERVO_AT = (-(CHEEK_IN + 1.2 + .3) - SERVO[2] / 2, PIN_Y - (SERVO[0] / 2 - SERVO_OUT), PIN_Z)
BAT_AT = (CHEEK_OUT + 2.8 + BAT[1] / 2, -10.8, FLOOR + WALL + BAT[2] / 2 + .05)
WESC_AT = (-21.0, -20.5, FLOOR + WALL + WESC[2] / 2 + .05)
WESC_PADS = {"bat": [-WESC[0] / 2 + 1, -3, WESC[2] / 2], "rx": [-WESC[0] / 2 + 1, 3, WESC[2] / 2],   # leads soldered on the pads of the top face
             "motor": [WESC[0] / 2 - 1, 0, WESC[2] / 2]}
SW_AT = (0, BACK + WALL + SW[1] / 2 + .1, FLOOR + WALL + SW[2] / 2)


def fork():
    base = block((-9.3, 9.3), (BACK + WALL + .2, BACK + WALL + 6.6), (DECK - 2.5, DECK - .05))
    yoke = block((-7.9, 7.9), (FORK_Y - 1.9, FORK_Y + 1.9), (DECK - 1, TOP + 6))
    u = place({"type": "cylinder", "radius": 4.6, "height": 8}, (0, FORK_Y, TOP + 6), (90, 0, 0))
    keeper = block((-2, 2), (BACK + WALL + .4, BACK + WALL + SW[1]), (FLOOR + WALL + SW[2] + .1, DECK - 2.4))    # holds the switch down
    return union(base, keeper, cut(yoke, u))


LEAD_BAY = 2.6
LEAD_X = -ARM_T / 2 - LEAD_BAY / 2


def via(*pts):
    return [[x, y, round(z + G, 3)] for x, y, z in pts]


# signal and motor wires cross from right to left behind the gear, between the two drive motors
CROSS = ((11.0, -28.4, 17.0), (10.5, -38.5, 13), (-9.5, -38.5, 13))
ROUND = ((31.2, 2, 17.2), (31.2, -28.2, 17.2))
WIRE_KW = {"w_saw": {"slack_mm": 60, "external": True, "slip_ring": True,
                     "via": via((-10.8, -14.5, 17), (-10.8, -18, 26), (LEAD_X - 3, -26, 38), (LEAD_X, -20, 50), (LEAD_X, -20, 75), (LEAD_X, -15, 90)),
                     "exposed_reason": "the real robot runs the three motor leads down the outside of the arm under a heat-shrink sleeve (photo aws74)",
                     "rotor_ok": "the leads are tied to the arm and swing with it through 85 degrees; the free loop behind the gear takes the travel",
                     "strain_relief": "heat-shrink sleeve round the arm and leads"},
           "w_bat_sw": {"via": via((30, -29.5, 15.9), (18, -29.5, 15.9), (9.5, -31.5, 9))},
           "w_sw_rx": {"via": via((8, -34, 14), (18, -28.4, 17.8))},
           "w_dl": {"via": via(CROSS[1], CROSS[2])},
           "w_servo": {"via": via(*ROUND, *CROSS, (-9.5, -28, 12), (-15, -14.8, 12))},
           "w_sig": {"via": via(*ROUND, *CROSS, (-22, -28.2, 12))}}


def phases():
    d = math.atan2(PIN_Z - AX_Z, PIN_Y - AX_Y)
    return d + math.pi / ZG, d + math.pi      # a gear gap and a pinion tooth on the centre line


def arm():
    teeth, _ = gear(ZG, -SHIFT, phases()[0], 1.1)
    wheel = side([(AX_Y + a, AX_Z + b) for a, b in teeth], (-GEAR_W / 2, GEAR_W / 2))
    outline = unary_union([Polygon(smooth(ARM_EDGE)), Polygon([(-19, 23), (-6, 23), (-6.9, 42), (-20.5, 42)]),
                           Point(SAW_Y, SAW_Z).buffer(BELL_R, quad_segs=12), Point(LOCK).buffer(LOCK_R + 1.6),
                           Polygon([(LOCK[0], LOCK[1] + 2.4), (LOCK[0], LOCK[1] - 2.4), (SAW_Y, SAW_Z - 4), (SAW_Y, SAW_Z + 5)])])
    bar = side(ring_pts(soft(outline, 1.5)), (-ARM_T / 2, ARM_T / 2))
    thrust = rod_x(4.5, (-CHEEK_IN + .08, CHEEK_IN - .08), AX_Y, AX_Z)
    holes = [rod_x(AXLE_D / 2 + .15, (-20, 20), AX_Y, AX_Z)]
    for y, z in base_holes():
        holes += [rod_x(M2_CLR, (-20, 20), y, z), rod_x(2.1, (ARM_T / 2 - 1.7, 20), y, z)]
    holes.append(cut(rod_x(BELL_R + 1, (-ARM_T, -ARM_T / 2 + .4), SAW_Y, SAW_Z), rod_x(6.3, (-ARM_T - 1, 0), SAW_Y, SAW_Z)))   # room for the bell to spin
    holes.append(rod_x(1.6, (-20, ARM_T / 2 - 2), SAW_Y, SAW_Z))              # rear shaft stub
    holes.append(rod_x(LOCK_R + .1, (-20, ARM_T / 2 - 2), *LOCK))
    return cut(union(wheel, bar, thrust), *holes)


LOCK, LOCK_R = (-0.5, 106.7), 0.75


def ring(pcd, n=4, phase=45):
    return [(SAW_Y + pcd / 2 * math.cos(math.radians(phase + 360 / n * k)),
             SAW_Z + pcd / 2 * math.sin(math.radians(phase + 360 / n * k))) for k in range(n)]


def axe_arm():
    a = math.radians(AXE_SWING)
    teeth, _ = gear(ZG, -SHIFT, phases()[0] - a, 1.1)
    # the root is relieved where the pinion passes as the arm comes down, so only gear teeth reach it
    tip = Point(PIN_Y, PIN_Z).buffer(gear(ZP, SHIFT, 0, 0.8)[1] + RUN)
    swept = unary_union([rotate(tip, d, origin=(AX_Y, AX_Z)) for d in range(0, int(ARM_MAX - AXE_SWING) + 4, 2)])
    bar = side(ring_pts(soft(Polygon(AXE_ARM).difference(swept), 1.5)), (-ARM_T / 2, ARM_T / 2))
    face = -ARM_T / 2
    return cut(union(side([(AX_Y + y, AX_Z + z) for y, z in teeth], (-GEAR_W / 2, GEAR_W / 2)), bar,
                     rod_x(4.5, (-CHEEK_IN + .08, CHEEK_IN - .08), AX_Y, AX_Z)),
               rod_x(AXLE_D / 2 + .15, (-20, 20), AX_Y, AX_Z),
               *(rod_x(INS_R, (face - 1, face + INS_L + 1.5), *p) for p in AXE_BOLTS))


def blade():
    return cut(side(ring_pts(soft(unary_union([Polygon(AXE_BLADE), LineString(AXE_BOLTS).buffer(M2_CLR + 1.9)]), .5)), (-ARM_T / 2 - AXE_T, -ARM_T / 2)), *(rod_x(M2_CLR, (-20, 0), *p) for p in AXE_BOLTS))


def base_holes():
    return ring(BASE_PCD)


def saw():
    """Own frame: x = -world z, y = world y about the spin axis; rotated 90 deg about y in the spec."""
    loc = lambda y, z: (-(z - SAW_Z), y - SAW_Y)
    holes = [place({"type": "cylinder", "radius": r, "height": 4}, (*loc(y, z), 0))
             for y, z, r in [(SAW_Y, SAW_Z, 1.0), *((a, b, 1.1) for a, b in ring(BELL_PCD))]]
    a, b = (loc(*p) for p in SAW_SLOT)
    sl = math.hypot(b[0] - a[0], b[1] - a[1])
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    q = LOCK_R + .15
    cap = [(e * sl / 2 + q * math.cos(math.radians(t)), q * math.sin(math.radians(t)))
           for e, t0 in ((1, -90), (-1, 90)) for t in range(t0, t0 + 181, 15)]
    slot = [place({"type": "prism", "points": tidy(cap), "height": 4}, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), (0, 0, ang))]
    outline = {"type": "prism", "points": tidy(loc(*p) for p in ring_pts(soft(Polygon(SAW), .5).buffer(-.4, quad_segs=3).buffer(.4, quad_segs=3).simplify(.01))), "height": SAW_T}
    return cut(outline, *slot, *holes)


def pinion(swing=0.0):
    teeth, _ = gear(ZP, SHIFT, phases()[1] + math.radians(swing * ZG / ZP), 0.8)
    return cut(union(side([(PIN_Y + a, PIN_Z + b) for a, b in teeth], (-GEAR_W / 2 + .5, GEAR_W / 2 - .5)),
                     rod_x(3.8, (-CHEEK_IN - 1.45, 0), PIN_Y, PIN_Z)),
               rod_x(1.1, (-20, 20), PIN_Y, PIN_Z), rod_x(2.1, (GEAR_W / 2 - 3, 20), PIN_Y, PIN_Z))


def sleeve():
    """Heat-shrink that holds the three motor leads on the arm."""
    band = Polygon([(-5, 53.5), (-9, 73), (-32, 70), (-30, 51.5)])
    edge = Polygon(smooth(ARM_EDGE))
    t = ARM_T / 2
    out = edge.buffer(1.2, join_style=2).intersection(band).simplify(.05)
    leads = side([(-15, 40), (-23.5, 40), (-23.5, 80), (-15, 80)], (-t - LEAD_BAY, 0))
    return cut(side(list(out.exterior.coords)[:-1], (-t - LEAD_BAY - 1.2, t + 1.2)), side(smooth(ARM_EDGE), (-t, t)), leads)


def wheel():
    """Own frame, centre at the origin, axle along x."""
    w = WHEEL_W / 2
    tyre = {"type": "revolve", "profile": [[9.2, -w], [WHEEL_R - 1.6, -w], [WHEEL_R - .7, -w + 1], [WHEEL_R - .7, w - 1], [WHEEL_R - 1.6, w], [9.2, w]]}
    disc = {"type": "cylinder", "radius": 9.4, "height": 3.0}
    hub = {"type": "cylinder", "radius": 3.6, "height": WHEEL_W}
    rib = [place({"type": "box", "size": [1.2, 1.1, WHEEL_W - 2]}, ((WHEEL_R - .6) * math.cos(a), (WHEEL_R - .6) * math.sin(a), 0), (0, 0, math.degrees(a)))
           for a in (2 * math.pi * k / 30 for k in range(30))]
    seg = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
           for r, angs in ((8.2, range(-38, 39, 19)), (5.2, range(30, -31, -20))) for a in angs]
    win = [place({"type": "prism", "points": tidy(seg), "height": 4}, (0, 0, 0), (0, 0, 120 * k)) for k in range(3)]
    bore = cut({"type": "cylinder", "radius": 1.475, "height": 30}, place({"type": "box", "size": [4, 1, 30]}, (0, 1.525, 0)))
    return place(cut(union(tyre, cut(disc, *win), hub, *rib), bore), (0, 0, 0), (0, 90, 0))


# ---- spec --------------------------------------------------------------------------------------------------------------
# the loaded inside corners (screw posts to wall, wall to floor) are blended in the geometry; these are what is left
SHARP_OK = {
    "chassis": "screw posts and the wall-to-floor corners carry blends; the corners left are the roots of bay ribs, gear cheeks and shelves, which stand on the floor and are pressed between floor and top plate, so they load in compression, not in peel",
    "lid": "hold-down ribs meet the flat plate under compression only: they push down on the battery, board, servo and motors",
    "plough": "the tab is clamped flat between the top plate and the tub post by the screw, so its root cannot bend",
    "arm": "0.3 mm high thrust face round the axle and the counterbore floors under the motor screws; both are pressed flat, never pulled open",
    "pinion": "step between hub and teeth and the counterbore floor of the M2 screw; the screw keeps the step in compression",
}

SEEN = "photos aws73 and aws74 show the electronics through the slots of the real top plate; the plate still covers them against direct hits"


def spec(swinging=False, axe=False):
    P, F = [], []

    def made(i, kind, shape, color, up, label, material="nylon", process="fdm", at=(0, 0, 0), **kw):
        if i in SHARP_OK:
            kw["sharp_corners_ok"] = SHARP_OK[i]
        d = {"id": i, "kind": kind, "material": material, "process": process, "at": [at[0], at[1], round(at[2] + (0 if kw.get("parent") else G), 4)],
             "rot": kw.pop("rot", [0, 0, 0]), "color": color, "shape": shape, "label": label, **kw}
        if up:
            d["print_orientation"] = up
        P.append(d)

    def buy(i, kind, cat, at, rot=(0, 0, 0), **kw):
        P.append({"id": i, "kind": kind, "catalog": cat, "at": [round(at[0], 4), round(at[1], 4), round(at[2] + (0 if kw.get("parent") else G), 4)], "rot": list(rot), **kw})

    # The kinematics checks know one moving stage, and the saw needs it. So the shipped spec holds the arm at rest (like
    # Disector) and `--swing` writes a second spec whose arm turns 0..ARM_MAX, to sweep the arm against everything else.
    turns = lambda joint: {"joint": joint, "actuated_by": "servo"} if swinging else {}
    pivot = [0, AX_Y, round(AX_Z + G, 4)]
    start = AXE_SWING if axe else 0.0
    swing = {"kind": "revolute", "axis": [-1, 0, 0], "pivot": pivot, "min": -start, "max": ARM_MAX - start, "default": 0}
    swinging = swinging or axe
    hull = "#f08a1d" if axe else RED
    made("chassis", "structure", chassis(), BLACK, "+z", "black tub: motor ribs, servo cradle, battery bay, gear cheeks")
    made("lid", "structure", lid(), "#222326", "-z", "black top plate with chevron slots, 6 x M2")
    made("plough", "armor", plough(), hull, "+z", "red faceted wrap-round plough")
    made("tape", "other", tape(), "#f2b98c" if axe else "#c98a84", None, "clear packing tape on the plough's face", material="tape", process="laser", retained="adhesive")
    made("fork", "other", fork(), hull, "+y", "U fork the arm is strapped into for transport; flange clamped under the top plate")
    if axe:
        made("arm", "weapon", axe_arm(), WHITE, "+x", "plain white arm printed in one piece with its 18 tooth gear", solid_fraction=0.6,
             weapon={"kind": "axe", "motor": "servo", "reduction": round(ZG / ZP, 3)}, **turns(swing))
        made("blade", "other", blade(), "#3a3d41", None, "ground steel pick, two M2 screws", material="steel", process="laser", parent="arm")
    else:
        made("arm", "structure", arm(), WHITE, "+x", "white arm printed in one piece with its 18 tooth gear",
             solid_fraction=0.6, **turns(swing))
    made("pinion", "other", pinion(start), "#2a2b2e", "+x", "7 tooth pinion on the servo spline", **({"rotates_with": "pinion"} if swinging else {}),
         **turns({"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, round(PIN_Y, 4), round(PIN_Z + G, 4)], "min": round(-start * ZG / ZP, 1),
                "max": round((ARM_MAX - start) * ZG / ZP, 1), "default": 0}))
    made("sleeve", "other", sleeve(), "#101113", "+z", "heat-shrink sleeve holding the motor leads on the arm", material="tpu", parent="arm")
    made("saw", "weapon", saw(), "#23272a", None, "1.5 mm steel saw: one long beak and five hook teeth", material="steel", process="laser",
         at=(SAW_X, SAW_Y, SAW_Z), rot=[0, 90, 0], parent="arm", rotates_with="saw",
         min_web_mm=0.35, min_web_reason="the TC1404 bell fixes the pattern: 4 x M2 on 5 mm round the 1.5 mm shaft",
         weapon={"kind": "disc", "spin_axis": [0, 0, 1], "teeth": 6, "cells": 2, "reduction": 1.0, "motor": "saw_motor", "locking_bar": "lock_pin"},
         joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [SAW_X, SAW_Y, SAW_Z], "min": 0, "max": 360, "default": 0})
    made("lock_pin", "locking_bar", rod_x(LOCK_R, (SAW_X - 4, ARM_T / 2 - 2.2), *LOCK), "#ff2a1a", None,
         "2 mm steel pin through the beak's hole into the arm head, on a lanyard, removed before the fight", material="steel", process="bought", tethered=True, parent="arm")
    for s, n in ((1, "r"), (-1, "l")):
        rot = [0, 0, 0 if s > 0 else 180]
        made(f"wheel_{n}", "wheel", wheel(), "#202226", "+x", "ribbed TPU wheel, 3 window hub", material="tpu",
             at=(s * (WHEEL_IN + WHEEL_W / 2), WHEEL_Y, WHEEL_R), rot=rot)
        buy(f"drive_{n}", "motor", "bbb_n10_600rpm", (s * (HW_REAR - WALL - N10_HALF - .05), WHEEL_Y, WHEEL_R), rot)
    buy("servo", "servo", "servo_cs07", SERVO_AT, (90, 0, 90), retained="pocket", exposed=True, exposed_reason=SEEN)
    buy("battery", "battery", "lipo_2s_350", BAT_AT, (0, 0, -90), retained="pocket", exposed=True, exposed_reason=SEEN)
    buy("rx_esc", "esc", "bbb_malenki_nano", (BAT_AT[0], BAT_AT[1], BAT_AT[2] + BAT[2] / 2 + RXESC[2] / 2 + .05), (0, 0, 90), exposed=True, exposed_reason=SEEN)
    buy("saw_esc", "esc", "bbb_ant_esc", WESC_AT, (0, 0, 0), ports=WESC_PADS, retained="velcro", exposed=True, exposed_reason=SEEN)
    buy("switch", "switch", "switch_slide_12x4", SW_AT, (180, 0, 0), tool_free=True, marked=True, actuation=[1, 0, 0],
        label="ON / OFF slide switch, slider reached through a 7 x 2 mm floor slot")
    why = "the real robot carries its saw motor in the open at the arm tip (photos aws73 and aws74)"
    mx = -(ARM_T / 2 + MOTOR_L / 2)
    buy("saw_motor", "weapon_motor", "brotherhobby_tc1404_3800kv", (mx, SAW_Y, SAW_Z), (0, 0, 180), parent="arm", exposed=True, exposed_reason=why)

    def screw(i, des, at, d, through, into, grip, head="button", kind="insert", **kw):
        F.append({"id": i, "designation": des, "at": [round(at[0], 4), round(at[1], 4), round(at[2] + G, 4)], "dir": d,
                  "through": through, "threads_into": into, "tool": kw.pop("tool", "hex1.3"), "removable": True, "head": head, **kw})

    for s, n in ((1, "r"), (-1, "l")):
        for k, p in (("s1", S1), ("s3", S3)):
            buy(f"ins_{k}{n}", "insert", "heatset_m2", (s * p[0], p[1], DECK - INS_L / 2), retained="press_fit")
            screw(f"bolt_{k}{n}", "M2x5", (s * p[0], p[1], TOP), [0, 0, -1], ["lid"], f"ins_{k}{n}", DECK_T,
                  reason="the plate drops straight down onto the tub, so its screws run down into the tub's inserts")
        buy(f"ins_s2{n}", "insert", "heatset_m2", (s * S2[0], S2[1], DECK - TAB_T - INS_L / 2), retained="press_fit")
        screw(f"bolt_s2{n}", "M2x8", (s * S2[0], S2[1], TOP), [0, 0, -1], ["lid", "plough"], f"ins_s2{n}", DECK_T + TAB_T,
              reason="one screw clamps plate and plough tab onto the tub post, as on the real robot; all three stack downward")
    screw("axle", "M3x20", (-CHEEK_OUT, AX_Y, AX_Z), [1, 0, 0], ["chassis", "arm"], "axle_nut", 2 * CHEEK_OUT - NUT_IN, tool="hex2")
    buy("axle_nut", "nut", "nut_m3_thin", (CHEEK_OUT - NUT_IN + .9, AX_Y, AX_Z), (90, 60, 90))
    for k, (y, z) in enumerate(base_holes()):
        screw(f"bolt_m{k}", "M2x8", (ARM_T / 2 - 1.7, y, z), [-1, 0, 0], ["arm"], "saw_motor", 6,
              reason="the motor base has tapped M2 holes on a 9 mm circle; screws come through the arm head from the far side")
    for k, (y, z) in enumerate(ring(BELL_PCD)):
        screw(f"bolt_b{k}", "M2x4", (SAW_X - SAW_T / 2, y, z), [1, 0, 0], ["saw"], "saw_motor", SAW_T, rotates_with="saw", lock="threadlock",
              reason="the bell has tapped M2 holes on a 5 mm circle")
    for k, (y, z) in enumerate(AXE_BOLTS if axe else ()):
        buy(f"ins_axe{k}", "insert", "heatset_m2", (-ARM_T / 2 + INS_L / 2, y, z), (0, 90, 0), retained="press_fit", parent="arm")
        screw(f"bolt_axe{k}", "M2x5", (-ARM_T / 2 - AXE_T, y, z), [1, 0, 0], ["blade", "arm"], f"ins_axe{k}", AXE_T, lock="threadlock",
              reason="two screws clamp the pick flat on the arm's side, as in photo aws76")
    screw("bolt_pinion", "M2x16", (GEAR_W / 2 - 3, PIN_Y, PIN_Z), [-1, 0, 0], ["pinion"], "servo", 12.5, **({"rotates_with": "pinion"} if swinging else {}))

    wires = [("w_bat_sw", "battery.xt30", "switch.in", 22, "power"), ("w_sw_rx", "switch.out", "rx_esc.bat", 24, "power"),
             ("w_sw_saw", "switch.out", "saw_esc.bat", 22, "power"), ("w_dr", "rx_esc.m1", "drive_r.terminals", 26, "motor"),
             ("w_dl", "rx_esc.m2", "drive_l.terminals", 26, "motor"), ("w_servo", "rx_esc.wpn", "servo.signal", 26, "signal"),
             ("w_sig", "rx_esc.wpn", "saw_esc.rx", 30, "signal"), ("w_saw", "saw_esc.motor", "saw_motor.phases", 22, "motor")]
    W = [{"id": i, "from": a, "to": b, "awg": g, "kind": k, "slack_mm": 15, **WIRE_KW.get(i, {})} for i, a, b, g, k in wires]
    con = lambda a, b, m, r, **kw: {"a": a, "b": b, "method": m, "reason": r, **kw}
    C = [con("tape", "plough", "tape", "self-adhesive packing tape pressed flat on the plough's face, as in photos aws73, aws74 and aws76; it carries no load"),
         con("servo", "chassis", "interlock", "servo lies in a printed cradle that traps its ears front, rear and sideways; the plate's rib holds it down, so arm torque goes into the tub"),
         con("pinion", "servo", "shaft" if axe else "press_fit", "pinion hub on the servo spline with its M2 centre screw; carries the arm torque", mechanical_key=True, interference_mm=0.05),
         con("arm", "chassis", "shaft" if axe else "pin", "arm root turns on an M3 bolt in a slot between two cheeks; its thrust boss bears on both, so side loads go into the cheeks and the bolt takes the rest", mechanical_key=True),
         con("saw_motor", "arm", "screw", "TC1404 base bolted to the arm head with 4 x M2; carries the saw's reaction torque"),
         con("saw", "saw_motor", "screw", "saw clamped to the bell by 4 x M2 on the 5 mm bell pattern, centred on the motor shaft"),
         con("lock_pin", "arm", "pin", "2 mm pin through the beak's hole into the arm head stops the saw while handling; tied to the arm by a lanyard"),
         con("lid", "plough", "screw", "the two middle plate screws pass through the plough tabs into the tub posts, so a hit on the plough goes into the tub"),
         con("sleeve", "arm", "press_fit", "heat-shrink shrunk round the waist of the arm between the fin and the root, so it grips and cannot slide either way", interference_mm=0.3),
         con("fork", "chassis", "interlock", "the fork's flange is clamped between the top plate and two shelves in the tub; its prongs stand through slots in the plate"),
         con("battery", "chassis", "interlock", "pack sits in a ribbed bay beside the gear; the receiver board and the plate's rib hold it down in a flip"),
         con("rx_esc", "lid", "interlock", "receiver board is clamped between the battery top and the rib under the top plate"),
         con("rx_esc", "battery", "tape", "double-sided foam tape under the board keeps it from sliding on the pack"),
         con("saw_esc", "chassis", "velcro", "saw ESC on a velcro pad between two ribs on the tub floor behind the servo"),
         con("switch", "chassis", "interlock", "switch body sits in a printed pocket, the fork's post holds it down, slider through the floor slot")]
    for n in "rl":
        C += [con(f"drive_{n}", "chassis", "interlock", "gearbox sits between two ribs with its output boss in the side wall hole and the top plate over it, so drive torque goes into the ribs"),
              con(f"drive_{n}", f"wheel_{n}", "press_fit", "D-bore on the 3 mm gearmotor shaft; the flat carries torque and the light interference holds it axially", interference_mm=0.05, mechanical_key=True)]
    ov = [{"a": f"drive_{n}", "b": f"wheel_{n}", "max_depth_mm": 0.3, "reason": "the D-bore is 0.05 mm under the shaft for a press fit"} for n in "rl"]
    ov += [{"a": f"bolt_b{k}", "b": f"bolt_b{(k + 1) % 4}", "max_depth_mm": 0.15,
            "reason": "drawn with a 3.8 mm head; the real M2 button head (ISO 7380) is 3.5 mm on a 3.54 mm pitch, as in photo aws74"} for k in range(4)]
    ov.append({"a": "arm", "b": "sleeve", "max_depth_mm": 0.2, "reason": "heat-shrink is stretched over the arm and grips it"})
    ov.append({"a": "arm", "b": "pinion", "max_depth_mm": 2.5, "reason": "meshing gears: the checker turns one gear with the other held still, in reality they roll together at 7:18"})
    ref = [{"image": f"reference/refined_for_the_roboteers_pleasure.aws{n}.webp", "mask": f"reference/refined_for_the_roboteers_pleasure.aws{n}_mask.png",
            "view": "iso", "approximate": True} for n in (74, 76)]
    if axe:                                       # the servo axe has no saw, saw motor, saw controller or their screws and wires
        gone = {"saw", "saw_motor", "saw_esc", "sleeve", "lock_pin"}
        P = [p for p in P if p["id"] not in gone]
        F = [f for f in F if not gone & {*f["through"], f["threads_into"]}]
        W = [w for w in W if not gone & {w["from"].split(".")[0], w["to"].split(".")[0]}]
        C = [c for c in C if not gone & {c["a"], c["b"]}] + [
            con("blade", "arm", "screw", "ground pick clamped to the arm's side by two M2 screws into heat-set inserts")]
        left = {p["id"] for p in P} | {f["id"] for f in F}
        ov = [o for o in ov if {o["a"], o["b"]} <= left]
    return {"name": "refined for the roboteers plea", "profile": "aws2025", "robot_type": "other", "locomotion": "roller",
            "generator": "src/build_refined.py", "reference_copy": {"robot": "Refined for the Roboteers Pleasure", "source": "AWS 73, 74 and 76 event photos in reference/"}, "proven_design": {"robot": "Refined for the Roboteers Pleasure", "source": "AWS 73, 74 and 76 event photos in reference/"},
            "reference": ref, **({"renders": {"dir": "renders_axe"}} if axe else {}), "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
            **({"gears": [{"a": "pinion", "b": "arm", "teeth_a": ZP, "teeth_b": ZG, "module": MOD}]} if axe else {}),
            "parts": P, "fasteners": F, "wires": W, "connections": C, "allow_overlap": ov,
            "claims": [{"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0}]}


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from robot.specgen import write_spec

    swinging = "--swing" in sys.argv
    jobs = {".swing.json": {"swinging": True}} if swinging else {OUT.name: {}, "spec_axe.json": {"axe": True}}
    for name, kw in jobs.items():
        write_spec(OUT.parent, spec(**kw), name, holes=not swinging)
