"""Rammstein: every fabricated part, from named dimensions. `spec.json` calls build(part=...).

Frame: x = robot's right, y = forward (steel-grey ramp end), z = up, z = 0 on the wheel axles, millimetres.
Scale comes from the switch: its two M2 ears are 15 mm apart and show in AWS 71; all other lengths are photo ratios
(camera fit over AWS 71, right way up, and AWS 72, upside down). See README.md.

Build-up (as in the photos): two carbon plates sandwich a flat printed core; the bolts either side of each motor pair
clamp the motors. The rear bumper and the two front pods are separate prints, each held by a lug under the plates' wide
band. The ramp is one bent titanium sheet screwed sideways into the front pods.
"""
from __future__ import annotations

import math

import build123d as bd

# ---- masters (photo fit) ------------------------------------------------------------------------------------------
HALF_W = 47.5                 # outside of the printed sides
TONGUE = 32.0                 # half width of the carbon plate between the wheels
BAND = 10.0                   # half length of the plate's full-width band
WHEEL_R, WHEEL_W = 13.5, 9.0
MOTOR_YS = {"f": 23.0, "r": -24.5}
POD_Z = 11.5                  # half height of bumper and pods
RAMP_TOP_Y, RAMP_TOP_Z = 35.6, 12.0
RAMP_TIP_Y = 63.8
LOBE_IN, NOTCH_IN = 18.2, 8.5   # half widths of the rear notch: mouth, floor
REAR_Y, NOTCH_Y = -45.7, -36.6  # bumper outline at its bottom face
LEAN = 1.0                    # rear face runs back 1 mm per mm of height (45 degrees)

# ---- stack --------------------------------------------------------------------------------------------------------
PLATE_T = 1.0
CORE_Z = 6.2                  # half height of the core between the plates
MOTOR_H, MOTOR_W = 10.0, 12.0
FLOOR_T = CORE_Z - MOTOR_H / 2
TREAD_N, TREAD_DEPTH, TREAD_GAP = 40, 0.6, 0.8
RIM, HUB_R, WEB = 3.4, 4.4, 3.0   # wheel section
BORE_FIT = 0.05
PAD_T = CORE_Z - MOTOR_H / 2  # TPU pad between motor and either plate
WALL = 2.0
RIB = 1.6
POD_WALL = 3.0
BUMPER_WALL = 2.6
FIT = 0.15                    # sliding fit per side
WHEEL_GAP = 1.1               # running clearance round a wheel
RAMP_FIT = 0.08               # folded flanges sit on the pods; the screws pull them home
MOTOR_FIT = 0.33              # per side: lets the square gearbox pass the CORNER_R corners of its pocket
GAP = 0.3                     # between neighbouring prints
SHEET_T, SHEET_R = 0.8, 2.0   # titanium ramp, inside bend radius
FLOOR_Z = -WHEEL_R
LIP_GAP = 0.4

# ---- bought parts -------------------------------------------------------------------------------------------------
MOTOR_FACE, MOTOR_BACK = 10.55, 10.55   # gearbox face and can end, from the motor's origin
SHAFT_BOSS_R = 2.0
SHAFT_R, SHAFT_FLAT = 1.5, 1.0
BATTERY = (28.0, 18.0, 10.0)
ESC = (23.0, 16.0, 5.0)
SWITCH_EARS = 15.0
SWITCH_FLANGE = (5.8, 20.0, 0.5)
SWITCH_FLANGE_TOP = 2.25
SWITCH_BODY_L = 10.6
LEVER = (3.0, 2.9)
LEVER_TRAVEL = 3.0
LEVER_Y = 1.75
M2_CLEAR, M2_HEAD_R = 1.2, 1.9
INSERT_R, INSERT_L = 1.5, 3.0

