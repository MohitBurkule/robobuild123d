"""Antomic (AWS lifter) as a buildable spec: yellow printed tub + lid, red printed lifter (side arms + front scoop)
hinged at the rear, driven directly by a CS07 servo through a printed coupler on the right, steel pivot pin on the
left; 2 x N10 drive, 2S 180 LiPo, Malenki Nano, BBB switch. Run: python3 robots/antomic/make_spec.py"""
import json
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


# ---- frame: x left+, y forward, z up, axles at z 0
WR, WW = 15.0, 8.0             # wheel radius / width
FLOOR = -WR
WX, WY = 34.4, -23.0           # wheel centre
MX = 16.7                      # N10 centre (shaft end 19.55 from centre reaches into the wheel)
T = 1.6                        # wall
XO = 40.5                      # tub outer half width
Y0, Y1 = -45.0, 5.0            # tub rear / front
ZB, ZT = -13.0, 30.0           # tub bottom / top (lid sits on top)
LID = 1.6
PIV = [0.0, -37.15, 17.0]       # lifter hinge axis (x)
AX0, AX1 = 41.5, 44.5          # arm plates |x|

# ---- tub
outer = box(2 * XO, Y1 - Y0, ZT - ZB, 0, (Y0 + Y1) / 2, (ZB + ZT) / 2)
inner = box(2 * XO - 2 * T, Y1 - Y0 - 2 * T, ZT - (ZB + T) + 1, 0, (Y0 + Y1) / 2, (ZB + T + ZT + 1) / 2)
wells, well_walls = [], []
WELL_Y = (WY - WR - 2.0, WY + WR + 2.0)
WELL_XI = WX - WW / 2 - 1.2    # inner face of the well
for s in (1, -1):
    xa, xb = WELL_XI, XO - T
    wells.append(box(xb - xa, WELL_Y[1] - WELL_Y[0], WR + 1.5 - ZB + 2, s * (xa + xb) / 2, WY, (ZB - 2 + WR + 1.5) / 2))
    # well side wall + roof, shaft hole, servo coupler hole on the right
    wall = box(T, WELL_Y[1] - WELL_Y[0] + 2 * T, WR + 1.5 + T - (ZB + T), s * (WELL_XI - T / 2), WY, (ZB + T + WR + 1.5 + T) / 2)
    roof = box(XO - WELL_XI + T - T, WELL_Y[1] - WELL_Y[0] + 2 * T, T, s * (WELL_XI - T + (XO - WELL_XI + T) / 2), WY, WR + 1.5 + T / 2)
    end_f = box(XO - WELL_XI, T, WR + 1.5 + T - ZB, s * (WELL_XI + (XO - WELL_XI) / 2), WELL_Y[1] + T / 2, (ZB + WR + 1.5 + T) / 2)
    end_r = box(XO - WELL_XI, T, WR + 1.5 + T - ZB, s * (WELL_XI + (XO - WELL_XI) / 2), WELL_Y[0] - T / 2, (ZB + WR + 1.5 + T) / 2)
    well_walls += [wall, roof, end_f, end_r]
# lid bosses (corners clear of the wells), insert bores
BOSS = [(s * 36.0, yb) for s in (1, -1) for yb in (-40.5, 0.5)]
bosses = [cylz(3.2, 8.0, bx, by, ZT - 4.0) for bx, by in BOSS]
# battery cradle: rails round the pack + a bridge over it
BAT = [0.0, -6.0, ZB + T + 5.0]
cradle = [box(T, 18.6, 10.6, s * (14.3 + T / 2), BAT[1], ZB + T + 5.3) for s in (1, -1)]
cradle += [box(9.6, T, 10.6, s * 11.1, BAT[1] - 9.3 - T / 2, ZB + T + 5.3) for s in (1, -1)]
cradle += [box(28.6 + 2 * T, 4.0, T, 0, BAT[1] + yy, ZB + T + 10.3 + T / 2) for yy in (-5.0, 5.0)]
# motor end stops (low, under the terminals)
cradle += [box(T, 10.0, 8.0, s * (MX - 10.55 - 0.3 - T / 2), WY, ZB + T + 4.0) for s in (1, -1)]
# servo saddle (servo on its side, output +x): floor block under it
SERVO = [16.0, -37.15, 11.0]
SX0 = SERVO[0] - 11.35          # servo body -x face
saddle = [box(16.5, 12.0, (SERVO[2] - 11.5) - (ZB + T), SX0 + 8.25, SERVO[1], ((SERVO[2] - 11.5) + (ZB + T)) / 2),
          box(16.5, T, SERVO[2] + 13.1 - (ZB + T), SX0 + 8.25, SERVO[1] + 6.25 + T / 2, (SERVO[2] + 13.1 + ZB + T) / 2),
          box(T, 12.0 + 0.5 + T + 1.5, SERVO[2] + 13.1 - (ZB + T), SX0 - 0.25 - T / 2, SERVO[1] - 0.6, (SERVO[2] + 13.1 + ZB + T) / 2),
          box(16.5 + T, (SERVO[1] + 6.25 + T) - (Y0 + T), T, SX0 + 8.25 - T / 2, ((SERVO[1] + 6.25 + T) + (Y0 + T)) / 2, SERVO[2] + 11.5 + 0.25 + T / 2)]
