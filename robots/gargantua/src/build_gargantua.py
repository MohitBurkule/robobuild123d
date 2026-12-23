"""Gargantua: every printed, cut and turned part, built from the named dimensions below.

Frame: +x left, +y forward, +z up, origin on the floor under the weapon axis (the centre of the nose lobe).
Proportions are read off the AWS 65 top photo with the body width as the scale (300 px = BODY_W).
`build(part=...)` is the only geometry entry point; `../make_spec.py` places the parts and writes spec.json.
"""
import math

import build123d as bd

from robot.cad.holes import hole_tool
from robot.shapes import round_inside

# ---------------------------------------------------------------- outside shape (photo proportions)
BODY_W = 62.0
BODY_REAR = -57.0
BODY_FRONT = 6.0            # shoulder line, just ahead of the weapon axis
CORNER_R = 5.0
LOBE_R = 18.5
LOBE_BLEND_R = 4.0
EDGE_R = 0.8
Z_TOP = 25.8
Z_BASE = 7.5                # belly, above the ring
WALL = 1.8
ROOF = 2.0
BASE_T = 1.5
Z_FLOOR = Z_BASE + BASE_T   # inside floor = tub's lower rim
Z_ROOF = Z_TOP - ROOF

# ---------------------------------------------------------------- weapon stack
MOTOR_PAD = 2.65            # roof thickness over the weapon motor
WM_BASE_H, WM_BELL_H, WM_TIP_H = 10.25, 8.25, 10.25   # catalogue be1806_bbb: centre to base / bell face / collar tip
WM_Z = Z_TOP - MOTOR_PAD - WM_BASE_H
WM_STATOR = -6.6            # bell hub ends here, stator base above
BELL_R = 11.5
BELL_GAP = 1.2
BELL_SKIRT_H = 7.0          # belly plate collar round the bell: keeps grit out and hides the wiring
WM_BOLT_X, WM_BOLT_Y = 8.0, 6.0   # 16 x 12 mm motor pattern; the photo heads measure 16.3 x 13 mm
RING_T = 1.5
RING_Z = WM_Z - WM_BELL_H - RING_T / 2
RING_HUB_R = 9.6
RING_BOLT_R = 6.0
RING_BOLTS = 4
RING_BORE_R = 3.05
RIM_R0 = 40.3               # rim just behind the tooth
RIM_R1 = 45.5               # tooth tip
RIM_IN = 34.2
TOOTH_ROOT_R = 1.5
SPOKE_W = 4.6
# ring angles measured in the AWS 65 top photo (deg from robot left, counter-clockwise from above)
TOOTH_ANGLE = 36.0
SPOKE_TOOTH, SPOKE_FRONT = 32.0, 111.0
SPOKE_HIDDEN = 201.1328        # under the body in every photo: solved for balance, see balance()
RING_TURN = 34.0            # start pose: the ring as it stood in the AWS 67 photo
SLOT_R = 2.0
CHORD, CHORD_ANGLE = 25.9587, 159.0   # flat inner edge of the counterweight window (distance solved for balance)
SPIRAL_N = 73

BRG_OD, BRG_ID, BRG_W = 6.0, 3.0, 2.5       # MR63ZZ
SHAFT_R, SHAFT_NECK_R, SHAFT_TOP_R = 2.5, 1.9, BRG_ID / 2
SKID_R, SKID_Z = 3.6, 0.2
SKID_DOME = 1.0
LOCK_PIN_R, LOCK_PIN_Y = 1.2, 15.2   # hole for the 2 mm weapon lock pin: deck, belly plate, ring window
RUN_GAP = 1.2                # spinning parts to printed walls
SHAFT_PROUD = 0.5

