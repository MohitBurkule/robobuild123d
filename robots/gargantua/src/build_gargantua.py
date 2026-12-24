"""Gargantua: every printed, cut and turned part, built from the named dimensions below.

Frame: +x left, +y forward, +z up, origin on the floor under the weapon axis (the centre of the nose lobe).
Proportions are read off the AWS 65 top photo with the body width as the scale (300 px = BODY_W).
`build(part=...)` is the only geometry entry point; `../make_spec.py` places the parts and writes spec.json.
"""
import math
from functools import reduce

import build123d as bd
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN

from robot.cad.bay import Box3
from robot.cad.chassis import Chassis, Cradle, Gearmotor, Lid, MotorSeat, Plan, Post, Shell, Stop
from robot.cad.holes import hole_tool
from robot.cad.parts_lib import polar
from robot.cad.rounding import UPRIGHT

# ---------------------------------------------------------------- outside shape (photo proportions)
BODY_W = 62.0
BODY_REAR = -57.0
BODY_FRONT = 6.0            # shoulder line, just ahead of the weapon axis
CORNER_R = 5.0
LOBE_R = 18.5
LOBE_BLEND_R = 4.0
LOBE_FLAT = 0.5             # the lobe's two quarter rounds are this much tighter: a short flat stays at the tip
EDGE_R = 0.8
Z_TOP = 26.3
Z_BASE = 8.0                # belly, above the ring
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
# ring angles measured in the AWS 65 top photo (as seen from below; ring() turns it over)
TOOTH_ANGLE = 36.0
SPOKE_TOOTH, SPOKE_FRONT = 32.0, 111.0
SPOKE_HIDDEN = 201.1328        # under the body in every photo: solved for balance, see balance()
RING_TURN = 24.0            # start pose: the ring as it stood in the AWS 67 photo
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
WHEEL_R, WHEEL_W, WHEEL_IN = 14.5, 9.0, 33.0   # 29 mm over the body width in AWS 65; the tyres stay proud of the hatch
AXLE_Y, AXLE_Z = -43.0, WHEEL_R
N20_W, N20_H = 12.0, 10.0
N20_FACE, N20_BACK, N20_REACH = 12.75, 12.75, 21.75   # catalogue centre to gearbox face, can back, shaft tip
SNUG = 0.15
CORNER_GAP = 0.3            # to square parts in pockets whose corners are rounded FILLET_R
N20_X = BODY_W / 2 - WALL - N20_FACE - CORNER_GAP
AXLE_SLOT_R = 2.4
MOTOR = "bbb_n20_600rpm"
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
BACK_STOP_W, BACK_STOP_H = 6.0, 3.5   # block between the two can backs, below their lead stubs
RX_NOTCH = (3.4, -50.3, 1.2)  # room for the receiver leads: beside the board, rear end, roof left above
RX_Y = AXLE_Y - 2.9
RX_Z = AXLE_Z + N20_H / 2 + CORNER_GAP + SHELF_T + SNUG + RX[2] / 2
SW = (11.8, 3.8, 4.0)
SW_SINK = 0.5                # slider below the deck, inside a finger recess
SW_AT = (0.0, -17.0, Z_TOP - SW_SINK - SW[2] / 2)
SW_RECESS = (18.0, 6.5)

# ---------------------------------------------------------------- hatch and screws
HATCH_X, HATCH_Y0, HATCH_Y1 = 26.0, -56.0, -28.75  # foot of the box on the deck
HATCH_H = 2.5                # box height over the deck (AWS 67 camera fit: 2.5 to 3)
HATCH_DRAFT = 1.0            # every side leans in this much, as in AWS 65 and 67
HATCH_LAND = 0.7             # upright foot under the leaning sides: no feather edge on the deck
HATCH_FINGER = (4.0, 8.0)    # x range of the two ribs that hold the receiver back; the box itself holds it down
FINGER_T = 1.6               # leaves the way past it free for the motor leads
FINGER_GAP = 0.6             # room for the round at the finger root
HATCH_LUG_R = 2.75
HATCH_LUG_H = 1.0
HATCH_HEAD_ROOM = 1.95       # flat round the screw axis for the head
HATCH_BLEND = 1.2            # round where a lug meets the box
HATCH_LUG_OUT = HATCH_HEAD_ROOM + 0.6 * HATCH_BLEND   # screw axis outside the box foot; the round takes the rest
OPEN_X, OPEN_Y0, OPEN_Y1 = 23.6, BODY_REAR + WALL + 0.7, -32.6
HATCH_SCREWS = ((HATCH_X / 2 + HATCH_LUG_OUT, HATCH_Y0 + HATCH_LUG_R), (-HATCH_X / 2 - HATCH_LUG_OUT, HATCH_Y0 + HATCH_LUG_R),
                (0.0, HATCH_Y1 + HATCH_LUG_OUT))
