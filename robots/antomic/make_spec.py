"""Antomic (AWS lifter) as a buildable spec: yellow printed tub + lid, red printed lifter (side arms + front scoop)
hinged at the rear, driven directly by a CS07 servo through a printed coupler on the right, steel pivot pin on the
left; 2 x N10 drive, 2S 180 LiPo, Malenki Nano, BBB switch. Run: python3 robots/antomic/make_spec.py"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = json.load(open(os.path.join(HERE, "spec.json")))

Y = "#f2dc3a"
R = "#d8324a"


def box(sx, sy, sz, x=0, y=0, z=0):
    return {"type": "place", "shape": {"type": "box", "size": [sx, sy, sz]}, "at": [x, y, z], "rot": [0, 0, 0]}


def cylx(r, length, x, y, z):
    return {"type": "place", "shape": {"type": "cylinder", "radius": r, "height": length}, "at": [x, y, z], "rot": [0, 90, 0]}


def cylz(r, h, x, y, z):
    return {"type": "place", "shape": {"type": "cylinder", "radius": r, "height": h}, "at": [x, y, z], "rot": [0, 0, 0]}


def yz_prism(pts, x0, x1):
    """outline in (y, z), extruded along x from x0 to x1"""
    return {"type": "place", "shape": {"type": "prism", "points": [[p[0], p[1]] for p in pts], "height": x1 - x0},
            "at": [(x0 + x1) / 2, 0, 0], "rot": [90, 0, 90]}


# ---- frame: x left+, y forward, z up, axles at z 0. The layout follows the AWS 65/67/68 photos: chamfered loaf
# shell, two rails over the deck joined by a screwed rear plate, 3-facet scoop hung on the rails by 4 screws.
T = 1.6                        # printed wall
SERVO_OFF = 6.0                # CS07 output axis to case centre
GAP = 0.5                      # running clearance
R2 = math.sqrt(2.0)
WR, WW = 13.5, 8.0             # wheel radius / width
FLOOR = -WR
WX, WY = 38.4, -23.0           # wheel centre
MX = WX - 17.7                 # N10 centre: its shaft reaches through the wheel
# shell envelope: side profile (vertical rear, flat deck, 45 deg nose) x cross section (vertical sides, top chamfers)
XO, XD, ZC = 40.0, 33.0, 14.0  # half width at the sides / at the deck, chamfer start height
Y0 = -48.8                     # rear wall
ZB, ZD = FLOOR + 2.0, 26.9     # belly / deck top
ZT = ZD - T                    # tub rim = lid underside
# scoop: 45 deg face (plane y + z = CF), half width WTOP at the top edge and WTIP at the floor, cheeks folded back
TS = 1.8                       # scoop plate
CF = 39.7
ZTOP, ZTIP = 22.0, FLOOR + 0.3
WTOP, WTIP, WCHEEK = 32.0, 42.0, 46.0
KC = 1.5                       # cheek fold: mm back per mm outward
PAD = 6.5                      # rail section under the plate / behind the scoop face
CR = CF - TS * R2              # scoop inner face
CP = CR - PAD * R2             # rail pad inner face
CS = CP - 0.8 * R2             # shell nose plane
# lifter hinge = servo output axis
PIV = [0.0, -37.0, 19.0]
RX0, RX1 = 20.0, 26.0          # rail |x|
ZR = ZD + 0.7                  # rail underside
ZP = ZR + PAD                  # rail top = plate underside
TP = 2.0                       # rear plate
PY0, PY1 = -40.0, -23.0        # rear plate y


def envelope(d, z0, z1):
    """Shell envelope inset by d (deck inset only through z1)."""
    side = yz_prism([(Y0 + d, z0), (CS - d * R2 - z0, z0), (CS - d * R2 - z1, z1), (Y0 + d, z1)], -XO - 5, XO + 5)
    k = (XO - XD) / (ZD - ZC)          # chamfer lean
    e = d * math.hypot(1.0, k)
    xc = lambda z: XO + k * ZC - k * z - e
    zc = ZC + (d - e) / k
    sec = [(XO - d, z0), (XO - d, zc), (xc(z1), z1)]
    pts = sec + [(-x, z) for x, z in reversed(sec)]
    cross = {"type": "place", "shape": {"type": "prism", "points": [[x, z] for x, z in pts], "height": 200},
             "at": [0, 0, 0], "rot": [90, 0, 0]}
    return {"type": "intersect", "items": [side, cross]}


def scoop_loft(d, z0, z1):
    """Solid behind the scoop's three facets, moved inward by d."""
    def section(z):
        w = WTOP + (WTIP - WTOP) * (ZTOP - z) / (ZTOP - ZTIP)
        yf = CF - z - d * R2
        # cheek line y = y1 - KC * x through the face's side edge, moved inward by about d
        y1 = CF - z + KC * w - d * math.hypot(1.0, KC)
        xe = (y1 - yf) / KC
        xo = WCHEEK - d
        yc = y1 - KC * xo
        return {"z": z, "spline": False, "points": [[-xo, -60], [xo, -60], [xo, yc], [xe, yf], [-xe, yf], [-xo, yc]]}
    return {"type": "loft", "ruled": True, "sections": [section(z0), section(z1)]}


