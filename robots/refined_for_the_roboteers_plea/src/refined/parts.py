"""The made parts beside tub and plate: plough, transport fork, both arms with their gear, pinion, saw, axe blade and wheels."""
import math

from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from .csg import block, both, cut, front, gear, meet, place, plan, ring_pts, rod_x, rod_z, side, smooth, soft, span, tidy, union
from .params import (
    ARM_MAX, ARM_T, AXE_SWING, AXE_T, AXLE_D, AX_Y, AX_Z, BASE_PCD, BED, BELL_PCD, BELL_R, CHEEK_IN, DECK,
    FORK_Y, GEAR_W, HIP, INS_L, INS_R, IN_Y, LAND, LEAD_BAY, LIP, LOCK, LOCK_R, M2_CLR, NOSE_GAP, PIN_Y, PIN_Z, PL_BACK, PL_BOT,
    RIB_T, RIB_X, RIM, RUN, S2, SAW_T, SAW_Y, SAW_Z, SHIFT, SKIN, SW, TAB_T, TOE, TOP, TUB_NOSE, WHEEL_R, WHEEL_W, ZG, ZP,
    flank_x, slope_y,
)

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
    vee = front([(-12, RIM[2] + 1), (-7, 17), (7, 17), (12, RIM[2] + 1)], (0, 40))
    tab = both(lambda s: cut(block(span(s, S2[0] - 2.65, flank_x(DECK) - .4), (S2[1] - 3.1, S2[1] + 3.1), (DECK - TAB_T, DECK)),
                             rod_z(M2_CLR, s * S2[0], S2[1], (DECK - 4, DECK + 1))))
    # ribs fill the hollow in front of the tub, so a hit on the lip goes into the tub nose instead of bending the skin
    ribs = [meet(pyramid(SKIN - 0.4, (0.8, RIM[2]), PL_BACK),
                 block((x - RIB_T / 2, x + RIB_T / 2), (TUB_NOSE + NOSE_GAP, LIP[1]), (0.8, DECK - 1))) for x in RIB_X]
    ribs.append(meet(pyramid(SKIN - 0.4, (0.8, RIM[2]), PL_BACK), block((-60, 60), (LIP[1] - TOE, LIP[1]), (0.8, DECK - 1))))
    return cut(union(shell, *tab, *ribs), meet(notch, vee))


def fork():
    base = block((-9.3, 9.3), (IN_Y + .2, IN_Y + 6.6), (DECK - 2.5, DECK - .05))
    yoke = block((-7.9, 7.9), (FORK_Y - 1.9, FORK_Y + 1.9), (DECK - 1, TOP + 6))
    u = place({"type": "cylinder", "radius": 4.6, "height": 8}, (0, FORK_Y, TOP + 6), (90, 0, 0))
    keeper = block((-2, 2), (IN_Y + .4, IN_Y + SW.size[1]), (BED + SW.size[2] + .1, DECK - 2.4))    # holds the switch down
    return union(base, keeper, cut(yoke, u))


def phases():
    d = math.atan2(PIN_Z - AX_Z, PIN_Y - AX_Y)
    return d + math.pi / ZG, d + math.pi      # a gear gap and a pinion tooth on the centre line


def ring(pcd, n=4, phase=45):
    return [(SAW_Y + pcd / 2 * math.cos(math.radians(phase + 360 / n * k)),
             SAW_Z + pcd / 2 * math.sin(math.radians(phase + 360 / n * k))) for k in range(n)]


def base_holes():
    return ring(BASE_PCD)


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
