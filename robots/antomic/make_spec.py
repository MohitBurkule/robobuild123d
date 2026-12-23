"""Antomic (AWS 65-68 lifter) as a buildable spec, shaped from the reference photos: yellow chamfered tub with a 45 deg
nose, lift-out lid, belly hatch under the motors, and a red lifter (scoop, two rails, screwed rear plate, servo horn) hinged
at the rear on two steel pins, coaxial with a CS07 servo. 2 x N10 drive, 2S 180 LiPo, Malenki Nano, BBB switch.
Run: python3 robots/antomic/make_spec.py, then: python3 -m robot fasteners robots/antomic/spec.json --fill"""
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
ZTOP, ZTIP = 22.0, FLOOR + 0.5
WTOP, WTIP, WCHEEK = 32.0, 42.0, 46.0
KC = 1.5                       # cheek fold: mm back per mm outward
TAP = 0.8                      # M2 thread-forming pilot radius
PAD = 6.5                      # rail section under the plate / behind the scoop face
CR = CF - TS * R2              # scoop inner face
CP = CR - PAD * R2             # rail pad inner face
CS = CP - 0.8 * R2             # shell nose plane
TOE = 2.5                      # vertical blunt on the nose foot
# lifter hinge = servo output axis
PIV = [0.0, -37.0, 19.0]
RX0, RX1 = 20.0, 26.0          # rail |x|
ZR = ZD + 0.7                  # rail underside
ZP = ZR + PAD                  # rail top = plate underside
TP = 2.0                       # rear plate
PY0, PY1 = -40.0, -23.0        # rear plate y


def envelope(d, z0, z1):
    """Shell envelope inset by d (deck inset only through z1)."""
    yn = CS - d * R2 - z0           # nose plane at z0, blunted by a vertical toe
    side = yz_prism([(Y0 + d, z0), (yn - TOE, z0), (yn - TOE, z0 + TOE), (CS - d * R2 - z1, z1), (Y0 + d, z1)], -XO - 5, XO + 5)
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
    return {"type": "loft", "ruled": True, "sections": [{"z": z, "spline": False, "points": scoop_outline(d, z)} for z in (z0, z1)]}


def scoop_outline(d, z):
    """Plan outline of the scoop solid at height z."""
    w = WTOP + (WTIP - WTOP) * (ZTOP - z) / (ZTOP - ZTIP)
    yf = CF - z - d * R2
    # cheek line y = y1 - KC * x through the face's side edge, moved inward by about d
    y1 = CF - z + KC * w - d * math.hypot(1.0, KC)
    xe = (y1 - yf) / KC
    xo = WCHEEK - d
    yc = y1 - KC * xo
    return [[-xo, -60], [xo, -60], [xo, yc], [xe, yf], [-xe, yf], [-xo, yc]]


# ---- tub
well_r = WR + 1.5
WELL_Y = (WY - WR - 1.5, WY + WR + 1.5)
WELL_XI = WX - WW / 2 - 1.2    # inner face of the well
WELL_YC, WELL_LY = (WELL_Y[0] + WELL_Y[1]) / 2, WELL_Y[1] - WELL_Y[0]
ZF = ZB + T                    # floor top
MH, MW, CL, TM = 6.0, 5.0, 0.2, 1.4        # N10 half height / half width, pocket clearance, pocket wall
XM0 = MX - 10.55 - CL - TM     # inner end of the motor pocket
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
    # motor pocket, open to the belly hatch: two side walls, roof, inner stop above the terminals
    xl = WELL_XI - T / 2 - XM0
    xc = s * (XM0 + xl / 2)
    solids += [box(xl, TM, MH + CL + TM - ZF, xc, WY + q * (MW + CL + TM / 2), (MH + CL + TM + ZF) / 2) for q in (1, -1)]
    solids.append(box(xl, 2 * (MW + CL + TM), TM, xc, WY, MH + CL + TM / 2))
    solids.append(box(TM, 2 * MW, MH - 2.5 + CL + TM, s * (XM0 + TM / 2 - 0.05), WY, (MH + 2.5 + CL + TM) / 2))
