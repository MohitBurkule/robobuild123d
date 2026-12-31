"""The made parts beside tub and plate: plough, transport fork, both arms with their gear, pinion, saw, axe blade and wheels."""
import math

from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import params as P
from .csg import arc, block, both, cut, cylinder, front, gear, meet, place, plan, prism, ring_pts, rod_x, rod_z, side, smooth, soft, span, union

WIDE, ALONG = (-P.FAR, P.FAR), (-P.ARM_T, P.ARM_T)      # cutters across the robot and through the arm
SKY = 2 * P.DECK                                        # top of a cutter that is open above
SEGS = 12                                               # of a quarter circle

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
# foot of the saw arm in the gear, and the stretch of the arm that the heat-shrink covers in aws74
ARM_FOOT = [(-19, 23), (-6, 23), (-6.9, 42), (-20.5, 42)]
SLEEVE = [(-5, 53.5), (-9, 73), (-32, 70), (-30, 51.5)]
# param: end


def corner(half_x, y, inset):
    """Plan outline of the pyramid's corner chamfer line through lip and hip, moved in by `inset`."""
    dx, dy = P.HIP[0] - P.LIP[0], P.LIP[1] - P.HIP[1]
    k = inset * (math.hypot(dx, dy) - dy) / dx
    j = inset * (math.hypot(dx, dy) - dx) / dy
    return (P.HIP[0] - inset, P.HIP[1] - k), (P.LIP[0] - j, P.LIP[1] - inset)


def pyramid(inset, z, back):
    """The plough's outer envelope moved inward by `inset`: side slope x flank slope x plan chamfer."""
    lo, hi = z
    (cx, cy), (lx, ly) = corner(P.HIP[0], P.HIP[1], inset)
    prof = side([(back, lo), (P.slope_y(lo, inset), lo), (P.slope_y(hi, inset), hi), (back, hi)], (-P.HIP[0], P.HIP[0]))
    fl = [(P.flank_x(P.HIP[2], inset), P.HIP[2]), (P.flank_x(hi, inset), hi)]
    cross = front([(P.HIP[0] - inset, lo), *fl, *((-x, zz) for x, zz in fl[::-1]), (-P.HIP[0] + inset, lo)], (back, P.LIP[1] + 1))
    # corner facets lean in with height: hull of the chamfer edge at the hip and the rim corner
    outline = plan([(cx, back), (cx, cy), (lx, ly), (-lx, ly), (-cx, cy), (-cx, back)], z)
    return meet(prof, cross, outline)


def ceiling(half_width, y1, z0):
    """Takes off what of the plough stands above z0, up to y1."""
    return block((-half_width, half_width), (P.PL_BACK - P.OVER, y1), (z0, SKY))


def plough():
    rear, rim_y, seat = P.PL_BACK - P.OVER, P.slope_y(P.RIM[2]) - P.RIM_W - P.HAIR, P.S2[1] + P.SEAT_Y
    y0, y1 = (P.S2[1] + v for v in P.CHAMFER_Y)
    square = block(WIDE, (rear, P.slope_y(P.EDGE_Z)), (-P.OVER, SKY))
    shell = cut(meet(pyramid(0, (P.PL_BOT, P.RIM[2]), P.PL_BACK), square),
                block(WIDE, (rear, P.LIP[1] - P.SKID), (-P.OVER, P.SKIRT)),              # flanks clear the floor, the lip skids
                pyramid(P.SKIN, (P.PL_BOT - P.OVER, P.RIM[2] + P.OVER), rear),
                ceiling(P.FAR, rim_y, P.TOP + P.RIM_GAP),                                # flank rims end at the plate
                ceiling(P.flank_x(P.DECK) - P.LAND, seat, P.DECK - P.SEAT_DEEP),         # LAND: no knife edges where a cut meets a slope
                ceiling(P.flank_x(P.TOP + P.RIM_GAP) - P.LAND, rim_y, P.DECK),
                block((-P.NOTCH[0] - P.OVER, P.NOTCH[0] + P.OVER), (0, P.slope_y(P.NOTCH_Z) - P.LAND), (P.NOTCH_Z - 3 * P.OVER, SKY)),
                side([(y1, P.TOP + P.RUN), (y0, P.DECK), (rear, P.DECK), (rear, SKY), (y1, SKY)], WIDE))
    low, high = P.NOTCH
    vee = front([(-high, P.RIM[2] + P.OVER), (-low, P.NOTCH_Z), (low, P.NOTCH_Z), (high, P.RIM[2] + P.OVER)], (0, P.FAR))
    return cut(union(shell, *both(plough_tab), *nose_ribs()), vee)


def plough_tab(s):
    """Tongue under the top plate, on the tub's middle post."""
    x, y = P.S2
    tongue = block(span(s, x - P.TAB_IN, P.flank_x(P.DECK) - P.RUN), (y - P.TAB_HALF, y + P.TAB_HALF), (P.DECK - P.TAB_T, P.DECK))
    return cut(tongue, rod_z(P.M2_CLR, s * x, y, (P.DECK - 2 * P.TAB_T, P.DECK + P.OVER)))