# ---- tub
well_r = WR + 1.5
WELL_Y = (WY - WR - 1.5, WY + WR + 1.5)
WELL_XI = WX - WW / 2 - 1.2    # inner face of the well
WELL_YC, WELL_LY = (WELL_Y[0] + WELL_Y[1]) / 2, WELL_Y[1] - WELL_Y[0]
ZF = ZB + T                    # floor top
wells, solids = [], []
for s in (1, -1):
    xm, wx = s * (WELL_XI + 10), 20.0
    wells.append(box(wx, WELL_LY, well_r - ZB + 2, xm, WELL_YC, (ZB - 2 + well_r) / 2))
    solids.append(box(wx + T, WELL_LY + 2 * T, well_r + T - ZB, xm - s * T / 2, WELL_YC, (ZB + well_r + T) / 2))
    # hinge boss over the well roof, gusseted back to the well wall
    xb = RX1 + GAP
    solids.append({"type": "place", "shape": {"type": "prism", "height": 7.5, "points":
                  [[s * xb, PIV[2] + 3.6], [s * xb, PIV[2] - 3.6], [s * (WELL_XI - T / 2), PIV[2] - 3.6 - (WELL_XI - T / 2 - xb)],
                   [s * (XO + 3), PIV[2] - 3.6 - (WELL_XI - T / 2 - xb)], [s * (XO + 3), PIV[2] + 3.6]]},
                  "at": [0, PIV[1], 0], "rot": [90, 0, 0]})
    # motor seat rails under the gearbox + end stop
    solids += [box(18.0, 1.6, -6.0 - ZF, s * (WELL_XI - T - 9.0), WY + yy, (ZF - 6.0) / 2) for yy in (-3.5, 3.5)]
    solids.append(box(T, 10.0, 8.0, s * (MX - 10.55 - 0.3 - T / 2), WY, ZF + 4.0))