tub_shape = {"type": "subtract",
             "base": {"type": "union", "items": [{"type": "subtract", "base": outer, "cut": [inner] + wells}] + well_walls + bosses + cradle + saddle},
             "cut": wells
             + [cylx(1.9, 6.0, s * (WELL_XI - T / 2), WY, 0.0) for s in (1, -1)]                  # shaft holes
             + [cylx(4.6, 30.0, 30.0, PIV[1], PIV[2])]                                             # coupler bore (right)
             + [cylx(1.7, 4.0, -(XO - T / 2), PIV[1], PIV[2])]                                     # pivot pin bore (left)
             + [box(7.0, 6, 5.0, -15.0, Y0 + T / 2, 20.0)] + [cylz(1.6, 3.1, bx, by, ZT - 1.5) for bx, by in BOSS] + [cylz(1.15, 6.0, bx, by, ZT - 5.0) for bx, by in BOSS]}                              # insert bores

lid_shape = {"type": "subtract", "base": box(2 * XO, Y1 - Y0, LID, 0, (Y0 + Y1) / 2, ZT + LID / 2),
             "cut": [cylz(1.2, 4, bx, by, ZT) for bx, by in BOSS] }

# ---- lifter: two arm plates from the hinge to the scoop, scoop plate, top cross bar
arm = [(PIV[1] - 6, PIV[2] - 3), (PIV[1] + 4, PIV[2] - 6), (10.0, 24.0), (10.0, 36.0), (-20.0, 36.0), (PIV[1] - 6, PIV[2] + 4)]
TIP = (54.0, FLOOR + 0.5)
TOP = (8.0, 32.0)
scoop_pts = [TOP, (TOP[0] + 3.0, TOP[1]), (TIP[0], TIP[1] + 0.8), (TIP[0], TIP[1]), (TIP[0] - 3.5, TIP[1])]
HUB_X0 = SERVO[0] + 11.35 + 0.3
lift_items = [cylx(4.0, AX0 - HUB_X0, (HUB_X0 + AX0) / 2, PIV[1], PIV[2]), yz_prism(arm, AX0, AX1), yz_prism(arm, -AX1, -AX0), yz_prism(scoop_pts, -AX1, AX1),
              yz_prism([(-16.0, 32.2), (-10.0, 32.2), (-10.0, 36.0), (-16.0, 36.0)], -AX1, AX1)]
lifter_shape = {"type": "subtract", "base": {"type": "union", "items": lift_items},
                "cut": [cylx(1.7, 4.0, -(AX0 + AX1) / 2, PIV[1], PIV[2]), cylx(1.0, 3.0, HUB_X0 + 1.4, PIV[1], PIV[2])]}

wheel_shape = {"type": "subtract", "base": cylx(WR, WW, 0, 0, 0), "cut": [cylx(1.5, WW + 2, 0, 0, 0)]}