def nose_ribs():
    """Ribs and a solid toe fill the hollow in front of the tub, so a hit on the lip goes into the tub nose instead of
    bending the skin."""
    inside, z = pyramid(P.SKIN - P.RUN, (P.SKIRT, P.RIM[2]), P.PL_BACK), (P.SKIRT, P.DECK - P.OVER)
    ribs = [block((x - P.RIB_T / 2, x + P.RIB_T / 2), (P.TUB_NOSE + P.NOSE_GAP, P.LIP[1]), z) for x in P.RIB_X]
    return [meet(inside, b) for b in (*ribs, block(WIDE, (P.LIP[1] - P.TOE, P.LIP[1]), z))]


def fork():
    top, rear = P.TOP + P.FORK_H, P.IN_Y + P.CLR
    base = block((-P.FLANGE_X, P.FLANGE_X), (rear, P.IN_Y + P.FLANGE_L), (P.DECK - P.FLANGE_T, P.DECK - P.SLIP))
    yoke = block((-P.FORK_X, P.FORK_X), (P.FORK_Y - P.FORK_T, P.FORK_Y + P.FORK_T), (P.DECK - P.OVER, top))
    u = place(cylinder(P.FORK_R, P.FORK_X), (0, P.FORK_Y, top), (90, 0, 0))
    keeper = block((-P.KEEPER_X, P.KEEPER_X), (rear + P.CLR, P.IN_Y + P.SW.size[1]),
                   (P.BED + P.SW.size[2] + P.HOLE, P.DECK - P.FLANGE_T + P.FUSE))    # holds the switch down
    return union(base, keeper, cut(yoke, u))


def phases():
    d = math.atan2(P.PIN_Z - P.AX_Z, P.PIN_Y - P.AX_Y)
    return d + math.pi / P.ZG, d + math.pi      # a gear gap and a pinion tooth on the centre line


def ring(pcd, n=4):
    """(y, z) of n screws round the spin axis, the first half a step from the y axis."""
    first = 180 / n
    return [(P.SAW_Y + y, P.SAW_Z + z) for y, z in arc(pcd / 2, first, first + 360, n)[:-1]]


def base_holes():
    return ring(P.BASE_PCD)


def geared(outline, turn=0.0):
    """An arm of this (y, z) outline in one print with its gear and the faces that run on the cheeks; and its axle hole."""
    teeth, _ = gear(P.ZG, -P.SHIFT, phases()[0] - turn, P.ADD)
    wheel = side([(P.AX_Y + a, P.AX_Z + b) for a, b in teeth], (-P.GEAR_W / 2, P.GEAR_W / 2))
    bar = side(ring_pts(soft(outline, P.ARM_SOFT)), (-P.ARM_T / 2, P.ARM_T / 2))
    face = P.CHEEK_IN - P.THRUST_GAP
    axle = rod_x(P.AXLE_D / 2 + P.HOLE + P.SLIP, (-P.CHEEK_OUT, P.CHEEK_OUT), P.AX_Y, P.AX_Z)
    return union(wheel, bar, rod_x(P.THRUST_R, (-face, face), P.AX_Y, P.AX_Z)), axle


def arm():
    axis, (ly, lz), half = (P.SAW_Y, P.SAW_Z), P.LOCK, P.ARM_T / 2
    web = [(ly + a, lz + b) for a, b in P.LOCK_WEB[0]] + [(P.SAW_Y, P.SAW_Z + b) for b in P.LOCK_WEB[1]]
    solid, axle = geared(unary_union([Polygon(smooth(ARM_EDGE)), Polygon(ARM_FOOT), Point(axis).buffer(P.BELL_R, quad_segs=SEGS),
                                      Point(P.LOCK).buffer(P.LOCK_R + P.LOCK_WALL), Polygon(web)]))
    blind = (-P.ARM_T, half - P.ARM_SKIN)
    bell = cut(rod_x(P.BELL_R + P.OVER, (-P.ARM_T, P.BELL_ROOM - half), *axis), rod_x(P.MOTOR_BASE_R, ALONG, *axis))    # room for it to spin
    screws = [rod_x(r, (x0, P.ARM_T), *p) for p in base_holes() for r, x0 in ((P.M2_CLR, -P.ARM_T), (P.TOOL_R, half - P.HEAD_SEAT))]
    return cut(solid, axle, *screws, bell, rod_x(P.STUB_R, blind, *axis), rod_x(P.LOCK_R + P.HOLE, blind, *P.LOCK))


def axe_arm():
    # the root is relieved where the pinion passes as the arm comes down, so only gear teeth reach it
    tip = Point(P.PIN_Y, P.PIN_Z).buffer(gear(P.ZP, P.SHIFT, 0, P.ADD_PINION)[1] + P.RUN)
    way = range(0, int(P.ARM_MAX - P.AXE_SWING) + 4, 2)
    swept = unary_union([rotate(tip, d, origin=(P.AX_Y, P.AX_Z)) for d in way])
    solid, axle = geared(Polygon(AXE_ARM).difference(swept), math.radians(P.AXE_SWING))
    face = -P.ARM_T / 2
    return cut(solid, axle, *(rod_x(P.INS_R, (face - P.OVER, face + P.INS_L + P.AXE_ROOM), *p) for p in AXE_BOLTS))