# ---------------------------------------------------------------- drive
AXLE_Y, AXLE_Z = -43.0, 14.0
N20_W, N20_H = 12.0, 10.0
N20_FACE, N20_BACK, N20_REACH = 12.75, 12.75, 21.75   # catalogue centre to gearbox face, can back, shaft tip
SNUG = 0.15
CORNER_GAP = 0.3            # to square parts in pockets whose corners are rounded FILLET_R
N20_X = BODY_W / 2 - WALL - N20_FACE - CORNER_GAP
AXLE_SLOT_R = 2.4
WHEEL_R, WHEEL_W, WHEEL_IN = 14.0, 9.0, 33.0
WHEEL_X = WHEEL_IN + WHEEL_W / 2
HUB_IN = 31.6               # hub runs close to the body so the bare motor shaft is covered
HUB_R, HUB_RIM, HUB_WEB, HUB_BOSS_R, HUB_CAP = 10.0, 1.4, 1.8, 3.4, 1.0
HUB_HOLES, HUB_HOLE_R, HUB_HOLE_PCD = 5, 1.7, 6.0
D_BORE_R, D_FLAT, D_GRIP = 1.5, 1.0, 0.0    # drawn line to line, printed 0.1 mm tight
GROOVES, GROOVE_D, GROOVE_DUTY = 36, 0.9, 0.42

# ---------------------------------------------------------------- electronics
RIB = 1.2
RIB_Z = Z_FLOOR + 3.3       # ribs stop short of the belly plate: lead passage, and no sharp corner at that joint
BAT = (36.0, 17.0, 11.0)
BAT_GAP = CORNER_GAP
BAT_LIP, BAT_LIP_Z = 5.0, 3.0
PART_Y = AXLE_Y + N20_W / 2 + CORNER_GAP + RIB / 2     # partition between motors and battery
BAT_Y = PART_Y + RIB / 2 + BAT_GAP + BAT[1] / 2
BAT_Z = Z_FLOOR + BAT_GAP + BAT[2] / 2
WESC = (23.0, 12.0, 4.0)
WESC_RIB, WESC_RIB_IN = 3.0, 5.0   # inner rib width, distance from the board ends
WESC_STOP_Z, WESC_HOLD = 3.5, 4.0  # end stops start above the leads; rib over the board
WESC_AT = (-(BODY_W / 2 - WALL - BAT_GAP - WESC[2] / 2), -16.5, Z_FLOOR + BAT_GAP + WESC[1] / 2)
RX = (23.0, 16.0, 5.0)
SHELF_T = 1.15
WIRE_GAP = 2.4               # half width of the lead channel between the gearmotor backs
RIB_REAR = 13.5             # rear rib from the can back; the corner screw column is the other stop
SHELF_REAR = 7.0             # shelf stops this far behind the axle
BACK_STOP_W, BACK_STOP_H = 6.0, 5.0   # block between the two can backs: they cannot slide inboard
RX_NOTCH = (3.4, -50.3, 1.2)  # room for the receiver leads: beside the board, rear end, roof left above
RX_Y = AXLE_Y - 2.4
RX_Z = AXLE_Z + N20_H / 2 + CORNER_GAP + SHELF_T + SNUG + RX[2] / 2
SW = (11.8, 3.8, 4.0)
SW_SINK = 0.5                # slider below the deck, inside a finger recess
SW_AT = (0.0, -17.0, Z_TOP - SW_SINK - SW[2] / 2)
SW_RECESS = (18.0, 8.0)

# ---------------------------------------------------------------- hatch and screws
HATCH_X, HATCH_Y0, HATCH_Y1 = 26.0, -56.0, -28.0
HATCH_H = 2.0
HATCH_FINGER = (4.5, 7.5)    # x range of the two ribs that hold the receiver down and back
HATCH_SKIN = 1.4
HATCH_LUG_R = 2.6
HATCH_LUG_H = 0.8
OPEN_X, OPEN_Y0, OPEN_Y1 = 23.6, BODY_REAR + WALL + 1.4, -32.6
HATCH_SCREWS = ((HATCH_X / 2 + 1.6, -53.6), (-HATCH_X / 2 - 1.6, -53.6), (0.0, HATCH_Y1 + 1.4))
SCREW, SHORT_SCREW = "M2x6", "M2x4"
INSERT_L = 3.0
BOSS_R = 3.2
BOSS_H = INSERT_L + 1.8
BASE_SCREW_REAR, BASE_SCREW_FRONT = (26.7, -52.4), (24.5, 1.7)   # the front pair is reached through the ring's windows
BASE_SCREWS = tuple((sx * x, y) for x, y in (BASE_SCREW_REAR, BASE_SCREW_FRONT) for sx in (1, -1))