# ---- derived ------------------------------------------------------------------------------------------------------
BIG = 60.0                    # past the robot's edge in any direction
PLAN_R = 1.35                 # same in the core's plan, larger so the floor fillet runs round it
CORNER_R = 1.08               # smallest inside corner in a load path
MOTOR_X = TONGUE - WALL - MOTOR_FIT - MOTOR_FACE
WHEEL_X = TONGUE + (HALF_W - POD_WALL - TONGUE) / 2
BOLT_X = 19.5
BOLT_DY = 9.0
MOTOR_BOLTS = [(s * BOLT_X, y + e * BOLT_DY) for y in MOTOR_YS.values() for e in (1, -1) for s in (1, -1)]
BAND_BOLT_X, BAND_BOLT_Y = 44.4, 5.2
BAND_BOLTS = [(s * BAND_BOLT_X, e * BAND_BOLT_Y) for e in (1, -1) for s in (1, -1)]
BOSS_R = 3.0
LUG_IN, LUG_Y = 39.8, 8.2     # lugs of bumper and pods under the wide band: inner face, half length
LUG_R = 1.4                   # inside corners round the lugs
LUG_BEVEL = 2.4               # 45 degree underside, so the lug prints without support
LUG_STEP = BAND + CORNER_R + 0.15   # guards rise to full height here, clear of the plates
CORE_TAIL_Y = -41.4           # core side walls stop here, so the leaning bumper lifts straight off
PLATE_CORNER_R = 0.8
NOTCH_CLEAR = (2.4, 1.8)      # plate notch wider than the bumper's: mouth, floor
FRONT_Y = MOTOR_YS["f"] + BOLT_DY + BOSS_R
SWITCH_Y = MOTOR_YS["f"]
SWITCH_BOLTS = [(0, SWITCH_Y + e * SWITCH_EARS / 2) for e in (1, -1)]
SWITCH_Z = CORE_Z - SWITCH_FLANGE_TOP
SWITCH_INSERT_Z = 1.2        # top of the inserts under the switch ears, a fillet below its body
BAY_Y = (MOTOR_YS["f"] + MOTOR_YS["r"]) / 2
SNUG = 0.25                   # play per side round the battery and the ESC
POST = RIB
STOP = 1.5                    # half width of the end stops, between the wires
WIRE_WAY = 3.5                # half width of the wire tunnel under the ESC and the battery
BATTERY_AT = (-TONGUE + WALL + SNUG + BATTERY[0] / 2, BAY_Y, CORE_Z - 0.2 - BATTERY[2] / 2)
DIVIDER_X = BATTERY_AT[0] + BATTERY[0] / 2 + SNUG + POST / 2
ESC_AT = (DIVIDER_X + POST / 2 + SNUG + ESC[0] / 2, BAY_Y, CORE_Z - 0.2 - ESC[2] / 2)
RAMP_TIP_Z = FLOOR_Z + LIP_GAP + 0.75 * SHEET_T   # the sheet's back corner is its lowest point
RAMP_DROP = RAMP_TOP_Z - RAMP_TIP_Z
RAMP_RUN = RAMP_TIP_Y - RAMP_TOP_Y
RAMP_LEN = math.hypot(RAMP_DROP, RAMP_RUN)
RAMP_DEG = math.degrees(math.atan2(RAMP_DROP, RAMP_RUN))
FLANGE = 8.8                  # flange height, from the ramp's outer face
RAMP_BOLTS_S = (0.15, 0.60)   # along the ramp, as a fraction from its top edge
RAMP_BOLT_IN = 5.7            # behind the ramp's outer face
RIB_IN, RIB_OUT = MOTOR_W / 2 + MOTOR_FIT, MOTOR_W / 2 + MOTOR_FIT + RIB
HEEL, HEEL_REACH = 2.0, 3.2   # stop behind each motor can: thickness, width past the rib
EDGE_LAND = 1.0               # blunt end on the bumper's 45 degree edges
FLANGE_END = 0.72             # flanges stop here, as a fraction of the ramp, so they stay off the floor
TAB_X, TAB_Z = 26.4, -2.3      # screw that ties each pod to the core's front wall, hidden behind the ramp
TAB_T = 2.4
TAB_BOTTOM, TAB_TOP = TAB_Z - BOSS_R, TAB_Z + BOSS_R
POD_CHAMFER, POD_TOE = 3.0, 2.0
BUMPER_EDGE_R = 2.5
RELIEF, LIP_R = 1.2, 3.0      # ramp: bend relief slot, corner radius of the lip
TAB_Y = MOTOR_YS["f"] + WHEEL_R + WHEEL_GAP