SCREW, SHORT_SCREW = "M2x6", "M2x4"
INSERT_L = 3.0
INSERT_HOLE_R = 1.6
BOSS_R = 3.2
HATCH_BOSS_H = INSERT_L + 0.7   # shorter than the hole: open below, so no thin floor and no blind corner
COLUMN_GAP = 0.4             # gearmotor to the screw column: its square edge clears the round between column and wall
BASE_SCREW_REAR = (26.7, AXLE_Y - N20_W / 2 - COLUMN_GAP - BOSS_R)
BASE_SCREW_FRONT = (24.5, 1.7)   # the front pair is reached through the ring's windows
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


def body_plan():
    """Plan of the body: rounded box + nose lobe + the concave blends where they meet. The lobe is the round between two
    lines that touch its circle where the blends do."""
    sin = (BODY_FRONT + LOBE_BLEND_R) / (LOBE_R + LOBE_BLEND_R)
    cos = math.sqrt(1 - sin ** 2)
    foot, tip = ((LOBE_R - y * sin) / cos for y in (BODY_FRONT, LOBE_R))
    half = BODY_W / 2
    return Plan(((half, BODY_REAR, CORNER_R), (half, BODY_FRONT, CORNER_R), (foot, BODY_FRONT, LOBE_BLEND_R), (tip, LOBE_R, LOBE_R - LOBE_FLAT)))


def one(shape):
    return shape.solids().sort_by(bd.SortBy.VOLUME)[-1]


def inside_corners(solid, probe=0.2):
    """Edges with more than half of a small circle round their middle in material."""
    probe_solid = BRepClass3d_SolidClassifier(solid.wrapped)   # one classifier for all probes: building it is the slow part

    def filled(p):
        probe_solid.Perform(p.to_pnt(), 1e-6)
        return probe_solid.State() == TopAbs_IN

    def is_corner(e):
        ring = bd.Plane(origin=e.position_at(0.5), z_dir=e.tangent_at(0.5)) * bd.PolarLocations(probe, RING_PROBES, start_angle=7)
        return sum(filled(p.position) for p in ring) > RING_PROBES * 0.6

    return [e for e in solid.edges() if is_corner(e)]


def soften(solid, keep=lambda e: True):
    """Round every inside corner to FILLET_R where the neighbouring faces leave room for it.

    One kernel call for all of them; when it refuses, the set is halved until only the impossible corners are left out.
    """
    def round_set(s, marks):
        near = [e for e in s.edges() if min((e.position_at(0.5) - m).length for m in marks) < 1e-3]
        if not near:
            return s
        try:
            out = s.fillet(FILLET_R, near)
            if out.is_valid and len(out.solids()) == 1:
                return one(out)
        except Exception:  # OCC refuses some corners where three ribs meet
            pass
        if len(marks) == 1:
            return s
        half = len(marks) // 2
        return round_set(round_set(s, marks[:half]), marks[half:])

    marks = [e.position_at(0.5) for e in inside_corners(solid) if e.length > FILLET_R and keep(e)]
    return round_set(solid, marks) if marks else solid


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
    for n, p in enumerate(bd.PolarLocations(RING_BOLT_R, RING_BOLTS, start_angle=45 - RING_TURN)):
        x, y, _ = p.position
        add(f"ring{n}", (x, y, RING_Z - RING_T / 2), UP, SHORT_SCREW, ["ring"], "wm", head="cap", into="through", grip=RING_T, cbore=0)
    return out


