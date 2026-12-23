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
PAD_T = CORE_Z - MOTOR_H / 2  # TPU pad between motor and top plate
WALL = 2.0
RIB = 1.6
POD_WALL = 3.0
BUMPER_WALL = 2.6
FIT = 0.15                    # sliding fit per side
WHEEL_GAP = 1.1               # running clearance round a wheel
GAP = 0.3                     # between neighbouring prints
SHEET_T, SHEET_R = 0.8, 2.0   # titanium ramp, inside bend radius
FLOOR_Z = -WHEEL_R
LIP_GAP = 0.4

# ---- bought parts -------------------------------------------------------------------------------------------------
MOTOR_FACE, MOTOR_BACK, SHAFT_END = 11.25, 11.25, 20.25   # from the motor's origin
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
MOTOR_X = TONGUE - WALL - MOTOR_FACE
WHEEL_X = TONGUE + (HALF_W - POD_WALL - TONGUE) / 2
BOLT_X = 19.5
BOLT_DY = 9.0
MOTOR_BOLTS = [(s * BOLT_X, y + e * BOLT_DY) for y in MOTOR_YS.values() for e in (1, -1) for s in (1, -1)]
BAND_BOLT_X, BAND_BOLT_Y = 43.6, 5.3
BAND_BOLTS = [(s * BAND_BOLT_X, e * BAND_BOLT_Y) for e in (1, -1) for s in (1, -1)]
BOSS_R = 3.0
FRONT_Y = MOTOR_YS["f"] + BOLT_DY + BOSS_R
SWITCH_Y = MOTOR_YS["f"]
SWITCH_Z = CORE_Z - SWITCH_FLANGE_TOP
SWITCH_INSERT_Z = 2.2        # top of the inserts under the switch ears, below its body
BAY_Y = (MOTOR_YS["f"] + MOTOR_YS["r"]) / 2
SNUG = 0.25                   # play per side round the battery and the ESC
POST = RIB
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
RAMP_BOLTS_S = (0.24, 0.60)   # along the ramp, as a fraction from its top edge
RAMP_BOLT_IN = 5.7            # behind the ramp's outer face
RIB_IN, RIB_OUT = MOTOR_W / 2 + FIT, MOTOR_W / 2 + FIT + RIB
HEEL = RIB
FLANGE_END = 0.72             # flanges stop here, as a fraction of the ramp, so they stay off the floor
TAB_X, TAB_Z = 26.4, 0.0      # screw that ties each pod to the core's front wall, hidden behind the ramp
TAB_T = 2.4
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


def ramp_point(s, inward):
    """(y, z) at fraction `s` down the ramp, `inward` mm behind its outer face."""
    a = math.radians(RAMP_DEG)
    return (RAMP_TOP_Y + s * RAMP_RUN - inward * math.sin(a), RAMP_TOP_Z - s * RAMP_DROP - inward * math.cos(a))


RAMP_BOLTS = [ramp_point(s, RAMP_BOLT_IN) for s in RAMP_BOLTS_S]


def wheel_wells():
    """The space the four wheels turn in, grown by the running clearance."""
    out = []
    for y in MOTOR_YS.values():
        for s in (1, -1):
            out.append(bd.Pos(s * WHEEL_X, y, 0) * bd.Rot(0, 90, 0)
                       * bd.Cylinder(WHEEL_R + WHEEL_GAP, WHEEL_W + 2 * WHEEL_GAP - 0.2))
    return out


# ---- carbon plates ------------------------------------------------------------------------------------------------
def plate_outline(rear_y, notch_y, notch_mouth, notch_floor):
    half = [(notch_floor, notch_y), (notch_mouth, rear_y), (TONGUE, rear_y), (TONGUE, -BAND), (HALF_W, -BAND),
            (HALF_W, BAND), (TONGUE, BAND), (TONGUE, FRONT_Y)]
    return half + [(-x, y) for x, y in reversed(half)]