# lid bosses, insert bores
BOSS = [(s * 29.8, yb) for s in (1, -1) for yb in (Y0 + 4.3, -5.0)]
solids += [box(9.4, 6.4 + 2.0 * (by < WY), 8.0, math.copysign(26.6 + 4.7, bx), by - 1.0 * (by < WY), ZT - 4.0) for bx, by in BOSS]   # square, rooted in the shell
# belly hatch: carries the motors on ribs, 4 x M2 countersunk from below into bosses
HATCH = (31.2, Y0 + T + 0.2, -10.5)   # half width, rear, front
HSCREW = [(s * 26.0, y) for s in (1, -1) for y in (Y0 + 5.4, HATCH[2] - 3.5)]
HPAD = 0.8                     # thicker hatch under each countersink
solids += [cylz(3.0, 9.0 - HPAD, hx, hy, ZF + HPAD + (9.0 - HPAD) / 2) for hx, hy in HSCREW]
solids += [box(6.0, HSCREW[0][1] - Y0, 9.0 - HPAD, hx, (HSCREW[0][1] + Y0) / 2, ZF + HPAD + (9.0 - HPAD) / 2) for hx in (HSCREW[0][0], HSCREW[2][0])]
# battery drops in behind the nose: four walls, the lid's nose ribs hold it down
BAT = [0.0, 13.8, ZF + 5.0]
BW, BL = 14.0 + 0.15, 9.0 + 0.15
solids += [box(T, 2 * BL + 2 * T, 8.0, s * (BW + T / 2), BAT[1], ZF + 4.0) for s in (1, -1)]
solids += [box(2 * BW + T, T, 6.5, 0, BAT[1] + BL + T / 2, ZF + 3.25)]
solids += [box(7.0, T, 8.0, s * (BW + T - 3.5), BAT[1] - BL - T / 2, ZF + 4.0) for s in (1, -1)]
# servo saddle: servo lies along y, output (+x) on the hinge axis; the lid closes the top
SERVO = [-6.5, PIV[1] + SERVO_OFF, PIV[2]]
SX0, SX1 = SERVO[0] - 11.35, SERVO[0] + 11.35
SZ0 = SERVO[2] - 6.0
SY0, SY1 = SERVO[1] - 16.0, SERVO[1] + 16.0
XBEAM = 18.0                   # beam posts stand outside the ESC
YB0, YB1 = -21.5, -16.6        # beam under the servo's front end, on the motor pocket roofs
solids += [box(T, SY0 + 14 - (Y0 + T / 2), SZ0 - ZF, x, (SY0 + 14 + Y0 + T / 2) / 2, (SZ0 + ZF) / 2) for x in (SX0 + 2, SERVO[0] + 4.0)]
solids += [box(2 * XBEAM + T, YB1 - YB0, 2.4, 0, (YB0 + YB1) / 2, SZ0 - 1.2)]
solids += [box(T, YB1 - YB0, SZ0 - MH, s * XBEAM, (YB0 + YB1) / 2, (SZ0 + MH) / 2) for s in (1, -1)]
# end stops for the case either side of its ear, and a cheek on the left
solids += [box(xb - xa, T, 11.0, (xa + xb) / 2, SERVO[1] + 11.5 + 0.2 + T / 2, SZ0 + 4.5) for xa, xb in ((SX0, SERVO[0] + 4.8), (SERVO[0] + 8.9, SX1 + T))]
solids += [box(1.3, 18.0, SZ0 + 8 - ZF, SX0 - 0.25 - 0.65, Y0 + 9.5, (SZ0 + 8 + ZF) / 2)]


XN, ZN = 17.0, 2.5             # the lid's nose panel: half width, lower end