J = {"kind": "revolute", "axis": [1, 0, 0], "pivot": PIV, "min": 0, "max": 40, "default": 0}
parts = [
    {"id": "tub", "kind": "structure", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": Y,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": tub_shape, "label": "yellow printed tub: wheel wells, motor walls, battery cradle, servo saddle, lid bosses"},
    {"id": "lid", "kind": "armor", "material": "petg", "process": "fdm", "print_orientation": "+z", "color": Y,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": lid_shape, "label": "yellow top plate, 4 x M2 into heat-sets, switch slot"},
    {"id": "lifter", "kind": "weapon", "material": "petg", "process": "fdm", "print_orientation": "+x", "color": R,
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": lifter_shape, "joint": J, "actuated_by": "servo",
     "weapon": {"kind": "lifter", "motor": "servo"}, "rotates_with": "lifter", "label": "red printed lifter: side arms, cross bar and front scoop in one piece"},
    {"id": "pivot_pin", "kind": "pin", "material": "steel", "process": "cots", "stock": "M3 x 8 dowel", "color": "#9aa3a8",
     "at": [0, 0, 0], "rot": [0, 0, 0], "shape": cylx(1.5, 7.0, -(XO + 1.5), PIV[1], PIV[2]), "label": "left hinge pin"},
    {"id": "servo", "kind": "servo", "catalog": "servo_cs07", "at": SERVO, "rot": [0, 90, 0], "retained": "pocket"},
    {"id": "motor_l", "kind": "motor", "catalog": "n10_2200rpm_6v", "at": [MX, WY, 0], "rot": [0, 0, 0]},
    {"id": "motor_r", "kind": "motor", "catalog": "n10_2200rpm_6v", "at": [-MX, WY, 0], "rot": [0, 0, 180]},
    {"id": "wheel_l", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": "#202226",
     "at": [WX, WY, 0], "rot": [0, 0, 0], "shape": wheel_shape,
     "joint": {"kind": "revolute", "axis": [1, 0, 0], "pivot": [WX, WY, 0], "min": 0, "max": 360, "default": 0}},
    {"id": "wheel_r", "kind": "wheel", "material": "tpu", "process": "fdm", "print_orientation": "+x", "color": "#202226",
     "at": [-WX, WY, 0], "rot": [0, 0, 0], "shape": wheel_shape,
     "joint": {"kind": "revolute", "axis": [-1, 0, 0], "pivot": [-WX, WY, 0], "min": 0, "max": 360, "default": 0}},
    {"id": "battery", "kind": "battery", "catalog": "lipo_2s_180", "at": BAT, "rot": [0, 0, 180], "retained": "pocket"},
    {"id": "esc", "kind": "esc", "catalog": "bbb_malenki_nano", "at": [0.0, BAT[1] - 0.2, ZB + T + 10.3 + T + 1.3], "rot": [0, 0, 0]},
    {"id": "switch", "kind": "switch", "catalog": "switch_bbb_ant_rvrn2", "at": [-15.0, Y0 + T + 2.3, 20.0], "rot": [90, 0, 0], "tool_free": True, "marked": True,
     "label": "BBB switch, lever out through the rear wall slot, marked ON/OFF"},
]
conns = [
    {"a": "motor_l", "b": "wheel_l", "method": "press_fit", "interference_mm": 0.0, "mechanical_key": True, "reason": "the printed TPU hub has a D-bore matching the flat of the 3 mm N10 D-shaft: the flat carries the drive torque, the snug bore stops it walking off; pushed on by hand"},
    {"a": "motor_r", "b": "wheel_r", "method": "press_fit", "interference_mm": 0.0, "mechanical_key": True, "reason": "the printed TPU hub has a D-bore matching the flat of the 3 mm N10 D-shaft: the flat carries the drive torque, the snug bore stops it walking off; pushed on by hand"},
    {"a": "motor_l", "b": "tub", "method": "tape", "reason": "the N10 gearbox is bonded (CA + kapton wrap) flat on the tub floor and butts against the well wall, which takes the thrust of side hits"},
    {"a": "motor_r", "b": "tub", "method": "tape", "reason": "the N10 gearbox is bonded (CA + kapton wrap) flat on the tub floor and butts against the well wall, which takes the thrust of side hits"},
    {"a": "servo", "b": "tub", "method": "tape", "reason": "the servo case is bonded (double-sided foam + CA) on its printed saddle; the ears bear on the saddle end so lifting torque reacts into the tub"},
    {"a": "servo", "b": "lifter", "method": "shaft", "mechanical_key": True, "reason": "the right arm's printed hub has the servo spline moulded in, is pressed on the output and held by the horn screw; the spline carries the lifting torque"},
    {"a": "pivot_pin", "b": "tub", "method": "press_fit", "interference_mm": 0.0, "reason": "steel M3 dowel pressed into the left side wall bore; it carries the left arm's share of the lift load in shear"},
    {"a": "lifter", "b": "pivot_pin", "method": "none", "reason": "the left arm boss turns freely on the pin (0.2 mm clearance) as the hinge"},
    {"a": "battery", "b": "tub", "method": "interlock", "mechanical_key": True, "reason": "the LiPo slides into the printed cradle: rails on three sides, the front wall and two bridges over the top hold it on all six sides"},
    {"a": "esc", "b": "tub", "method": "tape", "reason": "the 2.3 g Malenki board is held by double-sided foam tape on the flat floor; light enough for tape"},
    {"a": "switch", "b": "tub", "method": "tape", "reason": "the 1 g switch flange is bonded (CA) to the inside of the rear wall with its lever through the slot; the lever pushes it against the wall"},
]
inserts, fasteners = [], []
for i, (bx, by) in enumerate(BOSS):
    inserts.append({"id": f"insert_{i}", "kind": "insert", "catalog": "heatset_m2", "at": [bx, by, ZT - 1.5], "rot": [0, 0, 0]})
    conns.append({"a": f"insert_{i}", "b": "tub", "method": "press_fit", "interference_mm": 0.0, "reason": "M2 brass heat-set insert melted into the printed corner boss bore; carries the lid screw clamp load"})
    fasteners.append({"id": f"bolt_{i}", "designation": "M2x5", "material": "steel", "at": [bx, by, ZT + LID], "dir": [0, 0, -1],
                      "through": ["lid"], "threads_into": f"insert_{i}", "tool": "hex1.5", "removable": True, "head": "button",
                      "hole": {"d": 2.0, "length": 5.0, "head": "button", "head_std": "ISO 7380-1", "head_dk": 3.5, "head_k": 1.3, "clearance_d": 2.4, "into": "insert", "side": "both", "cbore_d": 3.9, "cbore_depth": 0.0, "grip": 1.6, "insert_d": 3.2, "insert_len": 3.0, "insert_depth": 3.3}})
parts += inserts
wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 26, "kind": "power", "slack_mm": 8.0},
    {"id": "w_m1", "from": "esc.m1", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_m2", "from": "esc.m2", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0,
     "via": [[-17.5, -6.0, 2.1], [-17.5, -16.5, 2.1], [-4.5, -16.5, 1.0], [-4.5, -23.0, 0.0]]},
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