def drill(solid, *prefixes):
    cut = [c for i, _, c, _, _ in fasteners() if i.startswith(prefixes)]
    return solid - cut


# ---------------------------------------------------------------- tub: robot.cad.chassis, drawn upside down
# The body hangs from its deck and is closed from below, so the generator's floor is the deck and its lid the belly plate.
def turned(shape):
    """From the robot's frame to the generator's, and back: heights change sign."""
    return shape.mirror(bd.Plane.XY)


def turned_box(at, size):
    (x, y, z), half = at, [v / 2 for v in size]
    return Box3(*(tuple(c + k * h for c, h in zip((x, y, -z), half)) for k in (-1, 1)))


def motor_seat():
    """The gearmotor's place and the slots for its shaft. What holds it are the robot's own solids: the shelf that carries
    the receiver too, with the partition and the rear rib under it. `way` 0: the pocket's rounded corners end in its clearance."""
    m = Gearmotor.of(MOTOR)
    return MotorSeat("motor", m, N20_X, AXLE_Y, -AXLE_Z, (), 0, CORNER_GAP, CORNER_GAP, slot_gap=AXLE_SLOT_R - m.collar_r, way=0)


def battery_bay():
    """Ribs at both ends of the pack and round its front corners, and a ledge at each end that keeps it off the deck.
    The partition is behind it."""
    body, end = turned_box((0, BAT_Y, BAT_Z), BAT), BAT[0] / 2 + BAT_GAP
    up, wide = BAT[2] / 2, (BAT_LIP + RIB) / 2
    sides = [Stop(s, BAT[1] / 2 + BAT_GAP + RIB, RIB, up, BAT_GAP) for s in (-1, 1)]
    lips = [Stop(1, wide, RIB, up + BAT_LIP_Z, BAT_GAP, s * (end + RIB - wide), axis=1) for s in (-1, 1)]
    return Cradle("battery", body, ((-end, RIB - end), (end - RIB, end)), RIB, up, BAT_GAP, BAT_GAP, (*sides, *lips))


def esc_bay():
    """The weapon ESC on edge at the side wall: two ribs on its inner face, a stop at each end that clears the leads."""
    size = (WESC[2], WESC[0], WESC[1])
    body = turned_box(WESC_AT, size)
    ribs = [Stop(1, WESC_RIB / 2, RIB, -RIB_Z - body.lo[2], BAT_GAP, s * (WESC[0] / 2 - WESC_RIB_IN)) for s in (-1, 1)]
    ends = [Stop(s, WESC[2] / 2, RIB, WESC[1] / 2 - WESC_STOP_Z, BAT_GAP, -BAT_GAP, axis=1) for s in (-1, 1)]
    return Cradle("weapon esc", body, (), gap=BAT_GAP, stops=(*ribs, *ends))


PLAN = body_plan()
CHASSIS = Chassis(
    Shell(PLAN, WALL, -Z_TOP, -Z_ROOF, -Z_FLOOR, tuple(Post(x, y, BOSS_R, square=True) for x, y in BASE_SCREWS),
          corner_r=FILLET_R, notch_r=FILLET_R),
    Lid(PLAN, -Z_FLOOR, -Z_BASE), motors=(motor_seat(),), bays=(battery_bay(), esc_bay()))


def outside():
    """The body as a block, its deck edge rounded."""
    s = CHASSIS.shell.block()
    return s.fillet(EDGE_R, s.faces().sort_by(bd.Axis.Z)[0].edges())


def motor_shelves():
    """Per side: a shelf over the gearmotors (it also carries the receiver) and the partition ahead of them."""
    top, y1 = AXLE_Z + N20_H / 2 + CORNER_GAP, PART_Y + RIB / 2
    x = N20_X - N20_BACK + WIRE_GAP, (BODY_W - WALL) / 2
    s = span(*x, AXLE_Y - SHELF_REAR, y1, top, top + SHELF_T) + span(*x, PART_Y - RIB / 2, y1, RIB_Z, top + SHELF_T)
    return s + s.mirror(bd.Plane.YZ)