def nose_panel(c=0.0, deep=0.0):
    """45 deg panel of the lid between the rails; c = clearance all round, deep = extra depth inward (for the opening)."""
    a = T / R2 + deep
    return yz_prism([(CS - ZD, ZD), (CS - ZN + c, ZN - c), (CS - ZN - a + c, ZN - a - c), (CS - ZT - 2 * a, ZT), (CS - ZT - 2 * a, ZD)],
                    -XN - c, XN + c)


SW = [12.0, Y0 + T + 2.3, ZF + 3.1]   # lever slides sideways; drops out through the belly hatch
tub_shape = {"type": "subtract",
             "base": {"type": "union", "items": [{"type": "subtract", "base": envelope(0, ZB, ZT), "cut": [envelope(T, ZF, ZT + 1)]},
                                                 {"type": "intersect", "items": [envelope(0.4, ZB + 0.2, ZT), {"type": "union", "items": solids}]}]},
             "cut": wells
             + [cylx(1.9, 8.0, s * (WELL_XI - T / 2), WY, 0.0) for s in (1, -1)]                  # shaft slots, open to the belly
             + [box(8.0, 3.8, -ZB + 2, s * (WELL_XI - T / 2), WY, (ZB - 2) / 2) for s in (1, -1)]
             + [box(2 * HATCH[0] + 0.4, HATCH[2] - HATCH[1] + 0.4, 2 * T, 0, (HATCH[1] + HATCH[2]) / 2, ZF - T)]
             + [box(7.2, 7.2, 2 * (HPAD + 0.05), hx, hy, ZF) for hx, hy in HSCREW]
             + [cylz(TAP, 14.0 + HPAD, hx, hy, ZF) for hx, hy in HSCREW]
             + [nose_panel(0.2, 1.0), yz_prism([(CS - ZT, ZT), (CS - ZT - 2.5, ZT - 2.5), (CS - ZT - 2.5, ZT + 1), (CS - ZT, ZT + 1)], -XO - 1, XO + 1)]
             + [cylx(1.5, 16.0, s * (RX1 + 8), PIV[1], PIV[2]) for s in (1, -1)]                  # hinge pin bores
             + [box(7.0, 6, SW[2] + 2.5 - ZB + 2, SW[0], Y0 + T / 2, (SW[2] + 2.5 + ZB - 2) / 2)]
             + [cylz(1.6, 3.1, bx, by, ZT - 1.5) for bx, by in BOSS] + [cylz(1.15, 6.0, bx, by, ZT - 5.0) for bx, by in BOSS]}

# ---- horn slot and rail slots in the deck (long enough for the rails' rear ends to swing back)
HX0 = SERVO[0] + 11.35 + 0.3
HX1 = HX0 + 5.6
HW = HX1 - HX0                 # horn head as wide as the arm: no notch at the neck
SLOT_Y = (Y0 + T, PIV[1] + 4.0 + 1.0)


def slot(sx, sy, sz, x, y, z):
    """through slot with 1.2 mm corner radii"""
    b = box(sx, sy, sz, x, y, z)
    return {**b, "shape": {"type": "fillet", "radius": 1.2, "shape": b["shape"]}}


lid_shape = {"type": "subtract",
             "base": {"type": "union", "items": [
                 {"type": "intersect", "items": [envelope(0, ZB, ZD), box(200, 200, T, 0, CS - ZD + 0.5 - 100, ZT + T / 2)]},
                 nose_panel(),
                 *[yz_prism([(y0, CS - 0.7 - y0), (y1, CS - 0.7 - y1), (y1, BAT[2] + 5.15), (y0, BAT[2] + 5.15)], x - 0.7, x + 0.7)
                   for y0, y1 in [(BAT[1] - BL + 1, BAT[1] + BL - 1.5)] for x in (-9.0, 9.0)]]},
             "cut": [cylz(1.2, 4, bx, by, ZT) for bx, by in BOSS]
             + [slot(xb - xa + 2 * GAP, y1 - SLOT_Y[0], 6, (xa + xb) / 2, (SLOT_Y[0] + y1) / 2, ZT)
                for xa, xb, y1 in ((RX0, RX1, SLOT_Y[1]), (-RX1, -RX0, SLOT_Y[1]), ((HX0 + HX1 - HW) / 2, (HX0 + HX1 + HW) / 2, SLOT_Y[1] + 4.0))]}