# lid bosses, insert bores
BOSS = [(s * 29.8, yb) for s in (1, -1) for yb in (Y0 + 4.3, -5.0)]
solids += [cylz(3.2, 8.0, bx, by, ZT - 4.0) for bx, by in BOSS]
# battery cradle behind the nose: rails round the pack + two bridges over it
BAT = [0.0, 12.0, ZF + 5.0]
solids += [box(T, 18.6, 10.6, s * (14.3 + T / 2), BAT[1], ZF + 5.3) for s in (1, -1)]
solids += [box(9.6, T, 10.6, s * 11.1, BAT[1] - 9.3 - T / 2, ZF + 5.3) for s in (1, -1)]
solids += [box(28.6 + 2 * T, 4.0, T, 0, BAT[1] + yy, ZF + 10.3 + T / 2) for yy in (-5.0, 3.0)]
# servo saddle: servo lies along y, output (+x) on the hinge axis; the lid closes the top
SERVO = [-6.5, PIV[1] + SERVO_OFF, PIV[2]]
SX0, SX1 = SERVO[0] - 11.35, SERVO[0] + 6.0
SZ0 = SERVO[2] - 6.0
SY0, SY1 = SERVO[1] - 16.0, SERVO[1] + 16.0
solids += [box(T, SY0 + 14 - (Y0 + T / 2), SZ0 - ZF, x, (SY0 + 14 + Y0 + T / 2) / 2, (SZ0 + ZF) / 2) for x in (SX0 + 2, SX1 - 2)]
solids += [box(SX1 - SX0 + 2 * T, 3.0, SZ0 - ZF, (SX0 + SX1) / 2, SY1 - 1.0, (SZ0 + ZF) / 2),
           box(SX1 - SX0 + 2 * T, T, ZT - GAP - ZF, (SX0 + SX1) / 2, SY1 + 0.25 + T / 2, (ZT - GAP + ZF) / 2),
           box(1.3, 18.0, SZ0 + 8 - ZF, SX0 - 0.25 - 0.65, Y0 + 9.5, (SZ0 + 8 + ZF) / 2)]
SW = [15.0, Y0 + T + 2.3, 2.0]
tub_shape = {"type": "subtract",
             "base": {"type": "union", "items": [{"type": "subtract", "base": envelope(0, ZB, ZT), "cut": [envelope(T, ZF, ZT + 1)]},
                                                 {"type": "intersect", "items": [envelope(0.4, ZB + 0.2, ZT), {"type": "union", "items": solids}]}]},
             "cut": wells
             + [cylx(1.9, 8.0, s * (WELL_XI - T / 2), WY, 0.0) for s in (1, -1)]                  # shaft holes
             + [cylx(1.5, 16.0, s * (RX1 + 8), PIV[1], PIV[2]) for s in (1, -1)]                  # hinge pin bores
             + [box(7.0, 6, 5.0, SW[0], Y0 + T / 2, SW[2])]
             + [cylz(1.6, 3.1, bx, by, ZT - 1.5) for bx, by in BOSS] + [cylz(1.15, 6.0, bx, by, ZT - 5.0) for bx, by in BOSS]}

# ---- horn slot and rail slots in the deck (long enough for the rails' rear ends to swing back)
HX0 = SERVO[0] + 11.35 + 0.3
HX1 = HX0 + 4.0
HW = 5.6                       # horn head width under the plate
SLOT_Y = (Y0 + T + 0.2, PIV[1] + 4.0 + 1.0)
lid_shape = {"type": "subtract",
             "base": {"type": "intersect", "items": [envelope(0, ZB, ZD), box(200, 200, T, 0, 0, ZT + T / 2)]},
             "cut": [cylz(1.2, 4, bx, by, ZT) for bx, by in BOSS]
             + [box(xb - xa + 2 * GAP, SLOT_Y[1] - SLOT_Y[0], 6, (xa + xb) / 2, sum(SLOT_Y) / 2, ZT)
                for xa, xb in ((RX0, RX1), (-RX1, -RX0), ((HX0 + HX1 - HW) / 2, (HX0 + HX1 + HW) / 2))]}

# ---- lifter
YE = 4.0                       # half width of the rail's rear leg (eye radius)
rail_pts = [(PIV[1] - YE, PIV[2]), (PIV[1] - YE, ZP), (-2.0, ZP), (CR - ZTOP + 1.0, ZTOP - 1.0), (CR + 4.0, -4.0),
            (CP + 4.0, -4.0), (CP - ZR, ZR), (PIV[1] + YE, ZR), (PIV[1] + YE, PIV[2])]
SCREW_Z = (16.0, 2.0)          # scoop screws, heights on the face
PLATE_Y = (PY0 + 3.5, PY1 - 3.5)
XR = (RX0 + RX1) / 2
TAP = 0.8                      # M2 thread-forming pilot radius


def face_cyl(r, x, z, depth, start=0.0):
    """cylinder normal to the scoop face, from the outer face inward"""
    m = (start - depth) / 2 / R2
    return {"type": "place", "shape": {"type": "cylinder", "radius": r, "height": depth + start}, "at": [x, CF - z + m, z + m], "rot": [-45, 0, 0]}