def plate(top):
    z0 = CORE_Z if top else -CORE_Z - PLATE_T
    z1 = z0 + PLATE_T
    clear = GAP + bumper_inset()
    lean_at = (z0 if top else z0) + POD_Z
    rear = REAR_Y - LEAN * lean_at + clear
    notch = NOTCH_Y - LEAN * lean_at + clear
    p = prism_xy(plate_outline(rear, notch, LOBE_IN + 2.4, NOTCH_IN + 1.8), z0, z1)
    p = bd.fillet(p.edges().filter_by(bd.Axis.Z), 0.8)
    p -= holes(MOTOR_BOLTS + BAND_BOLTS, M2_CLEAR, z0 - 1, z1 + 1)
    if top:
        p -= holes([(0, SWITCH_Y + e * SWITCH_EARS / 2) for e in (1, -1)], M2_CLEAR, z0 - 1, z1 + 1)
        w = LEVER[0] + 1.0
        slot = bd.extrude(bd.SlotOverall(LEVER[1] + LEVER_TRAVEL + w / 2, w, rotation=90), PLATE_T + 2)
        p -= bd.Pos(0, SWITCH_Y + LEVER_Y - LEVER_TRAVEL / 2, z0 - 1) * slot
    return p


# ---- core ---------------------------------------------------------------------------------------------------------
def scarf(e, clear=0.0):
    """Lug of the bumper (e = -1) or pod (e = +1) on the right: its underside climbs at 45 degrees to the middle."""
    n = clear * math.sqrt(2)
    y0 = e * BAND
    z_mid = -CORE_Z + BAND - GAP / 2
    pts = [(y0, -CORE_Z - n), (e * (GAP / 2 - clear), z_mid - n), (e * (GAP / 2 - clear), CORE_Z + clear),
           (y0, CORE_Z + clear)]
    return prism_yz(pts, TONGUE + GAP - clear, HALF_W + clear)