# ---- lifter
YE = 4.0                       # half width of the rail's rear leg (eye radius)
rail_pts = [(PIV[1] - YE, PIV[2]), (PIV[1] - 1.0, ZP), (-2.0, ZP), (CR - ZTOP + 1.0, ZTOP - 1.0), (CR + 4.0, -4.0),
            (CR + 4.0 - PAD / R2, -4.0 - PAD / R2), (CP - ZR, ZR), (PIV[1] + YE, ZR), (PIV[1] + YE, PIV[2])]
SCREW_Z = (16.0, 2.0)          # scoop screws, heights on the face
PLATE_Y = (PY0 + 3.5, PY1 - 3.5)
XR = (RX0 + RX1) / 2


def face_cyl(r, x, z, depth, start=0.0):
    """cylinder normal to the scoop face, from the outer face inward"""
    m = (start - depth) / 2 / R2
    return {"type": "place", "shape": {"type": "cylinder", "radius": r, "height": depth + start}, "at": [x, CF - z + m, z + m], "rot": [-45, 0, 0]}


def rounded(shape, axis, radius=1.2):
    return {"type": "round_inside", "radius": radius, "axis": axis, "shape": shape}


def rail(s):
    xa, xb = sorted((s * RX0, s * RX1))
    return {"type": "subtract", "base": rounded({"type": "union", "items": [yz_prism(rail_pts, xa, xb), cylx(YE, xb - xa, s * XR, PIV[1], PIV[2])]}, "x"),
            "cut": [cylx(1.7, 20, s * XR, PIV[1], PIV[2])] + [face_cyl(TAP, s * XR, z, 9.5) for z in SCREW_Z]
            + [cylz(TAP, 2 * d, s * XR, y, ZP) for y, d in zip(PLATE_Y, (6.2, 10.0))]}


YCH = 17.0                     # rear edge of the cheeks


def cheek_trim(z, xe):
    """Plan triangle whose sides meet the cheeks square at x = xe: gives the cheeks a blunt, slanted rear edge."""
    w = WTOP + (WTIP - WTOP) * (ZTOP - z) / (ZTOP - ZTIP)
    c = xe - KC * (CF - z - KC * (xe - w))
    return c + KC * 80, 80.0, -c / KC


def cheek_section(z, xe):
    x, y, apex = cheek_trim(z, xe)
    return [[0, apex], [x, y], [-x, y]]


XE0, XE1 = 32.5, 42.5          # cheek width at the top edge / ZE1
ZE1 = 10.0
ZSIDE = 6.0                    # below this the cheek keeps its full side return
KE = (XE1 - XE0) / (ZTOP - ZE1)
trim = {"type": "loft", "ruled": True, "sections": [{"z": z, "spline": False, "points": cheek_section(z, XE1 + KE * (ZE1 - z))} for z in (FLOOR - 1, ZTOP + 1)]}
cut_back = {"type": "intersect", "items": [box(200, 100, 100, 0, YCH + 50, 0), {"type": "union", "items": [trim, box(200, 200, 50, 0, 0, ZSIDE - 25)]}]}
scoop_shape = {"type": "subtract", "base": {"type": "intersect", "items": [
                   {"type": "subtract", "base": scoop_loft(0, ZTIP, ZTOP), "cut": [scoop_loft(TS, ZTIP - 1, ZTOP + 1)]}, cut_back,
                   {"type": "prism", "points": scoop_outline(0, ZTIP + 1.2), "height": 200}]},
               "cut": [face_cyl(1.2, s * XR, z, 6, 6) for s in (1, -1) for z in SCREW_Z]}