FILLET_R = 1.1
RING_PROBES = 16

UP, DOWN = (0, 0, 1), (0, 0, -1)
LOW = bd.Align.MIN
MID = bd.Align.CENTER


# ---------------------------------------------------------------- helpers
def slab(size, at, z0):
    """Box of plan `size`, centred on `at`, from z0 up."""
    return bd.Pos(at[0], at[1], z0) * bd.Box(*size, align=(MID, MID, LOW))


def span(x0, x1, y0, y1, z0, z1):
    return slab((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2), z0)


def post(r, at, z0, z1):
    return bd.Pos(at[0], at[1], z0) * bd.Cylinder(r, z1 - z0, align=(MID, MID, LOW))


def outline(inset=0.0):
    """Plan of the body: rounded box + nose lobe + the concave blends where they meet."""
    w, y0, y1 = BODY_W / 2 - inset, BODY_REAR + inset, BODY_FRONT - inset
    box = bd.Pos(0, (y0 + y1) / 2) * bd.Rectangle(2 * w, y1 - y0)
    s = bd.Sketch() + (box + bd.Circle(LOBE_R - inset))
    blends = [v for v in s.vertices() if abs(v.Y - y1) < 1e-3 and abs(v.X) < w - 1]
    corners = [v for v in s.vertices() if abs(abs(v.X) - w) < 1e-3]
    s = bd.fillet(corners, CORNER_R - inset)
    blends = [v for v in s.vertices() if abs(v.Y - y1) < 1e-3 and abs(v.X) < LOBE_R]
    return bd.fillet(blends, LOBE_BLEND_R + inset)