# ---- helpers ------------------------------------------------------------------------------------------------------
def slab(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def both(solid):
    """The part and its mirror image across the centre plane."""
    return solid + bd.mirror(solid, bd.Plane.YZ)


def prism_xy(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def prism_yz(points, x0, x1):
    """(y, z) outline extruded from x0 to x1."""
    face = bd.make_face(bd.Polyline(*[(x0, y, z) for y, z in points], close=True))
    return bd.extrude(face, x1 - x0, dir=(1, 0, 0))


def holes(points, r, z0, z1):
    return [bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0) for x, y in points]


def insert_bore(depth):
    """Bore for a heat-set insert that ends at the origin, entered from -z; past the insert it tapers to screw clearance."""
    taper = 2 * (INSERT_R - M2_CLEAR)
    return (bd.Pos(0, 0, -depth / 2) * bd.Cylinder(INSERT_R, depth) + bd.Pos(0, 0, taper / 2) * bd.Cone(INSERT_R, M2_CLEAR, taper)
            + bd.Pos(0, 0, INSERT_L / 2) * bd.Cylinder(M2_CLEAR, INSERT_L))


def ramp_point(s, inward):
    """(y, z) at fraction `s` down the ramp, `inward` mm behind its outer face."""
    a = math.radians(RAMP_DEG)
    return (RAMP_TOP_Y + s * RAMP_RUN - inward * math.sin(a), RAMP_TOP_Z - s * RAMP_DROP - inward * math.cos(a))


def concave_edges(part, keep=lambda e: True):
    """Straight inside edges between two flat faces."""
    owners = {}
    for f in part.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    out = []
    probe = 0.02
    for e, fs in owners.items():
        if len(fs) != 2 or e.geom_type != bd.GeomType.LINE or any(f.geom_type != bd.GeomType.PLANE for f in fs):
            continue
        m, t = e.position_at(0.5), e.tangent_at(0.5)
        n0, n1 = (f.normal_at(m) for f in fs)
        d = t.cross(n0)
        if not fs[0].is_inside(m + d * probe):
            d = -d
        if d.dot(n1) > probe and keep(e):
            out.append(e)
    return out


def soften(part, keep=lambda e: True, r=CORNER_R):
    """Fillet every inside edge that takes the radius; the rest stay as they are."""
    for e in concave_edges(part, keep):
        c = e.center()
        same = [x for x in part.edges() if (x.center() - c).length < 1e-4 and abs(x.length - e.length) < 1e-3]
        try:
            q = bd.fillet(same, r)
        except (ValueError, RuntimeError):
            continue
        if q.is_valid and len(q.solids()) == len(part.solids()):
            part = q
    return part


RAMP_BOLTS = [ramp_point(s, RAMP_BOLT_IN) for s in RAMP_BOLTS_S]


# ---- carbon plates ------------------------------------------------------------------------------------------------
def plate_outline(rear_y, notch_y, notch_mouth, notch_floor):
    half = [(notch_floor, notch_y), (notch_mouth, rear_y), (TONGUE, rear_y), (TONGUE, -BAND), (HALF_W, -BAND),
            (HALF_W, BAND), (TONGUE, BAND), (TONGUE, FRONT_Y)]
    return half + [(-x, y) for x, y in reversed(half)]


def plate(top):
    z0 = CORE_Z if top else -CORE_Z - PLATE_T
    z1 = z0 + PLATE_T
    clear = GAP + bumper_inset()
    lean_at = z0 + POD_Z
    rear = REAR_Y - LEAN * lean_at + clear
    notch = NOTCH_Y - LEAN * lean_at + clear
    p = prism_xy(plate_outline(rear, notch, LOBE_IN + NOTCH_CLEAR[0], NOTCH_IN + NOTCH_CLEAR[1]), z0, z1)
    p = bd.fillet(p.edges().filter_by(bd.Axis.Z), PLATE_CORNER_R)
    p -= holes(MOTOR_BOLTS + BAND_BOLTS, M2_CLEAR, z0 - 1, z1 + 1)
    if top:
        p -= holes(SWITCH_BOLTS, M2_CLEAR, z0 - 1, z1 + 1)
        w = LEVER[0] + 1.0
        slot = bd.extrude(bd.SlotOverall(LEVER[1] + LEVER_TRAVEL + w / 2, w, rotation=90), PLATE_T + 2)
        p -= bd.Pos(0, SWITCH_Y + LEVER_Y - LEVER_TRAVEL / 2, z0 - 1) * slot
    return p


# ---- core ---------------------------------------------------------------------------------------------------------
def lug(e):
    """Right-hand lug of the bumper (e = -1) or pod (e = +1): it lies between the plates, one bolt through it."""
    section = [(HALF_W, -CORE_Z), (HALF_W, CORE_Z), (LUG_IN, CORE_Z), (LUG_IN, LUG_BEVEL - CORE_Z),
               (LUG_IN + LUG_BEVEL, -CORE_Z)]
    body = bd.extrude(bd.make_face(bd.Polyline(*[(x, 0, z) for x, z in section], close=True)), LUG_Y - GAP / 2,
                      dir=(0, 1, 0))
    body = bd.Pos(0, GAP / 2, 0) * body
    body += slab(HALF_W - BUMPER_WALL, HALF_W, GAP / 2, LUG_STEP + 1, -CORE_Z, CORE_Z)
    return body if e > 0 else bd.mirror(body, bd.Plane.XZ)


TOL = 1e-3                    # two edges or faces closer than this are the same
UP = 0.5                      # a face whose normal rises more than this looks up


def plan_rounded(part, r):
    """The same prism with every inside corner of its plan rounded: grow by r, shrink by r."""
    box = part.bounding_box()
    top = bd.Sketch() + [f for f in part.faces() if f.normal_at().Z > 0.5 and abs(f.center().Z - box.max.Z) < 1e-3]
    grown = bd.offset(top, r, kind=bd.Kind.ARC)
    return bd.extrude(bd.offset(grown, -r, kind=bd.Kind.ARC), box.size.Z, dir=(0, 0, -1))


def round_floor(part, z, r):
    """Fillet where walls and posts stand on a floor whose top is at `z`."""
    floors = [f for f in part.faces() if abs(f.center().Z - z) < TOL and f.normal_at().Z > UP]
    rising = {e for f in part.faces() if f not in floors and f.bounding_box().max.Z > z + r and f.bounding_box().min.Z > z - TOL
              for e in f.edges()}
    chains = []
    for e in rising:
        if abs(e.center().Z - z) > TOL or not any(e in f.edges() for f in floors):
            continue
        ends = {tuple(round(c, 3) for c in v) for v in (e @ 0, e @ 1)}
        touching = [c for c in chains if c[1] & ends]
        chains = [c for c in chains if c not in touching]
        chains.append((sum((c[0] for c in touching), [e]), ends.union(*(c[1] for c in touching))))
    for chain, _ in chains:
        mine = [e for e in part.edges() if any((e.center() - k.center()).length < TOL for k in chain)]
        for radius in (r, r / 2):
            try:
                q = bd.fillet(mine, radius)
            except (ValueError, RuntimeError):
                continue
            if q.is_valid and len(q.solids()) == len(part.solids()):
                part = q
                break
    return part


def rounded_slab(*box, axis=bd.Axis.Z, r=CORNER_R):
    """Cutter whose pocket corners along `axis` come out round."""
    b = slab(*box)
    return bd.fillet(b.edges().filter_by(axis), r)


def walls():
    """Everything of the core that stands the full height between the plates."""
    z0, z1 = -CORE_Z, CORE_Z
    heel = MOTOR_X - MOTOR_BACK - MOTOR_FIT
    c = both(slab(TONGUE - WALL, TONGUE, CORE_TAIL_Y, FRONT_Y, z0, z1))
    for y in (MOTOR_YS["f"] + RIB_IN, MOTOR_YS["r"] - RIB_OUT):   # the outermost ribs run right across
        c += slab(-TONGUE, TONGUE, y, y + RIB, z0, z1)
    for y in MOTOR_YS.values():
        for e in (1, -1):
            c += both(slab(heel - HEEL, TONGUE - 1, y + e * RIB_IN, y + e * RIB_OUT, z0, z1))
            c += both(slab(heel - HEEL, heel, y + e * (RIB_IN - HEEL_REACH), y + e * RIB_OUT, z0, z1))
    c += holes(MOTOR_BOLTS + SWITCH_BOLTS, BOSS_R, z0, z1)
    # solid corner behind the front wall: seat of the pod screw
    c += both(slab(BOLT_X, TONGUE, MOTOR_YS["f"] + RIB_IN, FRONT_Y, z0, z1))
    block = slab(TONGUE - 1, LUG_IN - GAP, -LUG_Y, LUG_Y, z0, z1)
    block -= slab(TONGUE, LUG_IN - GAP - RIB, RIB - LUG_Y, LUG_Y - RIB, z0 - 1, z1 + 1)
    return c + both(block)


def floor():
    """Core floor, open under the battery and the ESC."""
    z0, z1 = -CORE_Z, -CORE_Z + FLOOR_T
    c = slab(-TONGUE, TONGUE, MOTOR_YS["r"] - RIB_OUT, MOTOR_YS["f"] + RIB_OUT, z0, z1)
    for (cx, cy, _), (lx, ly, _) in ((BATTERY_AT, BATTERY), (ESC_AT, ESC)):
        w = lx / 2 - 2 * WIRE_WAY
        c -= rounded_slab(cx - w, cx + w, cy - ly / 2, cy + ly / 2, z0 - 1, z1 + 1)
    return c


def motor_bays():
    """Pockets through the whole core, their corners just clear of the square gearboxes: the motors lie between TPU pads on the two plates."""
    heel = MOTOR_X - MOTOR_BACK - MOTOR_FIT
    return [rounded_slab(*sorted((s * heel, s * (TONGUE - WALL))), y - RIB_IN, y + RIB_IN, -CORE_Z - 1, CORE_Z + 1)
            for y in MOTOR_YS.values() for s in (1, -1)]


def post(x, y, lx, ly, top):
    """Upright post on the core floor with rounded corners."""
    return bd.Pos(x, y, -CORE_Z) * bd.extrude(bd.RectangleRounded(lx, ly, POST / 3), top + CORE_Z)


def shelves(at, size, inset):
    """Four corner posts, notched so that a flat box sits on them, held up against the top plate."""
    (cx, cy, cz), (lx, ly, lz) = at, size
    half = ly / 2 + SNUG
    reach = half + POST - WIRE_WAY
    posts = [post(cx + e * (lx / 2 - inset), cy + k * (WIRE_WAY + reach / 2), POST, reach, cz) for e in (1, -1) for k in (1, -1)]
    return bd.Part() + posts - slab(cx - lx, cx + lx, cy - half, cy + half, cz - lz / 2, CORE_Z)


def switch_room():
    """Space for the switch: its ears lie flush under the top plate, its body hangs between the two posts."""
    ear, body = BOSS_R + PLAN_R + GAP, SWITCH_BODY_L / 2 + FIT
    room = slab(-ear, ear, SWITCH_BOLTS[1][1] - BOSS_R - 1, FRONT_Y + 1, CORE_Z - SWITCH_FLANGE[2], CORE_Z + 1)
    return room + rounded_slab(-BOSS_R - 1, BOSS_R + 1, SWITCH_Y - body, SWITCH_Y + body, SWITCH_INSERT_Z, CORE_Z + 2,
                               axis=bd.Axis.X)


def core():
    z0, z1 = -CORE_Z, CORE_Z
    c = plan_rounded(walls(), PLAN_R)
    tip = MOTOR_X - MOTOR_BACK - MOTOR_FIT - HEEL
    c = bd.fillet(c.edges().filter_by(bd.Axis.Z).filter_by(lambda e: abs(abs(e.center().X) - tip) < FIT and any(
        abs(abs(e.center().Y - y) - RIB_IN + HEEL_REACH) < FIT for y in MOTOR_YS.values())), POST / 3)
    c += shelves(BATTERY_AT, BATTERY, WIRE_WAY) + shelves(ESC_AT, ESC, POST)
    for x in (DIVIDER_X, ESC_AT[0] + ESC[0] / 2 + SNUG + POST / 2):
        c += post(x, BAY_Y, POST, 2 * STOP, ESC_AT[2] + 1)
    c += floor()
    c = round_floor(c - motor_bays(), z0 + FLOOR_T, CORNER_R)
    c -= switch_room()
    # the switch inserts go in from below, so the screws pull them against a shoulder
    for x, y in SWITCH_BOLTS:
        c -= bd.Pos(x, y, SWITCH_INSERT_Z) * insert_bore(SWITCH_INSERT_Z - z0)
    c -= holes(MOTOR_BOLTS + SWITCH_BOLTS, M2_CLEAR, z0 - 1, z1 + 1)
    c -= both(bd.Pos(TAB_X, FRONT_Y - INSERT_L, TAB_Z) * bd.Rot(90, 0, 0) * insert_bore(INSERT_L))
    # shaft slots, open at the top so the motors drop in
    for y in MOTOR_YS.values():
        w = SHAFT_BOSS_R + GAP
        slot = slab(TONGUE - WALL, TONGUE, y - w, y + w, 0, z1 + 1)
        slot += bd.Pos(TONGUE - WALL / 2, y, 0) * bd.Rot(0, 90, 0) * bd.Cylinder(w, WALL)
        c -= both(slot)
    return c


# ---- bumper and pods ----------------------------------------------------------------------------------------------
def bumper_inset():
    """Wall thickness measured along y: the leaning wall is BUMPER_WALL thick square to its face."""
    return BUMPER_WALL * math.sqrt(1 + LEAN ** 2)


def leaning(points_low, front_y):
    """Prism whose rear points run back with height while its front edge stays put."""
    def ring(z):
        d = LEAN * (z + POD_Z)
        return bd.Polyline(*[(x, y if y == front_y else y - d, z) for x, y in points_low], close=True)
    lo, hi = ring(-POD_Z), ring(POD_Z)
    return bd.loft([bd.make_face(lo), bd.make_face(hi)], ruled=True)


def shifted(points, dy, front_y, z0, z1):
    """Upright prism over the outline with its rear points moved by `dy`."""
    return prism_xy([(x, y if y == front_y else y + dy) for x, y in points], z0, z1)


def bumper():
    f, t = -LUG_STEP, bumper_inset()
    half = [(NOTCH_IN, NOTCH_Y), (LOBE_IN, REAR_Y), (HALF_W, REAR_Y), (HALF_W, f)]
    outline = half + [(-x, y) for x, y in reversed(half)]
    outer = leaning(outline, f) & shifted(outline, EDGE_LAND - 2 * LEAN * POD_Z, f, -POD_Z, POD_Z)
    xi, step = HALF_W - BUMPER_WALL, BUMPER_WALL / 2
    inner = [(NOTCH_IN + step, NOTCH_Y + t), (LOBE_IN + step, REAR_Y + t), (xi, REAR_Y + t), (xi, f + 1)]
    hollow = inner + [(-x, y) for x, y in reversed(inner)]
    b = outer - leaning(hollow, f + 1) - shifted(hollow, -EDGE_LAND, f + 1, -POD_Z, 0)
    b = bd.fillet(b.edges().filter_by(lambda e: abs(abs(e.center().X) - HALF_W) < 1e-2
                                      and abs(e.tangent_at(0.5).Z) > 0.5 and e.center().Y < f - 1
                                      and e.length > EDGE_LAND * 2), BUMPER_EDGE_R)
    b = soften(b + both(lug(-1)), r=LUG_R)
    return b - holes([p for p in BAND_BOLTS if p[1] < 0], M2_CLEAR, -POD_Z, POD_Z)


def pod():
    """Right front pod: outer wall of the front wheel well, cut to the ramp's back face."""
    xi = HALF_W - POD_WALL
    y_top, z_top = ramp_point(0, SHEET_T + FIT)

    def on_ramp(z):
        return y_top + (z_top - z) / math.tan(math.radians(RAMP_DEG))
    toe = POD_TOE - POD_Z
    pts = [(LUG_STEP, -POD_Z), (LUG_STEP, POD_Z - POD_CHAMFER), (LUG_STEP + POD_CHAMFER, POD_Z), (on_ramp(POD_Z), POD_Z),
           (on_ramp(toe), toe), (on_ramp(toe), -POD_Z)]
    p = prism_yz(pts, xi, HALF_W)
    # the outer edge along the ramp follows the sheet's bend
    p = bd.fillet(p.edges().filter_by(lambda e: abs(e.center().X - HALF_W) < 1e-2 and e.center().Y > RAMP_TOP_Y
                                      and min(abs(e.tangent_at(0.5).Y), abs(e.tangent_at(0.5).Z)) > 1e-1), SHEET_R)
    p += lug(1)
    # inner tab ahead of the wheel, screwed to the core's front wall
    y1 = TAB_Y + TAB_T
    p += slab(TAB_X - BOSS_R, xi, TAB_Y, y1, TAB_BOTTOM, TAB_TOP)
    p += slab(TAB_X - BOSS_R, TONGUE, FRONT_Y, y1, TAB_BOTTOM, TAB_TOP)
    p = soften(p, r=LUG_R)
    p -= holes([(BAND_BOLT_X, BAND_BOLT_Y)], M2_CLEAR, -POD_Z, POD_Z)
    p -= bd.Pos(TAB_X, y1, TAB_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(M2_CLEAR, BIG)
    for y, z in RAMP_BOLTS:
        p -= bd.Pos(HALF_W - INSERT_L / 2 + 0.5, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(INSERT_R, INSERT_L + 1)
    return p


# ---- ramp ---------------------------------------------------------------------------------------------------------
def ramp():
    """One titanium sheet: a full-width face, both edges folded back along the pods."""
    t, r = SHEET_T, SHEET_R
    x_out = HALF_W + RAMP_FIT + t
    with bd.BuildPart() as bp:
        with bd.BuildSketch():                                  # x across, y = -depth behind the outer face
            with bd.BuildLine():
                bd.Polyline((-x_out, -FLANGE), (-x_out, 0), (x_out, 0), (x_out, -FLANGE))
                bd.fillet(bd.vertices().filter_by(lambda v: abs(v.Y) < 1e-6), r + t)
                bd.offset(amount=t, side=bd.Side.RIGHT)
            bd.make_face()
        bd.extrude(amount=RAMP_LEN)
    s = bp.part
    # the flanges stop above the floor; a relief slot ends each bend and the lip runs flat to the full width
    cut, relief = FLANGE_END * RAMP_LEN, RELIEF
    s -= slab(-x_out - 1, x_out + 1, -FLANGE - 1, 1, cut, RAMP_LEN + 1)
    lip = slab(-x_out + r + t, x_out - r - t, -t, 0, cut, cut + relief) + slab(-x_out, x_out, -t, 0, cut + relief, RAMP_LEN)
    lip = bd.fillet(lip.edges().filter_by(bd.Axis.Y).group_by(bd.Axis.Z)[-1], LIP_R)
    s += lip
    # local z runs down the ramp, local y is its outward normal
    a = math.radians(RAMP_DEG)
    pl = bd.Plane(origin=(0, RAMP_TOP_Y, RAMP_TOP_Z), x_dir=(1, 0, 0), z_dir=(0, math.cos(a), -math.sin(a)))
    s = pl * s if (pl.y_dir.Z > 0) else bd.Plane(origin=pl.origin, x_dir=(-1, 0, 0), z_dir=pl.z_dir) * s
    for y, z in RAMP_BOLTS:
        s -= bd.Pos(0, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(M2_CLEAR, 2 * x_out + 2)
    return s


# ---- wheel, motor pad ---------------------------------------------------------------------------------------------
def wheel():
    """Ribbed TPU wheel on the x axis: rim, web and D-bored hub in one print; +x is the outside."""
    w = bd.extrude(bd.Circle(WHEEL_R), WHEEL_W / 2, both=True)
    pocket = bd.Circle(WHEEL_R - RIM) - bd.Circle(HUB_R)
    for z in (WEB / 2, -WHEEL_W / 2):
        w -= bd.Pos(0, 0, z) * bd.extrude(pocket, (WHEEL_W - WEB) / 2)
    w -= bd.PolarLocations(WHEEL_R, TREAD_N) * bd.Box(2 * TREAD_DEPTH, TREAD_GAP, 2 * WHEEL_W)
    flat = SHAFT_FLAT + BORE_FIT
    bore = bd.Circle(SHAFT_R + BORE_FIT) - bd.Pos(0, flat + WHEEL_R / 2) * bd.Rectangle(WHEEL_R, WHEEL_R)
    w -= bd.Pos(0, 0, -WHEEL_W) * bd.extrude(bore, 2 * WHEEL_W)
    # local z -> +x, local y (flat side) -> +z
    return bd.Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * w


def pad():
    """TPU strip clamped between a motor and the top plate."""
    return bd.Box(2 * MOTOR_FACE - 2, MOTOR_W - 1, PAD_T)


# ---- stickers -----------------------------------------------------------------------------------------------------
STICKER_T = 0.2
LOGO = (26.0, 25.0)
LOGO_AT = (0.0, -15.0)
TITLE = (44.0, 5.0)
TITLE_AT = (0.0, 7.4)


def bars(segs, w, round_ends=False):
    """Union of strokes `w` wide between the given end points."""
    out = None
    for (x0, y0), (x1, y1) in segs:
        length = math.hypot(x1 - x0, y1 - y0) + w
        shape = bd.SlotOverall(length, w) if round_ends else bd.Rectangle(length, w)
        b = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rot(0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))) * shape
        out = b if out is None else out + b
    return out


# param: organic lettering traced from the photo
def logo_ink():
    """The band's cross: a broken outline round a cross, an R in the middle. Read from the ramp end (x mirrored)."""
    segs = [((-3, 11), (-6, 11)), ((-6, 11), (-6, 7.6)), ((0.5, 11), (4, 11)), ((4, 11), (4, 6)), ((4, 6), (11, 6)),
            ((11, 6), (11, 2)), ((11, -1), (11, -5)), ((11, -5), (4.5, -5)), ((4.5, -5), (4.5, -10.6)),
            ((4.5, -10.6), (0, -10.6)), ((-3.5, -10.6), (-7, -10.6)), ((-7, -10.6), (-7, -7.4)),
            ((-11, 1), (-11, 5.5)), ((-11, 5.5), (1, 5.5)), ((1, 5.5), (0, 0.5)), ((0, 0.5), (2, -5)), ((2, -5), (-2, -5)),
            ((-2, -5), (-4.5, -1)), ((-4.5, -1), (-4.5, -5)), ((-4.5, -5), (-11, -5)), ((-11, -5), (-11, -1.8))]
    return bars(segs, 1.2, round_ends=True)


LETTERS = {  # block capitals as strokes on a 3 x 4 grid
    "R": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 2)), ((3, 2), (0, 2)), ((2, 2), (3, 0))],
    "A": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 0)), ((0, 2), (3, 2))],
    "M": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 0)), ((1.5, 4), (1.5, 0))],
    "S": [((3, 4), (0, 4)), ((0, 4), (0, 2)), ((0, 2), (3, 2)), ((3, 2), (3, 0)), ((3, 0), (0, 0))],
    "T": [((0, 3), (3, 3)), ((1.5, 4), (1.5, 0))],
    "E": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((0, 2), (3, 2)), ((0, 0), (3, 0))],
    "I": [((1.5, 0), (1.5, 4))],
    "N": [((0, 0), (0, 4)), ((0, 4), (3, 4)), ((3, 4), (3, 0))],
}