XH = (HX0 + HX1) / 2
plate_shape = {"type": "subtract", "base": {"type": "union", "items": [
                   box(2 * RX1 + 2.8, PY1 - PY0, TP, 0, (PY0 + PY1) / 2, ZP + TP / 2),
                   *[box(1.2, PY1 - PY0, 3.0 + TP, s * (RX1 + 0.8), (PY0 + PY1) / 2, ZP + (TP - 3.0) / 2) for s in (1, -1)]]},
               "cut": [cylz(1.2, 8, x, y, ZP) for x in (-XR, XH, XR) for y in PLATE_Y]}
HB0 = PIV[1] + 3.0             # horn head starts ahead of the hinge so it never dips into the deck
horn_shape = {"type": "subtract", "base": rounded({"type": "union", "items": [
                  cylx(YE, HX1 - HX0, XH, PIV[1], PIV[2]),
                  yz_prism([(PIV[1] - YE, PIV[2]), (HB0, ZP), (HB0 + 5.0, ZP), (PIV[1] + YE, PIV[2])], HX0, HX1),
                  box(HW, PY1 - PY0, PAD, XH, (PY0 + PY1) / 2, ZP - PAD / 2)]}, "x"),
              "cut": [cylx(1.0, 3.0, HX0 + 1.4, PIV[1], PIV[2])] + [cylz(TAP, 2 * d, XH, y, ZP) for y, d in zip(PLATE_Y, (6.2, 10.0))]}

wheel_shape = {"type": "subtract", "base": cylx(WR, WW, 0, 0, 0), "cut": [cylx(1.5, WW + 2, 0, 0, 0)]}

J = {"kind": "revolute", "axis": [1, 0, 0], "pivot": PIV, "min": 0, "max": 36, "default": 0}
hatch_shape = {"type": "subtract", "base": ({"type": "union", "items": [
                   box(2 * HATCH[0], HATCH[2] - HATCH[1], T, 0, (HATCH[1] + HATCH[2]) / 2, ZB + T / 2),
                   *[box(16.0, 1.4, -MH - ZF + 0.4, s * (MX + 0.5), WY + q, (ZF - MH - 0.4) / 2) for s in (1, -1) for q in (-3.4, 3.4)],
                   *[cylz(3.4, T + HPAD, hx, hy, ZB + (T + HPAD) / 2) for hx, hy in HSCREW]]}),
               "cut": [cylz(1.2, 8, hx, hy, ZB) for hx, hy in HSCREW]
               + [{"type": "place", "shape": {"type": "revolve", "profile": [[0, -0.1], [2.15, -0.1], [2.15, 0.05], [1.0, 1.2], [0, 1.2]]}, "at": [hx, hy, ZB], "rot": [0, 0, 0]}
                  for hx, hy in HSCREW]}