def prism(sketch, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(sketch, z1 - z0)


def one(shape):
    return shape.solids().sort_by(bd.SortBy.VOLUME)[-1]


def is_inside_corner(solid, edge, probe=0.2):
    """More than half of a small circle round the middle of the edge is material."""
    m, t = edge.position_at(0.5), edge.tangent_at(0.5)
    ring = bd.Plane(origin=m, z_dir=t) * bd.PolarLocations(probe, RING_PROBES, start_angle=7)
    return sum(solid.is_inside(p.position) for p in ring) > RING_PROBES * 0.6


def soften(solid, keep=lambda e: True):
    """Round every inside corner to FILLET_R where the neighbouring faces leave room for it."""
    todo = [e for e in solid.edges() if e.length > FILLET_R and keep(e) and is_inside_corner(solid, e)]
    for e in todo:
        for r in (FILLET_R, FILLET_R / 2):
            near = [x for x in solid.edges() if (x.position_at(0.5) - e.position_at(0.5)).length < 1e-3]
            try:
                out = solid.fillet(r, near) if near else solid
            except Exception:  # OCC refuses some corners where three ribs meet
                continue
            if out.is_valid and len(out.solids()) == 1:
                solid = one(out)
                break
    return solid


# ---------------------------------------------------------------- screws: (id, at, axis, through, threads_into, head, kwargs)
def fasteners():
    """[(id, record, cutter, through, threads_into)] of every screw; the same cutters make the holes."""
    out = []

    def add(i, at, axis, fastener, through, into_part, **kw):
        cutter, rec = hole_tool(at=at, axis=axis, fastener=fastener, **kw)
        out.append((i, rec, cutter, through, into_part))

    for n, (x, y) in enumerate(HATCH_SCREWS):
        add(f"hatch{n}", (x, y, Z_TOP + HATCH_LUG_H), DOWN, SHORT_SCREW, ["hatch"], f"ins_hatch{n}", head="button", into="insert",
            grip=HATCH_LUG_H)
    for n, (x, y) in enumerate(BASE_SCREWS):
        add(f"base{n}", (x, y, Z_BASE), UP, SCREW, ["base_plate"], f"ins_base{n}", head="csk", into="insert", grip=BASE_T)
    for n, (x, y) in enumerate(((WM_BOLT_X, 0), (-WM_BOLT_X, 0), (0, WM_BOLT_Y), (0, -WM_BOLT_Y))):
        add(f"wm{n}", (x, y, Z_TOP), DOWN, SCREW, ["tub"], "wm", head="button", into="through", grip=MOTOR_PAD)
    for n, p in enumerate(bd.PolarLocations(RING_BOLT_R, RING_BOLTS, start_angle=45 + RING_TURN)):
        x, y, _ = p.position
        add(f"ring{n}", (x, y, RING_Z - RING_T / 2), UP, SHORT_SCREW, ["ring"], "wm", head="cap", into="through", grip=RING_T, cbore=0)
    return out


def drill(solid, *prefixes):
    cut = [c for i, _, c, _, _ in fasteners() if i.startswith(prefixes)]
    return solid - cut


# ---------------------------------------------------------------- tub
def shell():
    s = prism(outline(), Z_FLOOR, Z_TOP)
    s = bd.fillet(s.faces().sort_by(bd.Axis.Z)[-1].edges(), EDGE_R)
    return s - prism(outline(WALL), Z_FLOOR, Z_ROOF)


def motor_cradles():
    """Per side: a shelf over the gearmotors (it also carries the receiver) and the partition ahead of them."""
    top = AXLE_Z + N20_H / 2 + CORNER_GAP
    y0, y1 = BODY_REAR + WALL, PART_Y + RIB / 2
    half = BODY_W / 2 - WALL
    x_in = N20_X - N20_BACK
    shelf = span(x_in + WIRE_GAP, half, AXLE_Y - SHELF_REAR, y1, top, top + SHELF_T)
    wall = span(x_in + WIRE_GAP, half, PART_Y - RIB / 2, y1, RIB_Z, top + SHELF_T)
    x = x_in + RIB_REAR
    stops = span(x, x + RIB, y0, AXLE_Y - N20_W / 2 - CORNER_GAP, RIB_Z, top + SHELF_T)
    s = shelf + wall + stops
    return s + s.mirror(bd.Plane.YZ)


def battery_pocket():
    x = BAT[0] / 2 + BAT_GAP
    y1 = BAT_Y + BAT[1] / 2 + BAT_GAP
    side = span(x, x + RIB, PART_Y, y1 + RIB, BAT_Z, Z_ROOF)
    lip = span(x - BAT_LIP, x + RIB, y1, y1 + RIB, BAT_Z - BAT_LIP_Z, Z_ROOF)
    top = span(x - BAT_LIP, x - BAT_LIP + RIB, BAT_Y, y1 + RIB, BAT_Z + BAT[2] / 2 + BAT_GAP, Z_ROOF)
    s = side + lip + top
    return s + s.mirror(bd.Plane.YZ)


def esc_pocket():
    x, y, z = WESC_AT
    x_in = x + WESC[2] / 2 + BAT_GAP
    ends = [span(x_in, x_in + RIB, y + d - WESC_RIB / 2, y + d + WESC_RIB / 2, RIB_Z, Z_ROOF) for d in (-WESC[0] / 2 + WESC_RIB_IN, WESC[0] / 2 - WESC_RIB_IN)]
    stops = [span(x - WESC[2] / 2 - BAT_GAP, x + 1, y + s * (WESC[0] / 2 + BAT_GAP) - (RIB if s < 0 else 0),
                  y + s * (WESC[0] / 2 + BAT_GAP) + (RIB if s > 0 else 0), z + WESC_STOP_Z, Z_ROOF) for s in (-1, 1)]
    top = span(x - WESC[2] / 2 - BAT_GAP, x_in + RIB, y - WESC_HOLD / 2, y + WESC_HOLD / 2, z + WESC[1] / 2 + BAT_GAP, Z_ROOF)
    return bd.Part() + ends + stops + top


def switch_boss():
    x, y, z = SW_AT
    return slab((SW[0] + 2 * RIB, SW[1] + 2 * RIB, Z_TOP - EDGE_R - (z - SW[2] / 2)), (x, y), z - SW[2] / 2)


def switch_cut():
    x, y, _ = SW_AT
    recess = bd.Pos(x, y, Z_TOP - SW_SINK) * bd.extrude(bd.SlotOverall(*SW_RECESS), SW_SINK)
    return [slab((SW[0], SW[1], Z_TOP), (x, y), Z_ROOF / 2), recess]


def axle_slots():
    x = BODY_W / 2 - WALL / 2
    hole = bd.Pos(x, AXLE_Y, AXLE_Z) * bd.Rot(0, 90, 0) * bd.Cylinder(AXLE_SLOT_R, 2 * WALL)
    s = hole + slab((2 * WALL, 2 * AXLE_SLOT_R, AXLE_Z), (x, AXLE_Y), 0)
    return s + s.mirror(bd.Plane.YZ)


def rx_notches():
    dx, y0, roof = RX_NOTCH
    n = span(OPEN_X / 2 - 2 * RIB, OPEN_X / 2 + dx, y0, OPEN_Y1 - RIB, Z_ROOF - 2 * FILLET_R, Z_TOP - roof)
    n = bd.fillet(n.edges(), FILLET_R)
    return n + n.mirror(bd.Plane.YZ)


def column(at):
    """Screw column for the belly plate, grown out to the two walls of its corner so no sliver gap is left."""
    x, y = abs(at[0]), at[1]
    y_wall = BODY_REAR + WALL / 2 if y < AXLE_Y else BODY_FRONT - WALL / 2
    y_in = y + BOSS_R if y < AXLE_Y else y - BOSS_R
    c = span(x - BOSS_R, BODY_W / 2 - WALL / 2, min(y_wall, y_in), max(y_wall, y_in), Z_FLOOR, Z_ROOF)
    return c if at[0] > 0 else c.mirror(bd.Plane.YZ)


def frame():
    """Shell with everything a screw or bearing sits in; rounded first, while its corners are still simple."""
    shelf_top = AXLE_Z + N20_H / 2 + CORNER_GAP + SHELF_T
    bosses = [post(BOSS_R, p, shelf_top if p[1] < AXLE_Y else Z_TOP - BOSS_H, Z_TOP - EDGE_R) for p in HATCH_SCREWS]
    pad = post(WM_BOLT_X + WIRE_GAP, (0, 0), Z_TOP - MOTOR_PAD, Z_TOP - EDGE_R)
    inner = bd.Part() + [pad, *bosses, *[column(p) for p in BASE_SCREWS]]
    s = shell() + (inner & prism(outline(WALL / 2), Z_FLOOR, Z_TOP))
    return soften(round_inside(one(s), FILLET_R))


def opening():
    s = span(-OPEN_X / 2, OPEN_X / 2, OPEN_Y0, OPEN_Y1, RX_Z - RX[2] / 2 - SNUG, 2 * Z_TOP)
    return bd.fillet(s.edges().filter_by(bd.Axis.Z), FILLET_R)


def tub():
    ribs = bd.Part() + [motor_cradles(), battery_pocket(), esc_pocket(), switch_boss()]
    s = frame() + (ribs & prism(outline(WALL / 2), Z_FLOOR, Z_TOP))
    s = one(s)
    s -= [opening(), axle_slots(), *switch_cut(), rx_notches(), bearing_seat(), lock_hole()]
    return one(drill(s, "hatch", "base", "wm"))


def base_plate():
    s = prism(outline(), Z_BASE, Z_FLOOR) + post(BELL_R + BELL_GAP + RIB, (0, 0), Z_BASE, Z_FLOOR + BELL_SKIRT_H)
    s -= post(BELL_R + BELL_GAP, (0, 0), 0, Z_TOP)
    x_stop = N20_X - N20_BACK - SNUG
    stop = span(-x_stop, x_stop, AXLE_Y - BACK_STOP_W / 2, AXLE_Y + BACK_STOP_W / 2, Z_FLOOR, Z_FLOOR + BACK_STOP_H)
    return one(drill(soften(one(s)) + stop - lock_hole(), "base"))


def hatch():
    y, ly = (HATCH_Y0 + HATCH_Y1) / 2, HATCH_Y1 - HATCH_Y0
    under = Z_TOP + HATCH_H - HATCH_SKIN
    s = slab((HATCH_X, ly, HATCH_H), (0, y), Z_TOP)
    s += [post(HATCH_LUG_R, p, Z_TOP, Z_TOP + HATCH_LUG_H) for p in HATCH_SCREWS]
    s = soften(one(s))
    s -= span(-OPEN_X / 2, OPEN_X / 2, OPEN_Y0, OPEN_Y1, Z_BASE, under)
    x0, x1 = HATCH_FINGER
    top, front = RX_Z + RX[2] / 2 + SNUG, RX_Y + RX[1] / 2 + SNUG
    finger = span(x0, x1, front, OPEN_Y1 - SNUG, RX_Z, under) + span(x0, x1, OPEN_Y0 + SNUG, front, top, under)
    return one(drill(s + finger + finger.mirror(bd.Plane.YZ), "hatch"))


# ---------------------------------------------------------------- weapon
def polar(r, deg):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a))