# param: organic corner probe sizes, no part dimension
def rounded(sketch, r=0.15):
    """Laser radius in every inside corner: the corners with material on more than half of a small circle."""
    probe, n = 0.05, 16
    out = None
    for face in sketch.faces():
        inside = [v for v in face.vertices()
                  if sum(face.is_inside(v.center() + bd.Vector(probe, 0).rotate(bd.Axis.Z, 360 * (k + 0.5) / n))
                         for k in range(n)) > 0.6 * n]
        f = bd.fillet(inside, r) if inside else face
        out = bd.Sketch() + f if out is None else out + f
    return out


TITLE_TEXT = "RAMMSTEIN"
TITLE_GRID = (2.9, 2.8, 4.5, 0.75)   # letter width, height, pitch, stroke


def title_ink():
    w, h, pitch, stroke = TITLE_GRID
    out = None
    for i, ch in enumerate(TITLE_TEXT):
        x0 = (i - (len(TITLE_TEXT) - 1) / 2) * pitch - w / 2
        segs = [tuple((x0 + x * w / 3, (y / 4 - 0.5) * h) for x, y in seg) for seg in LETTERS[ch]]
        letter = bars(segs, stroke)
        out = letter if out is None else out + letter
    return out


def sticker(kind):
    art, (cx, cy), size = ((logo_ink(), LOGO_AT, LOGO) if kind == "logo" else (title_ink(), TITLE_AT, TITLE))
    return CORE_Z + PLATE_T, (cx, cy), size, bd.Rot(0, 0, 180) * rounded(art)


def sticker_back(kind):
    z, (cx, cy), size, _ = sticker(kind)
    return bd.Pos(cx, cy, z) * bd.extrude(bd.Rectangle(*size), STICKER_T)


def sticker_ink(kind):
    z, (cx, cy), _, art = sticker(kind)
    return bd.Pos(cx, cy, z + STICKER_T) * bd.extrude(art, STICKER_T)


PARTS = {
    "core": core, "bumper": bumper, "pod_r": pod, "pod_l": lambda: bd.mirror(pod(), bd.Plane.YZ),
    "top_plate": lambda: plate(True), "bottom_plate": lambda: plate(False), "ramp": ramp,
    "wheel": wheel, "pad": pad,
    "logo": lambda: sticker_back("logo"), "logo_ink": lambda: sticker_ink("logo"),
    "title": lambda: sticker_back("title"), "title_ink": lambda: sticker_ink("title"),
}


def build(part="core", **_):
    return PARTS[part]()