def rail(s):
    xa, xb = sorted((s * RX0, s * RX1))
    return {"type": "subtract", "base": {"type": "union", "items": [yz_prism(rail_pts, xa, xb), cylx(YE, xb - xa, s * XR, PIV[1], PIV[2])]},
            "cut": [cylx(1.7, 20, s * XR, PIV[1], PIV[2])] + [face_cyl(TAP, s * XR, z, 8.2) for z in SCREW_Z]
            + [cylz(TAP, 2 * 6.2, s * XR, y, ZP) for y in PLATE_Y]}


YCH = 19.0                     # rear edge of the cheeks
cut_back = yz_prism([(CF - ZTOP - 0.5, ZTOP + 1), (YCH, 10.0), (YCH, FLOOR - 5), (70, FLOOR - 5), (70, ZTOP + 1)], -60, 60)
scoop_shape = {"type": "subtract", "base": {"type": "intersect", "items": [
                   {"type": "subtract", "base": scoop_loft(0, ZTIP, ZTOP), "cut": [scoop_loft(TS, ZTIP - 1, ZTOP + 1)]}, cut_back]},
               "cut": [face_cyl(1.2, s * XR, z, 6, 6) for s in (1, -1) for z in SCREW_Z]}
XH = (HX0 + HX1) / 2
plate_shape = {"type": "subtract", "base": box(2 * RX1, PY1 - PY0, TP, 0, (PY0 + PY1) / 2, ZP + TP / 2),
               "cut": [cylz(1.2, 8, x, y, ZP) for x in (-XR, XH, XR) for y in PLATE_Y]}
HB0 = PIV[1] + 3.0             # horn head starts ahead of the hinge so it never dips into the deck
horn_shape = {"type": "subtract", "base": {"type": "union", "items": [
                  cylx(YE, HX1 - HX0, XH, PIV[1], PIV[2]),
                  yz_prism([(PIV[1] - YE, PIV[2]), (HB0, ZP), (HB0 + 5.0, ZP), (PIV[1] + YE, PIV[2])], HX0, HX1),
                  box(HW, PY1 - PY0, PAD, XH, (PY0 + PY1) / 2, ZP - PAD / 2)]},
              "cut": [cylx(1.0, 3.0, HX0 + 1.4, PIV[1], PIV[2])] + [cylz(TAP, 2 * 6.2, XH, y, ZP) for y in PLATE_Y]}

wheel_shape = {"type": "subtract", "base": cylx(WR, WW, 0, 0, 0), "cut": [cylx(1.5, WW + 2, 0, 0, 0)]}