def ring_blank():
    """Rim whose radius climbs once round to a single tooth step."""
    pts = [polar(RIM_R0 + (RIM_R1 - RIM_R0) * (i / (SPIRAL_N - 1)) ** 2, TOOTH_ANGLE - 360 * (1 - i / (SPIRAL_N - 1)))
           for i in range(SPIRAL_N)]
    root, tip = pts[0], pts[-1]
    face = bd.make_face(bd.Wire([bd.Edge.make_spline([bd.Vector(*p) for p in pts]), bd.Edge.make_line(tip, root)]))
    return bd.fillet(face.vertices().sort_by_distance(root)[0], TOOTH_ROOT_R)


def ring_window(a0, a1):
    """Opening between two spokes, all corners rounded for the laser."""
    big = 2 * RIM_IN
    wedge = bd.make_face(bd.Polyline((0, 0), polar(big, a0), polar(big, (a0 + a1) / 2), polar(big, a1), close=True))
    w = bd.Circle(RIM_IN) - bd.Circle(RING_HUB_R)
    return bd.offset(wedge, -SPOKE_W / 2, kind=bd.Kind.INTERSECTION) & w


def ring_sketch(chord=CHORD, hidden=SPOKE_HIDDEN):
    s = ring_blank()
    angles = [SPOKE_TOOTH, SPOKE_FRONT, hidden, SPOKE_TOOTH + 360]
    for a0, a1 in zip(angles, angles[1:]):
        w = ring_window(a0, a1)
        if a0 < CHORD_ANGLE < a1:
            w = w & (bd.Rot(0, 0, CHORD_ANGLE) * (bd.Pos(chord - RIM_IN, 0) * bd.Rectangle(2 * RIM_IN, 4 * RIM_IN)))
        s = s - bd.offset(bd.offset(w, -SLOT_R), SLOT_R)   # in and out again: every corner gets SLOT_R
    return s - bd.Circle(RING_BORE_R)