def blade():
    plate = unary_union([Polygon(AXE_BLADE), LineString(AXE_BOLTS).buffer(P.M2_CLR + P.AXE_RIM)])
    face = -P.ARM_T / 2
    return cut(side(ring_pts(soft(plate, P.SAW_SOFT)), (face - P.AXE_T, face)), *(rod_x(P.M2_CLR, ALONG, *p) for p in AXE_BOLTS))


def saw():
    """Own frame: x = -world z, y = world y about the spin axis; rotated 90 deg about y in the spec."""
    loc = lambda y, z: (P.SAW_Z - z, y - P.SAW_Y)  # noqa: E731
    deep = 2 * P.SAW_T
    holes = [place(cylinder(P.BELL_SHAFT_R, deep)), *(place(cylinder(P.BELL_HOLE_R, deep), (*loc(*p), 0)) for p in ring(P.BELL_PCD))]
    (ax, ay), (bx, by) = (loc(*p) for p in SAW_SLOT)
    r, half = P.LOCK_R + P.HOLE + P.SLIP, math.hypot(bx - ax, by - ay) / 2
    cap = [(x + e * half, y) for e, t in ((1, -90), (-1, 90)) for x, y in arc(r, t, t + 180, SEGS)]
    slot = place(prism(cap, deep), ((ax + bx) / 2, (ay + by) / 2, 0), (0, 0, math.degrees(math.atan2(by - ay, bx - ax))))
    edge = soft(Polygon(SAW), P.SAW_SOFT).buffer(-P.SAW_TIP_R, quad_segs=3).buffer(P.SAW_TIP_R, quad_segs=3).simplify(P.HAIR)
    return cut(prism([loc(*p) for p in ring_pts(edge)], P.SAW_T), slot, *holes)


def pinion(swing=0.0):
    teeth, _ = gear(P.ZP, P.SHIFT, phases()[1] + math.radians(swing * P.ZG / P.ZP), P.ADD_PINION)
    at, half = (P.PIN_Y, P.PIN_Z), (P.GEAR_W - P.OVER) / 2
    return cut(union(side([(P.PIN_Y + a, P.PIN_Z + b) for a, b in teeth], (-half, half)), rod_x(P.HUB_R, (-P.CHEEK_IN - P.HUB_IN, 0), *at)),
               rod_x(P.SPLINE_R, (-P.GEAR_W, P.GEAR_W), *at), rod_x(P.TOOL_R, (P.GEAR_W / 2 - P.PINION_SEAT, P.GEAR_W), *at))


def sleeve():
    """Heat-shrink that holds the three motor leads on the arm."""
    t, edge, ((y0, y1), (z0, z1)) = P.ARM_T / 2, smooth(ARM_EDGE), P.LEADS
    out = Polygon(edge).buffer(P.SHRINK_T, join_style=2).intersection(Polygon(SLEEVE)).simplify(P.SLIP)
    leads = side([(y1, z0), (y0, z0), (y0, z1), (y1, z1)], (-t - P.LEAD_BAY, 0))
    return cut(side(ring_pts(out), (-t - P.LEAD_BAY - P.SHRINK_T, t + P.SHRINK_T)), side(edge, (-t, t)), leads)


def wheel():
    """Own frame, centre at the origin, axle along x."""
    w, step, long = P.WHEEL_W / 2, P.WHEEL_R - P.TREAD_H, 2 * P.WHEEL_W
    tyre = {"type": "revolve", "profile": [[P.TYRE_IN, -w], [step - P.EDGE, -w], [step, 1 - w], [step, w - 1], [step - P.EDGE, w], [P.TYRE_IN, w]]}
    wide, deep = P.TREAD
    rib = {"type": "box", "size": [wide, deep, P.WHEEL_W - 2]}
    ribs = [place(rib, (x, y, 0), (0, 0, 360 / P.TREAD_N * k)) for k, (x, y) in enumerate(arc(P.WHEEL_R - deep / 2 - P.SLIP, 0, 360, P.TREAD_N)[:-1])]
    (r0, r1), (a0, a1), (n0, n1) = P.WINDOW_R, P.WINDOW_DEG, P.WINDOW_N
    window = prism(arc(r1, -a1, a1, n1) + arc(r0, a0, -a0, n0), P.DISC_T + P.OVER)
    disc = cut(cylinder(P.TYRE_IN + P.CLR, P.DISC_T), *(place(window, rot=(0, 0, 360 / P.WINDOWS * k)) for k in range(P.WINDOWS)))
    r, flat = P.DRIVE.shaft_r - P.D_FIT, P.DRIVE.flat + P.D_FIT
    bore = cut(cylinder(r, long), block((-2 * r, 2 * r), (flat, 2 * r), (-long, long)))
    return place(cut(union(tyre, disc, cylinder(P.WHEEL_HUB_R, P.WHEEL_W), *ribs), bore), rot=(0, 90, 0))