J = {"kind": "revolute", "axis": [1, 0, 0], "pivot": PIV, "min": 0, "max": 40, "default": 0}
MOVES = {"parent": "lifter", "material": "petg", "process": "fdm", "color": R, "at": [0, 0, 0], "rot": [0, 0, 0]}
parts = [
    {"id": "tub", "kind": "structure", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": Y,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": tub_shape, "label": "yellow printed tub: chamfered sides, 45 deg nose, wheel wells, hinge bosses, battery cradle, servo saddle"},
    {"id": "lid", "kind": "armor", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": Y,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": lid_shape, "label": "yellow deck, 4 x M2 into heat-sets, slots for the rails and the servo horn"},
    {"id": "lifter", "kind": "weapon", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": R,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": scoop_shape, "joint": J, "actuated_by": "servo",
     "weapon": {"kind": "lifter", "motor": "servo"}, "label": "red printed scoop: 45 deg face with two folded cheeks, 4 screws into the rails"},
    {"id": "rail_l", "kind": "structure", "print_orientation": "+x", "shape": rail(1), "label": "left lifter rail, hinge eye to scoop", **MOVES},
    {"id": "rail_r", "kind": "structure", "print_orientation": "+x", "shape": rail(-1), "label": "right lifter rail, hinge eye to scoop", **MOVES},
    {"id": "rear_plate", "kind": "structure", "print_orientation": "+z", "shape": plate_shape, "label": "red rear plate, 4 silver screws to the rails, 2 black screws to the servo horn", **MOVES},
    {"id": "horn", "kind": "structure", "print_orientation": "+x", "shape": horn_shape, "label": "red servo horn: hub on the output spline, up through the deck slot to the rear plate", **MOVES},
] + [
    {"id": f"pivot_pin_{n}", "kind": "pin", "material": "steel", "process": "cots", "stock": "M3 x 14 dowel", "color": "#9aa3a8",
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": cylx(1.5, 14.0, s * (RX0 + 0.5 + 7.0), PIV[1], PIV[2]), "label": "hinge pin"} for n, s in (("l", 1), ("r", -1))
] + [
    {"id": "servo", "kind": "servo", "catalog": "servo_cs07", "at": SERVO, "rot": [90, 0, 90], "retained": "pocket"},
    {"id": "motor_l", "kind": "motor", "catalog": "n10_2200rpm_6v", "at": [MX, WY, 0], "rot": [0, 0, 0]},
    {"id": "motor_r", "kind": "motor", "catalog": "n10_2200rpm_6v", "at": [-MX, WY, 0], "rot": [0, 0, 180]},
    {"id": "wheel_l", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": Y,
     "at": [WX, WY, 0], "rot": [0, 0, 0], "shape": wheel_shape,
     "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [WX, WY, 0], "min": 0, "max": 360, "default": 0}},
    {"id": "wheel_r", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": Y,
     "at": [-WX, WY, 0], "rot": [0, 0, 0], "shape": wheel_shape,
     "joint": {"kind": "revolute", "axis": [-1, 0, 0], "pivot": [-WX, WY, 0], "min": 0, "max": 360, "default": 0}},
    {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180", "at": BAT, "rot": [0, 0, 180], "retained": "pocket"},
    {"id": "esc", "kind": "esc", "catalog": "bbb_malenki_nano", "at": [0.0, BAT[1] - 2.0, ZF + 10.3 + T + 1.3], "rot": [0, 0, 0]},
    {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "at": SW, "rot": [90, 0, 0], "tool_free": True, "marked": True,
     "label": "BBB switch, lever out through the rear wall slot, marked ON/OFF"},
]
conns = [
    {"a": "motor_l", "b": "wheel_l", "method": "press_fit", "interference_mm": 0.0, "mechanical_key": True, "reason": "the printed TPU hub has a D-bore matching the flat of the 3 mm N10 D-shaft: the flat carries the drive torque, the snug bore stops it walking off; pushed on by hand"},
    {"a": "motor_r", "b": "wheel_r", "method": "press_fit", "interference_mm": 0.0, "mechanical_key": True, "reason": "the printed TPU hub has a D-bore matching the flat of the 3 mm N10 D-shaft: the flat carries the drive torque, the snug bore stops it walking off; pushed on by hand"},
    {"a": "motor_l", "b": "tub", "method": "tape", "reason": "the N10 gearbox is bonded (CA + kapton wrap) flat on the tub floor and butts against the well wall, which takes the thrust of side hits"},
    {"a": "motor_r", "b": "tub", "method": "tape", "reason": "the N10 gearbox is bonded (CA + kapton wrap) flat on the tub floor and butts against the well wall, which takes the thrust of side hits"},
    {"a": "servo", "b": "tub", "method": "tape", "reason": "the servo case is bonded (double-sided foam + CA) on its printed saddle; the ears bear on the saddle end so lifting torque reacts into the tub"},
    {"a": "servo", "b": "horn", "method": "shaft", "mechanical_key": True, "reason": "the horn hub carries the servo spline, is pressed on the output and held by the horn screw; the spline carries the lifting torque into the rear plate"},
    *[{"a": f"pivot_pin_{n}", "b": "tub", "method": "press_fit", "interference_mm": 0.0, "reason": "steel M3 dowel pressed from the side into the hinge boss over the wheel well; carries the rail's share of the lift load in shear"} for n in "lr"],
    *[{"a": f"rail_{n}", "b": f"pivot_pin_{n}", "method": "none", "reason": "the rail's rear eye turns freely on the pin (0.2 mm clearance) as the lifter hinge"} for n in "lr"],
    {"a": "battery", "b": "tub", "method": "interlock", "mechanical_key": True, "reason": "the LiPo slides into the printed cradle: rails on three sides, the front wall and two bridges over the top hold it on all six sides"},
    {"a": "esc", "b": "tub", "method": "tape", "reason": "the 2.3 g Malenki board is held by double-sided foam tape on the flat floor; light enough for tape"},
    {"a": "switch", "b": "tub", "method": "tape", "reason": "the 1 g switch flange is bonded (CA) to the inside of the rear wall with its lever through the slot; the lever pushes it against the wall"},
]
inserts, fasteners = [], []
for i, (bx, by) in enumerate(BOSS):
    inserts.append({"id": f"insert_{i}", "kind": "insert", "catalog": "heatset_m2", "at": [bx, by, ZT - 1.5], "rot": [0, 0, 0]})
    conns.append({"a": f"insert_{i}", "b": "tub", "method": "press_fit", "interference_mm": 0.0, "reason": "M2 brass heat-set insert melted into the printed corner boss bore; carries the lid screw clamp load"})
    fasteners.append({"id": f"bolt_{i}", "designation": "M2x5", "material": "steel", "at": [bx, by, ZT + T], "dir": [0, 0, -1],
                      "through": ["lid"], "threads_into": f"insert_{i}", "tool": "hex1.5", "removable": True, "head": "button",
                      "hole": {"d": 2.0, "length": 5.0, "head": "button", "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "clearance_d": 2.4, "into": "insert", "side": "both", "cbore_d": 3.9, "cbore_depth": 0.0, "grip": 1.6, "insert_d": 3.2, "insert_len": 3.0, "insert_depth": 3.3}})
parts += inserts


def screw(i, at, d, through, into, length, black=False):
    fasteners.append({"id": i, "designation": f"M2x{length}", "material": "steel", "at": at, "dir": d, "through": [through], "threads_into": into,
                      "tool": "hex1.5", "removable": True, "head": "button", **({"color": "#202226"} if black else {})})


INTO = [0, -1 / R2, -1 / R2]
for n, s in (("l", 1), ("r", -1)):
    for k, z in enumerate(SCREW_Z):
        screw(f"scoop_{n}{k}", [s * XR, CF - z, z], INTO, "lifter", f"rail_{n}", 8)
    for k, y in enumerate(PLATE_Y):
        screw(f"plate_{n}{k}", [s * XR, y, ZP + TP], [0, 0, -1], "rear_plate", f"rail_{n}", 8)
for k, y in enumerate(PLATE_Y):
    screw(f"horn_{k}", [XH, y, ZP + TP], [0, 0, -1], "rear_plate", "horn", 8, black=True)
wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 26, "kind": "power", "slack_mm": 8.0},
    {"id": "w_m1", "from": "esc.m1", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_m2", "from": "esc.m2", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_servo", "from": "esc.wpn", "to": "servo.signal", "awg": 28, "kind": "signal", "slack_mm": 6.0},
]
spec = {
    "name": "antomic", "profile": "aws2025",
    "proven_design": {"robot": "Antomic", "evidence": "fought at AWS 65, 67 and 68 (reference photos); servo-driven rear-hinged scoop lifter, 2WD"}, "robot_type": "lifter", "locomotion": "roller",
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "sim": {"forward": [0, 1], "strategy": "lifter", "drive": {"max_rad_s": 150, "torque_Nm": 0.02},
            "lifter": {"group": "lifter", "up_rad": 0.7, "down_rad": 0.0, "torque_Nm": 0.15, "lock": ["lifter"]}},
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": conns,
    "reference": OLD.get("reference", []),
}
json.dump(spec, open(os.path.join(HERE, "spec.json"), "w"), indent=1)
print("wrote spec.json", len(parts), "parts")