def ring():
    s = bd.Pos(0, 0, RING_Z - RING_T / 2) * bd.Rot(0, 0, RING_TURN) * bd.extrude(ring_sketch(), RING_T)
    return one(drill(s, "ring"))


def balance():
    """(CHORD, SPOKE_HIDDEN) that put the ring's mass centre on the spin axis; run after any change to the ring."""
    from scipy.optimize import fsolve

    def off(v):
        c = ring_sketch(*v).face().center(bd.CenterOf.MASS)
        return c.X, c.Y

    return tuple(float(v) for v in fsolve(off, (CHORD, SPOKE_HIDDEN), xtol=1e-5))


def shaft():
    """Turned spindle: skid button, 5 mm in the bell, necked past the stator base, 3 mm journal in the roof bearing."""
    under = Z_TOP - MOTOR_PAD
    steps = (WM_Z - WM_TIP_H, WM_Z - WM_STATOR, under - RUN_GAP, Z_TOP + SHAFT_PROUD)
    skid = post(SKID_R, (0, 0), SKID_Z, steps[0])
    skid = bd.fillet(skid.faces().sort_by(bd.Axis.Z)[0].edges(), SKID_DOME)
    return one(skid + [post(rad, (0, 0), a, b) for rad, a, b in zip((SHAFT_R, SHAFT_NECK_R, SHAFT_TOP_R), steps, steps[1:])])