def core():
    z0, z1 = -CORE_Z, CORE_Z
    fr, rr = MOTOR_YS["f"], MOTOR_YS["r"]
    side_in = TONGUE - WALL
    rear_wall = rr - RIB_OUT
    c = slab(-TONGUE, TONGUE, rear_wall, FRONT_Y, z0, z0 + FLOOR_T)
    c += slab(-TONGUE, TONGUE, FRONT_Y - RIB, FRONT_Y, z0, z1)
    c += slab(-TONGUE, TONGUE, rear_wall, rear_wall + RIB, z0, z1)
    # side walls; the rear ends lean back with the bumper and carry the top plate's tail
    y_low = REAR_Y - LEAN * (POD_Z - CORE_Z) + bumper_inset() + 2 * GAP
    c += both(prism_yz([(FRONT_Y, z0), (FRONT_Y, z1), (y_low - 2 * CORE_Z * LEAN, z1), (y_low, z0)], side_in, TONGUE))
    # motor pockets: a rib each side, heel stops behind the can
    heel = MOTOR_X - MOTOR_BACK - FIT
    for y in (fr, rr):
        for e in (1, -1):
            c += both(slab(heel, side_in + 0.1, y + e * RIB_IN, y + e * RIB_OUT, z0, z1))
            c += both(slab(heel - HEEL, heel, y + e * 4.6, y + e * RIB_OUT, z0, z1))
    # bolt columns
    for x, y in MOTOR_BOLTS:
        c += bd.Pos(x, y, 0) * bd.Cylinder(BOSS_R, 2 * CORE_Z)
    # wide band: a ridge that the bumper and pod lugs sit on
    blunt = BAND - 0.8           # no knife edge where the lug slopes meet the plate
    ridge = slab(TONGUE - 0.1, HALF_W, -blunt, blunt, z0, z1)
    ridge -= [scarf(1, GAP / 2), scarf(-1, GAP / 2)]
    hollow = BAND - 2.6 * math.sqrt(2)
    ridge -= prism_yz([(-hollow, z0 - 0.1), (hollow, z0 - 0.1), (0, z0 + hollow)], TONGUE + 0.8, BAND_BOLT_X - BOSS_R)
    c += both(ridge)
    # shelves that hold the battery and the ESC up against the top plate, with stops round them
    for (cx, cy, cz), (lx, ly, lz) in ((BATTERY_AT, BATTERY), (ESC_AT, ESC)):
        seat, half = cz - lz / 2, ly / 2 + SNUG
        for e in (1, -1):
            x = cx + e * (lx / 2 - 3.5)
            for k in (1, -1):          # open in the middle, so wires pass underneath
                c += slab(x - POST / 2, x + POST / 2, cy + k * WIRE_WAY, cy + k * (half + POST), z0, seat)
                c += slab(x - POST / 2, x + POST / 2, cy + k * half, cy + k * (half + POST), z0, seat + 0.7 * lz)
    stop = 1.5
    for x in (DIVIDER_X, ESC_AT[0] + ESC[0] / 2 + SNUG + POST / 2):
        c += slab(x - POST / 2, x + POST / 2, BAY_Y - stop, BAY_Y + stop, z0, ESC_AT[2] + 1)
    # posts under the switch ears, bored for heat-set inserts; they stop short of the switch body and its pins
    ear_z = CORE_Z - SWITCH_FLANGE[2]
    for e in (1, -1):
        y = SWITCH_Y + e * SWITCH_EARS / 2
        post = bd.Pos(0, y, (z0 + ear_z) / 2) * bd.Cylinder(BOSS_R, ear_z - z0)
        post -= slab(-BOSS_R, BOSS_R, SWITCH_Y - SWITCH_BODY_L / 2 - FIT, SWITCH_Y + SWITCH_BODY_L / 2 + FIT,
                     SWITCH_INSERT_Z, CORE_Z)
        c += post
        c -= bd.Pos(0, y, SWITCH_INSERT_Z - INSERT_L / 2) * bd.Cylinder(INSERT_R, INSERT_L + 0.02)
        c -= bd.Pos(0, y, ear_z - 5) * bd.Cylinder(M2_CLEAR, 10)
    # seat for the pod screw in the front wall
    c += both(slab(TAB_X - BOSS_R, TONGUE, FRONT_Y - INSERT_L - 1.2, FRONT_Y, TAB_Z - BOSS_R, TAB_Z + BOSS_R))
    # floor windows under the battery and the ESC
    for (cx, cy, _), (lx, ly, _) in ((BATTERY_AT, BATTERY), (ESC_AT, ESC)):
        c -= slab(cx - lx / 2 + 6, cx + lx / 2 - 6, cy - ly / 2, cy + ly / 2, z0 - 1, z0 + FLOOR_T + 0.01)
    # shaft slots, open at the top so the motors drop in
    for y in (fr, rr):
        w = 2 * (2.0 + 0.3)
        slot = slab(side_in - 0.1, TONGUE + 0.1, y - w / 2, y + w / 2, 0, z1 + 1)
        slot += bd.Pos(TONGUE - WALL / 2, y, 0) * bd.Rot(0, 90, 0) * bd.Cylinder(w / 2, WALL + 0.2)
        c -= both(slot)
    c -= both(bd.Pos(TAB_X, FRONT_Y - INSERT_L / 2, TAB_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(INSERT_R, INSERT_L + 0.02))
    c -= holes(MOTOR_BOLTS + BAND_BOLTS, M2_CLEAR, z0 - 1, z1 + 1)
    return c - wheel_wells()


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


def bumper():
    f = -BAND - GAP / 2
    t = bumper_inset()
    half = [(NOTCH_IN, NOTCH_Y), (LOBE_IN, REAR_Y), (HALF_W, REAR_Y), (HALF_W, f)]
    outer = leaning(half + [(-x, y) for x, y in reversed(half)], f)
    f2 = f + 1
    xi = HALF_W - BUMPER_WALL
    inner = [(NOTCH_IN + 1.4, NOTCH_Y + t), (LOBE_IN + 1.4, REAR_Y + t), (xi, REAR_Y + t), (xi, f2)]
    b = outer - leaning(inner + [(-x, y) for x, y in reversed(inner)], f2)
    b = bd.fillet(b.edges().filter_by(lambda e: abs(abs(e.center().X) - HALF_W) < 0.01
                                      and abs(e.tangent_at(0.5).Z) > 0.5 and e.center().Y < f - 5), 2.5)
    b = b + both(scarf(-1) + slab(xi, HALF_W, f - 1, -BAND, -CORE_Z, CORE_Z))
    b -= wheel_wells()
    return b - holes([p for p in BAND_BOLTS if p[1] < 0], M2_CLEAR, -POD_Z - 1, POD_Z + 1)


def pod():
    """Right front pod: outer wall of the front wheel well, cut to the ramp's back face."""
    xi = HALF_W - POD_WALL
    back = SHEET_T + FIT
    y_top, z_top = ramp_point(0, back)
    a = math.radians(RAMP_DEG)

    def on_ramp(z):
        return y_top + (z_top - z) / math.tan(a)
    toe = -POD_Z + 2.0
    ch = 3.0
    y0 = BAND + GAP / 2
    pts = [(y0, -POD_Z), (y0, POD_Z - ch), (y0 + ch, POD_Z), (on_ramp(POD_Z), POD_Z), (on_ramp(toe), toe),
           (on_ramp(toe), -POD_Z)]
    p = prism_yz(pts, xi, HALF_W)
    # the outer edge along the ramp follows the sheet's bend
    p = bd.fillet(p.edges().filter_by(lambda e: abs(e.center().X - HALF_W) < 0.01 and abs(e.tangent_at(0.5).Y) > 0.1
                                      and abs(e.tangent_at(0.5).Z) > 0.1 and e.center().Y > RAMP_TOP_Y), SHEET_R)
    p += scarf(1)
    p += slab(xi, HALF_W, BAND, y0 + 1, -CORE_Z, CORE_Z)
    p -= holes([(BAND_BOLT_X, BAND_BOLT_Y)], M2_CLEAR, -POD_Z - 1, POD_Z + 1)
    # inner tab ahead of the wheel, screwed to the core's front wall
    y1 = TAB_Y + TAB_T
    p += slab(TAB_X - BOSS_R, xi + 0.1, TAB_Y, y1, TAB_Z - CORE_Z + 1, TAB_Z + 4.5)
    p += slab(TAB_X - BOSS_R, TONGUE, FRONT_Y + 0.05, y1, TAB_Z - CORE_Z + 1, TAB_Z + 4.5)
    p -= bd.Pos(TAB_X, y1, TAB_Z) * bd.Rot(90, 0, 0) * bd.Cylinder(M2_CLEAR, 20)
    p -= wheel_wells()
    for y, z in RAMP_BOLTS:
        p -= bd.Pos(HALF_W - INSERT_L / 2 + 0.5, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(INSERT_R, INSERT_L + 1)
    return p


# ---- ramp ---------------------------------------------------------------------------------------------------------
def ramp():
    """One titanium sheet: a full-width face, both edges folded back along the pods."""
    t, r = SHEET_T, SHEET_R
    x_out = HALF_W + FIT + t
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
    cut, relief = FLANGE_END * RAMP_LEN, 1.2
    s -= slab(-x_out - 1, x_out + 1, -FLANGE - 1, 1, cut, RAMP_LEN + 1)
    lip = slab(-x_out + r + t, x_out - r - t, -t, 0, cut, cut + relief) + slab(-x_out, x_out, -t, 0, cut + relief, RAMP_LEN)
    lip = bd.fillet(lip.edges().filter_by(bd.Axis.Y).group_by(bd.Axis.Z)[-1], 3.0)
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
    ribs, groove = 40, 0.6
    w = bd.extrude(bd.Circle(WHEEL_R), WHEEL_W / 2, both=True)
    pocket = bd.Circle(WHEEL_R - 3.4) - bd.Circle(4.4)
    web = 3.0
    for z in (web / 2, -WHEEL_W / 2):
        w -= bd.Pos(0, 0, z) * bd.extrude(pocket, WHEEL_W / 2 - web / 2)
    cutter = bd.PolarLocations(WHEEL_R, ribs) * bd.Box(2 * groove, 0.9, WHEEL_W + 1)
    w -= cutter
    bore = bd.Circle(SHAFT_R + 0.05) - bd.Pos(0, SHAFT_FLAT + 0.05 + 2) * bd.Rectangle(6, 4)
    w -= bd.Pos(0, 0, -WHEEL_W) * bd.extrude(bore, 2 * WHEEL_W)
    # local z -> +x, local y (flat side) -> +z
    return bd.Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * w


def pad():
    """TPU strip clamped between a motor and the top plate."""
    return bd.Box(2 * MOTOR_FACE - 3, MOTOR_W - 1.0, PAD_T)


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


def title_ink():
    w, h, pitch, stroke = 2.9, 2.8, 4.5, 0.75
    out = None
    for i, ch in enumerate("RAMMSTEIN"):
        x0 = (i - 4) * pitch - w / 2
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
