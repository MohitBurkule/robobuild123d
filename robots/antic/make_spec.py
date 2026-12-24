"""Write robots/antic/spec.json from src/antic/params.py. Run from the repo root: python robots/antic/make_spec.py

Made parts are built in world coordinates at rest, so they sit at the origin; moving ones carry a joint.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.abspath(os.path.join(HERE, "..", "..")), os.path.join(HERE, "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from antic import params as P  # noqa: E402
from antic import parts as G  # noqa: E402

BLACK, SHEET, PINK, GREEN = "#24262a", "#3a3c40", "#c67aa8", "#4f7a4a"
MILK, RED, SILVER = "#dfe3e6", "#a8485a", "#c0c4c8"
AT0 = {"at": [0.0, 0.0, 0.0], "rot": [0.0, 0.0, 0.0]}
parts, fasteners, connections, overlaps, gears, teardown = [], [], [], [], [], []
EXPIRES = "[expires 2028-12-31]"


def r4(p):
    return [round(float(v), 4) for v in p]


def made(pid, kind, label, orient, color, material="asa", process="fdm", **kw):
    p = {"id": pid, "kind": kind, "material": material, "process": process,
         "shape": {"type": "model", "file": "src/build_antic.py", "params": {"part": pid}}, **AT0, "color": color, "label": label, **kw}
    if process == "fdm":
        p["print_orientation"] = orient
    parts.append(p)


def bought(pid, kind, cid, at, rot, label, **kw):
    parts.append({"id": pid, "kind": kind, "catalog": cid, "at": r4(at), "rot": r4(rot), "label": label, **kw})


def connect(a, b, method, reason, **kw):
    connections.append({"a": a, "b": b, "method": method, "reason": reason, **kw})


def screw(fid, at, direction, through, into, length, grip, **kw):
    hole = {"d": P.M2, "clearance_d": P.M2_CLEAR, "into": "through", "side": "head", "length": length, "head": "button",
            "head_std": "ISO 7380-1", "head_dk": P.BTN_D, "head_k": P.BTN_H, "grip": round(grip, 3)}
    fasteners.append({"id": fid, "designation": f"M2x{length}", "material": "steel", "at": r4(at), "dir": r4(direction), "through": through,
                      "threads_into": into, "tool": "hex1.3", "removable": True, "head": "button", "hole": hole, **kw})


def insert(pid, top, direction, host, **kw):
    """Heat-set insert whose open end is flush at `top`, bore running along `direction`."""
    at = [t + d * P.INSERT_L / 2 for t, d in zip(top, direction)]
    dx, dy, dz = direction
    rot = [0.0, 90.0, 0.0] if abs(dx) > 0.5 else [math.degrees(math.atan2(dy, -dz)), 0.0, 0.0]
    bought(pid, "insert", "heatset_m2", at, rot, f"M2 heat-set insert in {host}", retained="press_fit", **kw)
    connect(pid, host, "press_fit", "M2 brass heat-set insert melted into its printed boss; the knurl keys it against pull-out",
            interference_mm=0.1)
    overlaps.append({"a": pid, "b": host, "max_depth_mm": 0.15, "reason": f"heat-set OD 3.2 melted into the 3.0 mm printed bore {EXPIRES}"})


def bolt(name, seat, direction, through, host, length, grip, **kw):
    """Button screw and its insert: head on `seat`, `grip` of clamped parts, then the insert in `host`."""
    top = [s + d * grip for s, d in zip(seat, direction)]
    parent = {k: kw.pop(k) for k in ("parent",) if k in kw}
    insert(f"insert_{name}", top, direction, host, **parent)
    screw(f"bolt_{name}", seat, direction, through, f"insert_{name}", length, grip, **kw)


# ------------------------------------------------------------------------------------------------ made parts
made("tub", "structure", "black printed tub: ring walls round the tank, motor cradles, front pods", "+z", BLACK)
made("deck", "structure", "black printed deck: battery bay, hinge cheeks, legs that clamp the motors", "+z", BLACK)
made("flap", "armor", "sloping rear plate, four screws", "+z", BLACK)
made("plate", "weapon", "black printed flipper plate, four screws", "-z", SHEET, actuated_by="ram", weapon={"kind": "flipper", "motor": "ram"},
     joint={"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": [0.0, P.HINGE_Y, P.HINGE_Z], "min": 0.0, "max": P.FLIP_DEG, "default": 0.0})
made("arms", "structure", "two hinge arms and the cross bar the ram pushes", "+z", BLACK, material="nylon", parent="plate", rotates_with="plate")
made("tip", "wedge", "0.8 mm titanium flipper front", None, PINK, "titanium", "laser", parent="plate", rotates_with="plate")
made("skirt", "wedge", "1 mm UHMW skirt, bent once, drags on the floor", None, MILK, "uhmw", "sheet_bent", parent="plate", rotates_with="plate")
made("hinge_pin", "pin", "3 mm aluminium hinge pin", None, SILVER, "aluminium", "cots", stock="3 mm round bar", retained="press_fit")
connect("hinge_pin", "deck", "press_fit", "3 mm pin pressed through both hinge cheeks of the deck", interference_mm=0.05)
connect("arms", "hinge_pin", "shaft", "both hinge eyes turn on the pin between the deck cheeks and carry the flip load", clearance_mm=0.1)
overlaps.append({"a": "hinge_pin", "b": "deck", "max_depth_mm": 0.1, "reason": f"3 mm pin pressed into 2.96 mm bores {EXPIRES}"})

for s, tag in ((1, "r"), (-1, "l")):
    out, inn = (s, 0.0, 0.0), (-s, 0.0, 0.0)
    made(f"rail_{tag}", "armor", "1 mm titanium side rail; ties the outer axle ends together", None, GREEN, "titanium", "laser")
    bought(f"motor_{tag}", "motor", "bbb_n10_1000rpm", [s * P.MOTOR_X, P.FRONT_Y, P.AXLE_Z], [0, 0, 90 * (1 - s)], "N10 1000 rpm gearmotor on the front axle", exposed=True,
           exposed_reason="the photos show the bare gearbox behind the front wheel")
    connect(f"motor_{tag}", "tub", "interlock", "gearbox and can sit in a printed cradle on three sides; the screwed deck foot closes the top and "
            "a finger of the deck stands behind the can", mechanical_key=True)
    connect(f"motor_{tag}", "tub", "glue", "a dab of E6000 between gearbox and cradle stops the last of the end play")
    for end in ("front", "rear"):
        y = P.FRONT_Y if end == "front" else P.REAR_Y
        joint = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([s * 40.0, y, P.AXLE_Z]), "min": 0.0, "max": 360.0, "default": 0.0}
        hub, tyre = f"hub_{end}_{tag}", f"tyre_{end}_{tag}"
        made(hub, "other", "printed hub with its gear", "+x", BLACK, rotates_with=hub, joint=joint)
        made(tyre, "wheel", "saw-tooth ribbed TPU tyre", "+x", RED, material="tpu", tyre_of=hub, parent=hub, rotates_with=hub)
        connect(tyre, hub, "glue", "TPU tyre stretched over the hub barrel against the gear face and bonded with flexible CA", mechanical_key=True)
        gears.append({"a": hub, "b": f"idler_{tag}", "teeth_a": P.HUB_Z, "teeth_b": P.IDLER_Z, "module": P.MODULE})
    connect(f"motor_{tag}", f"hub_front_{tag}", "press_fit", "D-bore of the nylon hub pressed on the flat of the 3 mm motor shaft carries the drive "
            "torque; the rail 2 mm outboard stops it walking off", interference_mm=0.05, mechanical_key=True)
    overlaps.append({"a": f"motor_{tag}", "b": f"hub_front_{tag}", "max_depth_mm": 0.6, "reason": f"D shaft pressed into the D-bore {EXPIRES}"})
    joint = {"kind": "revolute", "axis": [1.0, 0.0, 0.0], "pivot": r4([s * 40.0, P.IDLER_Y, P.AXLE_Z]), "min": 0.0, "max": 360.0, "default": 0.0}
    made(f"idler_{tag}", "other", "idler gear between the wheels, as in the photos", "+x", BLACK, material="nylon", joint=joint)
    for ax, y, rotor in (("rear", P.REAR_Y, f"hub_rear_{tag}"), ("idler", P.IDLER_Y, f"idler_{tag}")):
        made(f"axle_{ax}_{tag}", "shaft", "4 x 2.2 aluminium tube axle", None, SILVER, "aluminium", "turned")
        connect(rotor, f"axle_{ax}_{tag}", "shaft", "nylon bore runs on the clamped aluminium tube, held sideways by the wall and the rail", clearance_mm=0.1)
        bolt(f"{ax}_{tag}", (s * (P.RAIL_X + P.RAIL_T), y, P.AXLE_Z), inn, [f"rail_{tag}", f"axle_{ax}_{tag}"], "tub", 18, P.RAIL_X + P.RAIL_T - P.WALL_X)
    for i, (y, z) in enumerate(P.RAIL_POD_SCREWS):
        bolt(f"rail{i}_{tag}", (s * (P.RAIL_X + P.RAIL_T), y, z), inn, [f"rail_{tag}"], "tub", 4, P.RAIL_T)
    bolt(f"foot_{tag}", (s * P.POST_X, P.POST_Y, P.FOOT_Z + P.FOOT_T), (0.0, 0.0, -1.0), ["deck"], "tub", 6, P.FOOT_T, access_before=["plate"],
         reason="clamps the deck foot down on the post and the motor; the back screws hold the other end of the deck")
    bolt(f"back_{tag}", (s * P.REAR_SCREW_X, P.TUB_Y0, P.REAR_SCREW_Z), (0.0, 1.0, 0.0), ["tub"], "deck", 5, P.WALL + P.TAB_GAP, parent="deck", reason="pulls the deck's rear tab against the back wall; the foot screws take the vertical load")

    teardown.append({"parts": [f"motor_{tag}"], "path": [[-s * P.MOTOR_IN, 0, 0], [0, 0, P.MOTOR_UP], [-s * 3, 0, 0], [0, 0, 60]],
                     "reason": "with the deck off, the motor slides inwards, its shaft tip rises in the groove of the wall until it is above the other motor, then it goes in and out"})

# ----------------------------------------------------------------------------------------------- flipper and flap screws
for i, (x, u) in enumerate(G.plate_screws()):
    bolt(f"plate{i}", (x, *P.slope(u)), G.DOWN, ["plate"], "arms", 6, P.PLATE_T + P.PAD_T, parent="plate")
for i, (x, u) in enumerate(G.tip_screws()):
    bolt(f"tip{i}", (x, *P.slope(u, -P.PLATE_T)), G.DOWN, ["tip", "skirt"], "arms", 5, P.TIP_T + P.SKIRT_T, parent="plate")
for i, (x, z) in enumerate(G.flap_screws()):
    bolt(f"flap{i}", (x, *G.flap_pt(z)), G.FLAP_IN, ["flap"], "deck", 5, P.FLAP_T)

# ---------------------------------------------------------------------------------------------- bought parts
bought("tank", "other", "air_tank_26x55", [0.0, P.TANK_Y, P.TANK_Z], [0, 0, 0], "aluminium air tank across the robot", retained="pocket")
connect("tank", "tub", "interlock", "collars on both side walls hold the tank ends, the deck closes the top", mechanical_key=True)
bought("fill_valve", "other", "air_fill_valve_m7", [P.FILL_X0 + 5.5, P.FILL_Y, P.FILL_Z], [0, 0, 0], "blue fill valve in the ring wall", retained="adhesive")
connect("fill_valve", "tub", "interlock", "threaded body screwed through the lobe of the ring wall up to its hex head", mechanical_key=True)
bought("ram", "other", "ram_8bore_8stroke", [0.0, *P.ram(0)], [0, P.RAM_DEG, 90], "8 mm bore spring-return ram")
py, pz = P.PIN_Y, P.PIN_Z
insert("insert_ram", (-P.EAR_NUT + P.INSERT_L, py, pz), (-1.0, 0.0, 0.0), "deck")
screw("bolt_ram", (P.EAR_HEAD, py, pz), (-1.0, 0.0, 0.0), ["deck", "ram"], "insert_ram", 10, P.EAR_HEAD + P.EAR_NUT - P.INSERT_L,
      reason="cross pin of the ram's rear clevis", access_before=["fill_valve", "tub", "plate"])
connect("ram", "deck", "pin", "M2 cross screw through the rear clevis between two printed ears takes the full push of the ram", clearance_mm=0.1)
bought("valve", "other", "valve_3way_7mm", [P.VALVE_X, P.VALVE_Y, P.FLOOR + P.VALVE[2] / 2 + P.BED], [0, 0, 0], "3-way air valve", retained="adhesive")
bought("battery", "battery", "lipo_2s_180", [0.0, P.BAT_Y, P.BAT_Z + P.BAT[2] / 2 + P.BAT_PAD], [0, 0, 0], "2S 180 mAh LiPo", retained="strap", exposed=True,
       exposed_reason="the photos show the pack leads and plug in an open deck")
bought("esc", "esc", "bbb_malenki_nano", [P.ESC_X, P.ESC_Y, P.FLOOR + P.ESC[2] / 2 + P.BED], [0, 0, 0], "Malenki Nano: receiver, two drive outputs, valve output",
       retained="adhesive")
bought("switch", "switch", "switch_slide_12x4", [P.SWITCH_X, P.SWITCH_Y, P.FLOOR + P.SWITCH[2] / 2 + P.BED], [180, 0, 90], "slide switch, worked through the belly",
       tool_free=True, marked=True, off_dir=[-1, 0, 0], actuation=[1, 0, 0], retained="adhesive")
connect("battery", "deck", "velcro", "hook and loop strap round the pack and the tank below it; the ledges and corner posts locate the pack")
connect("valve", "tub", "glue", "valve body bonded to the floor with silicone inside its printed fence")
connect("esc", "tub", "glue", "receiver / ESC board bonded to the floor with silicone inside its printed fence, so shocks go into the soft bond")
connect("switch", "tub", "glue", "switch body bonded with epoxy inside its printed fence, slider through the belly slot")

wires = [
    {"id": "w_bat_sw", "from": "battery.xt30", "to": "switch.in", "awg": 22, "kind": "power", "slack_mm": 8.0,
     "via": [[8.5, 0.0, 32.5], [8.5, 8.0, 23.0], [8.5, 15.5, 13.0], [-1.0, 15.5, 8.0], [-1.0, 23.0, 6.0], [-1.0, 32.2, 5.4], [15.0, 32.2, 5.4], [28.0, 32.2, 5.4]]},
    {"id": "w_sw_esc", "from": "switch.out", "to": "esc.bat", "awg": 22, "kind": "power", "slack_mm": 8.0,
     "via": [[30.0, 34.0, 5.4], [3.0, 34.0, 5.4], [-1.5, 31.0, 6.5], [-6.0, 24.5, 7.9], [-32.0, 24.5, 7.9], [-38.4, 24.0, 6.6]]},
    {"id": "w_esc_mr", "from": "esc.m1", "to": "motor_r.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0,
     "via": [[-1.0, 28.0, 5.4], [-1.0, 16.0, 7.0]]},
    {"id": "w_esc_ml", "from": "esc.m2", "to": "motor_l.terminals", "awg": 26, "kind": "motor", "slack_mm": 6.0},
    {"id": "w_esc_valve", "from": "esc.wpn", "to": "valve.coil", "awg": 26, "kind": "signal", "slack_mm": 6.0},
    # 2 mm polyurethane air hoses, routed like wires (14 AWG has the same outside diameter)
    {"id": "hose_fill", "from": "fill_valve.out", "to": "tank.fill", "awg": 18, "kind": "signal", "slack_mm": 2.0, "via": [[22.5, -1.5, 25.5], [22.5, -2.5, 22.0]]},
    {"id": "hose_supply", "from": "tank.out", "to": "valve.in", "awg": 18, "kind": "signal", "slack_mm": 2.0},
    {"id": "hose_ram", "from": "valve.out", "to": "ram.port", "awg": 18, "kind": "signal", "slack_mm": 2.0},
]

spec = {
    "name": "antic", "profile": "aws2025", "robot_type": "flipper", "locomotion": "roller",
    "reference_copy": {"robot": "AntiC", "source": "three photos supplied with PR #107 (black competition build and its white prototype)"},
    "proven_design": {"robot": "AntiC", "source": "photos of the robot in PR #107"},
    "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
    "claims": [
        {"id": "c_mass", "text": "weighs 150 g or less", "metric": "mass_total_g", "op": "<=", "value": 150.0},
        {"id": "c_fit", "text": "fits the 150 mm square", "metric": "footprint_mm", "op": "<=", "value": 150.0}],
    "reference": [{"image": "reference/antic_ref.png", "mask": "reference/antic_ref_mask.png", "view": "iso", "approximate": True}],
    "parts": parts, "fasteners": fasteners, "wires": wires, "connections": connections, "allow_overlap": overlaps, "gears": gears,
    "notes": "Generated by robots/antic/make_spec.py from src/antic/params.py.",
}
if teardown:
    spec["teardown"] = teardown
with open(os.path.join(HERE, "spec.json"), "w") as f:
    json.dump(spec, f, indent=1)
print(f"{len(parts)} parts, {len(fasteners)} fasteners, {len(connections)} connections")