def bearing():
    return one(post(BRG_OD / 2, (0, 0), Z_TOP - BRG_W, Z_TOP) - post(BRG_ID / 2, (0, 0), 0, 2 * Z_TOP))


def lock_hole():
    return post(LOCK_PIN_R, (0, LOCK_PIN_Y), 0, 2 * Z_TOP)


def bearing_seat():
    return post(BRG_OD / 2, (0, 0), Z_ROOF - MOTOR_PAD, 2 * Z_TOP)


# ---------------------------------------------------------------- wheels (left side; axis +x, origin at the wheel centre)
def on_axle(s):
    return bd.Rot(0, 90, 0) * s


def tyre():
    s = bd.extrude(bd.Circle(WHEEL_R) - bd.Circle(HUB_R), WHEEL_W / 2, both=True)
    w = 2 * math.pi * WHEEL_R / GROOVES * GROOVE_DUTY
    groove = bd.Box(2 * GROOVE_D, w, 2 * WHEEL_W)
    return one(on_axle(s - bd.PolarLocations(WHEEL_R, GROOVES) * groove))


def hub():
    """Rim + holed web + blind boss, flat on the inboard side so it prints without support."""
    x0, x1 = HUB_IN - WHEEL_X, WHEEL_W / 2
    tip = N20_X + N20_REACH - WHEEL_X + SNUG
    rim = post(HUB_R, (0, 0), x0, x1) - post(HUB_R - HUB_RIM, (0, 0), x0 + HUB_WEB, x1)
    rim -= bd.PolarLocations(HUB_HOLE_PCD, HUB_HOLES) * bd.Cylinder(HUB_HOLE_R, 4 * WHEEL_W)
    boss = post(HUB_BOSS_R, (0, 0), x0, tip + HUB_CAP)
    r = D_BORE_R - D_GRIP
    bore = bd.Pos(0, 0, x0) * bd.extrude(bd.Circle(r) & (bd.Pos(r - D_FLAT, 0) * bd.Rectangle(2 * r, 4 * r)), tip - x0)
    return one(on_axle(rim + boss - bore))   # Rot(0, 90, 0) turns -x to +z: the flat faces up like the motor shaft's


PARTS = {"tub": tub, "base_plate": base_plate, "hatch": hatch, "ring": ring, "shaft": shaft, "bearing": bearing,
         "tyre": tyre, "hub": hub}


def build(part, mirror=False):
    s = PARTS[part]()
    return one(s.mirror(bd.Plane.YZ)) if mirror else s