def flared(width, reach):
    """Rib outline from inside the rear wall to y = reach, rounded out into the wall's inner face."""
    face, foot = BODY_REAR + WALL, width + 4 * FILLET_R
    root = bd.Pos(0, face - WALL / 4) * bd.Rectangle(foot, WALL / 2)
    s = root + bd.Pos(0, (face + reach) / 2) * bd.Rectangle(width, reach - face + SNUG, align=(MID, MID))
    corner = [v for v in s.vertices() if abs(v.Y - face) < SNUG and abs(v.X) < foot / 2 - SNUG]
    return bd.fillet(corner, FILLET_R)


def rear_stops():
    """Per side: the rib that keeps the gearmotor from sliding back, rooted in the rear wall and the shelf."""
    x, top = N20_X - N20_BACK + RIB_REAR, AXLE_Z + N20_H / 2 + CORNER_GAP + SHELF_T / 2
    reach = AXLE_Y - N20_W / 2 - CORNER_GAP
    plan, side = flared(RIB, reach), flared(top - RIB_Z, reach)
    s = bd.Pos(x + RIB / 2, 0, 0) * bd.extrude(plan, Z_TOP) & bd.Pos(0, 0, (top + RIB_Z) / 2) * bd.Rot(0, -90, 0) * bd.extrude(side, BODY_W, both=True)
    return s + s.mirror(bd.Plane.YZ)


def esc_hold():
    """Rib over the weapon ESC, from the side wall to its inner ribs."""
    x, y, z = WESC_AT
    return span((WALL - BODY_W) / 2, x + WESC[2] / 2 + BAT_GAP + RIB, y - WESC_HOLD / 2, y + WESC_HOLD / 2, z + WESC[1] / 2 + BAT_GAP, Z_TOP - EDGE_R)


def switch_boss():
    x, y, z = SW_AT
    return slab((SW[0] + 2 * RIB, SW[1] + 2 * RIB, Z_TOP - EDGE_R - (z - SW[2] / 2)), (x, y), z - SW[2] / 2)


def switch_cut():
    x, y, _ = SW_AT
    recess = bd.Pos(x, y, Z_TOP - SW_SINK) * bd.extrude(bd.SlotOverall(*SW_RECESS), SW_SINK)
    return [slab((SW[0], SW[1], Z_TOP), (x, y), Z_ROOF / 2), recess]


def rx_notches():
    dx, y0, roof = RX_NOTCH
    n = span(OPEN_X / 2 - 2 * RIB, OPEN_X / 2 + dx, y0, OPEN_Y1 - RIB, Z_ROOF - 2 * FILLET_R, Z_TOP - roof)
    n = bd.fillet(n.edges(), FILLET_R)
    return n + n.mirror(bd.Plane.YZ)


def ball_end(at):
    """Round end of the insert bore, in place of a sharp shoulder; the screw tip runs free in it."""
    hole = next(c for i, _, c, _, _ in fasteners() if i == f"base{BASE_SCREWS.index(at)}")
    bore = next(f for f in hole.faces() if f.geom_type == bd.GeomType.CYLINDER and abs(f.radius - INSERT_HOLE_R) < SNUG)
    return bd.Pos(*at, bore.bounding_box().max.Z) * bd.Sphere(INSERT_HOLE_R)


def motor_pad():
    """Thick spot under the weapon motor that runs into the thinner roof with a FILLET_R round."""
    z, step = Z_TOP - MOTOR_PAD, MOTOR_PAD - (Z_TOP - Z_ROOF)
    r = WM_BOLT_X + WIRE_GAP + math.sqrt(FILLET_R ** 2 - (FILLET_R - step) ** 2)
    return post(r, (0, 0), z, Z_TOP - EDGE_R) - bd.Pos(0, 0, Z_ROOF - FILLET_R) * bd.Torus(r, FILLET_R)


def opening():
    s = span(-OPEN_X / 2, OPEN_X / 2, OPEN_Y0, OPEN_Y1, RX_Z - RX[2] / 2 - SNUG, 2 * Z_TOP)
    return bd.fillet(s.edges().filter_by(bd.Axis.Z), FILLET_R)