MOVES = {"rotates_with": "lifter", "parent": "lifter", "material": "petg", "process": "fdm", "color": R, "at": [0, 0, 0], "rot": [0, 0, 0]}
parts = [
    {"id": "tub", "kind": "structure", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": Y,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": tub_shape,
     "sharp_corners_ok": "the flagged corners are pocket corners that seat square-edged bought parts (LiPo, N10, CS07, switch) with 0.15-0.2 mm clearance, and seams where low locating walls and screw bosses root into the floor and shell; one FDM print, walls loaded in bearing only", "label": "yellow printed tub: chamfered sides, 45 deg nose, wheel wells, hinge bosses, battery cradle, servo saddle"},
    {"id": "lid", "kind": "armor", "material": "petg", "process": "fdm", "print_orientation": "-z", "color": Y,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": lid_shape, "label": "yellow deck, 4 x M2 into heat-sets, slots for the rails and the servo horn"},
    {"id": "hatch", "kind": "structure", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": Y,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": hatch_shape,
     "sharp_corners_ok": "the flagged corners are the feet of the four motor ribs on the 1.6 mm hatch: the ribs only carry the motors in compression, straight down into the plate", "label": "belly hatch: ribs press both N10 up into their pockets, 4 x M2 countersunk"},
    {"id": "lifter", "kind": "weapon", "rotates_with": "lifter", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": R,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": scoop_shape, "joint": J, "actuated_by": "servo",
     "weapon": {"kind": "lifter", "motor": "servo"}, "label": "red printed scoop: 45 deg face with two folded cheeks, 4 screws into the rails"},
    {"id": "rail_l", "kind": "other", "print_orientation": "+x", "shape": rail(1), "label": "left lifter rail, hinge eye to scoop", **MOVES},
    {"id": "rail_r", "kind": "other", "print_orientation": "+x", "shape": rail(-1), "label": "right lifter rail, hinge eye to scoop", **MOVES},
    {"id": "rear_plate", "kind": "other", "print_orientation": "-z", "shape": plate_shape, "sharp_corners_ok": "the lip corner seats the square top edge of the rail; the lip bears sideways on the rail flank, a radius there would lift the plate off the rail", "label": "red rear plate, 4 silver screws to the rails, 2 black screws to the servo horn", **MOVES},
    {"id": "horn", "kind": "other", "print_orientation": "+x", "shape": horn_shape, "label": "red servo horn: hub on the output spline, up through the deck slot to the rear plate", **MOVES},
] + [
    {"id": f"pivot_pin_{n}", "kind": "pin", "material": "steel", "process": "cots", "stock": "M3 x 14 dowel", "color": "#9aa3a8",
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": cylx(1.5, 14.0, s * (RX0 + 0.5 + 7.0), PIV[1], PIV[2]), "label": "hinge pin"} for n, s in (("l", 1), ("r", -1))
] + [
    {"id": "servo", "kind": "servo", "catalog": "servo_cs07", "at": SERVO, "rot": [90, 0, 90], "retained": "pocket",
     "exposed": True, "exposed_reason": "the lifter servo and its red horn sit in the open deck window on the real robot (AWS 67 and 68 photos)"},
    {"id": "motor_l", "kind": "motor", "catalog": "n10_2200rpm_6v", "at": [MX, WY, 0], "rot": [0, 0, 0]},
    {"id": "motor_r", "kind": "motor", "catalog": "n10_2200rpm_6v", "at": [-MX, WY, 0], "rot": [0, 0, 180]},
    {"id": "wheel_l", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": Y,
     "at": [WX, WY, 0], "rot": [0, 0, 0], "shape": wheel_shape,
     "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [WX, WY, 0], "min": 0, "max": 360, "default": 0}},
    {"id": "wheel_r", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": Y,
     "at": [-WX, WY, 0], "rot": [0, 0, 0], "shape": wheel_shape,
     "joint": {"kind": "revolute", "axis": [-1, 0, 0], "pivot": [-WX, WY, 0], "min": 0, "max": 360, "default": 0}},
    {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180", "at": BAT, "rot": [0, 0, 180], "retained": "pocket"},
    {"id": "esc", "kind": "esc", "catalog": "bbb_malenki_nano", "at": [0.0, -6.75, ZF + 1.3], "rot": [0, 0, 0]},
    {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "at": SW, "rot": [90, 0, 0], "tool_free": True, "marked": True,
     "label": "BBB switch, lever out through the rear wall slot, marked ON/OFF"},
]
conns = [
    {"a": "motor_l", "b": "wheel_l", "method": "press_fit", "interference_mm": 0.0, "mechanical_key": True, "reason": "the printed TPU hub has a D-bore matching the flat of the 3 mm N10 D-shaft: the flat carries the drive torque, the snug bore stops it walking off; pushed on by hand"},
    {"a": "motor_r", "b": "wheel_r", "method": "press_fit", "interference_mm": 0.0, "mechanical_key": True, "reason": "the printed TPU hub has a D-bore matching the flat of the 3 mm N10 D-shaft: the flat carries the drive torque, the snug bore stops it walking off; pushed on by hand"},
    {"a": "motor_l", "b": "tub", "method": "interlock", "mechanical_key": True, "reason": "the N10 gearbox flats sit in a snug printed pocket (0.2 mm a side, closed top and inner stop); the screwed belly hatch presses it up on two ribs"},
    {"a": "motor_r", "b": "tub", "method": "interlock", "mechanical_key": True, "reason": "the N10 gearbox flats sit in a snug printed pocket (0.2 mm a side, closed top and inner stop); the screwed belly hatch presses it up on two ribs"},
    {"a": "servo", "b": "tub", "method": "tape", "reason": "the servo case is bonded (double-sided foam + CA) on its printed saddle; the ears bear on the saddle end so lifting torque reacts into the tub"},
    {"a": "servo", "b": "horn", "method": "shaft", "mechanical_key": True, "reason": "the horn hub carries the servo spline, is pressed on the output and held by the horn screw; the spline carries the lifting torque into the rear plate"},
    *[{"a": f"pivot_pin_{n}", "b": "tub", "method": "press_fit", "interference_mm": 0.0, "reason": "steel M3 dowel pressed from the side into the hinge boss over the wheel well; carries the rail's share of the lift load in shear"} for n in "lr"],
    *[{"a": f"rail_{n}", "b": "rear_plate", "method": "screw", "mechanical_key": True, "reason": "two M2 screws clamp the plate on the rail top and its 3 mm side lip bears on the rail flank, so bending does not lever on the screws"} for n in "lr"],
    *[{"a": f"rail_{n}", "b": f"pivot_pin_{n}", "method": "none", "reason": "the rail's rear eye turns freely on the pin (0.2 mm clearance) as the lifter hinge"} for n in "lr"],
    {"a": "battery", "b": "tub", "method": "interlock", "mechanical_key": True, "reason": "the LiPo drops between four printed walls on the floor; two ribs under the lid's nose panel hold it down"},
    {"a": "esc", "b": "tub", "method": "tape", "reason": "the 2.3 g Malenki board is held by double-sided foam tape on the flat floor; light enough for tape"},
    {"a": "switch", "b": "tub", "method": "tape", "reason": "the 1 g switch flange is bonded (CA) to the inside of the rear wall with its lever through the slot; the lever pushes it against the wall"},
]
inserts, fasteners = [], []
for i, (bx, by) in enumerate(BOSS):
    inserts.append({"id": f"insert_{i}", "kind": "insert", "catalog": "heatset_m2", "at": [bx, by, ZT - 1.5], "rot": [0, 0, 0]})
    conns.append({"a": f"insert_{i}", "b": "tub", "method": "press_fit", "interference_mm": 0.0, "reason": "M2 brass heat-set insert melted into the printed corner boss bore; carries the lid screw clamp load"})
    fasteners.append({"id": f"bolt_{i}", "designation": "M2x5", "material": "steel", "at": [bx, by, ZT + T], "dir": [0, 0, -1],
                      "through": ["lid"], "threads_into": f"insert_{i}", "tool": "hex1.3", "removable": True, "head": "button",
                      "hole": {"d": 2.0, "length": 5.0, "head": "button", "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "clearance_d": 2.4, "into": "insert", "side": "both", "cbore_d": 3.9, "cbore_depth": 0.0, "grip": 1.6, "insert_d": 3.2, "insert_len": 3.0, "insert_depth": 3.3}})
parts += inserts


def screw(i, at, d, through, into, length, black=False, head="button"):
    fasteners.append({"id": i, "designation": f"M2x{length}", "material": "steel", "at": at, "dir": d, "through": [through], "threads_into": into,
                      "tool": "hex1.3", "removable": True, "head": head, **({"color": "#202226"} if black else {})})


for k, (hx, hy) in enumerate(HSCREW):
    screw(f"hatch_{k}", [hx, hy, ZB], [0, 0, 1], "hatch", "tub", 8, head="countersunk")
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