def round_corners(body):
    """All round the rear hatch screws, upright corners first; then the inside of the deck."""
    x, y = HATCH_SCREWS[0]

    def at_screw(e):
        p = e.position_at(0.5)
        return math.hypot(abs(p.X) - x, p.Y - y) < 2 * BOSS_R

    picks = (lambda e: at_screw(e) and abs(e.tangent_at(0.5).Z) > UPRIGHT, at_screw, lambda e: abs(e.position_at(0.5).Z + Z_ROOF) < SNUG)
    return reduce(soften, picks, one(body))


def tub():
    bosses = [post(BOSS_R, p, Z_TOP - HATCH_BOSS_H, Z_TOP - EDGE_R) for p in HATCH_SCREWS]
    own = [motor_pad(), motor_shelves(), rear_stops(), esc_hold(), switch_boss(), *bosses]
    s = turned(CHASSIS.tub([turned(a) for a in own], block=outside(), finish=round_corners))
    s -= [*[ball_end(p) for p in BASE_SCREWS], opening(), *switch_cut(), rx_notches(), bearing_seat(), lock_hole()]
    return one(drill(one(s), "hatch", "base", "wm"))


def base_plate():
    skirt = post(BELL_R + BELL_GAP + RIB, (0, 0), Z_BASE, Z_FLOOR + BELL_SKIRT_H)
    bell = post(BELL_R + BELL_GAP, (0, 0), 0, Z_TOP)
    s = turned(CHASSIS.lid([turned(skirt)], [turned(bell)]))
    x_stop = N20_X - N20_BACK - SNUG
    stop = span(-x_stop, x_stop, AXLE_Y - BACK_STOP_W / 2, AXLE_Y + BACK_STOP_W / 2, Z_FLOOR, Z_FLOOR + BACK_STOP_H)
    return one(drill(soften(one(s)) + stop - lock_hole(), "base"))


def hatch_foot():
    return bd.Pos(0, (HATCH_Y0 + HATCH_Y1) / 2) * bd.Rectangle(HATCH_X, HATCH_Y1 - HATCH_Y0)


def hatch_plan():
    """Foot of the box and its three screw lugs in one outline."""
    y = (HATCH_Y0 + HATCH_Y1) / 2
    plan = hatch_foot()
    for x, yl in HATCH_SCREWS:
        # a finger with a round end, running from inside the box out to the screw
        root = (0, yl) if x else (0, y)
        length, turn = math.hypot(x - root[0], yl - root[1]), 0 if x else 90
        plan += bd.Pos((x + root[0]) / 2, (yl + root[1]) / 2, 0) * bd.Rot(0, 0, turn) * bd.SlotCenterToCenter(length, 2 * HATCH_LUG_R)
    return plan.clean()


def leaning(plan, height):
    """Plan raised from the top of the foot, with the box's draft on every side."""
    return bd.Pos(0, 0, Z_TOP + HATCH_LAND) * bd.extrude(plan, height - HATCH_LAND, taper=math.degrees(math.atan2(HATCH_DRAFT, HATCH_H - HATCH_LAND)))


def hatch():
    """Raised box over the receiver, held by three screws through lugs at its foot."""
    s = one(leaning(hatch_plan(), HATCH_LUG_H) + leaning(hatch_foot(), HATCH_H))
    s = s.fillet(HATCH_BLEND, inside_corners(s))
    s += bd.extrude(s.faces().sort_by(bd.Axis.Z)[0], HATCH_LAND)
    front = RX_Y + RX[1] / 2 + FINGER_GAP
    finger = span(*HATCH_FINGER, front, front + FINGER_T, RX_Z, Z_TOP)
    s = soften(one(s + finger + finger.mirror(bd.Plane.YZ)), lambda e: abs(e.position_at(0.5).Z - Z_TOP) < SNUG)
    return one(drill(s, "hatch"))


# ---------------------------------------------------------------- weapon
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
    # the sketch is drawn as seen from below, so it is turned over: from above the rim grows clockwise up to the tooth, as in the photos
    seen_from_below = bd.Rot(0, 0, RING_TURN) * bd.extrude(ring_sketch(), RING_T)
    s = bd.Pos(0, 0, RING_Z - RING_T / 2) * seen_from_below.mirror(bd.Plane.YZ)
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
