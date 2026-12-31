"""Writes spec.json from src/alpha/params.py. Run from the repo root: python3 robots/alpha/make_spec.py"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from alpha import params as P  # noqa: E402
from robot.servo_lifter_spec import KEYED, PLASTIC, SIDES, STEEL, Rig  # noqa: E402
from robot.specgen import write_spec  # noqa: E402

C = P.CORE
rig = Rig(C, "src/build_alpha.py")
made, join = rig.made, rig.join
_down = math.radians(C.lever_deg(C.horn_rest))
OFF = 0, -22 * math.cos(_down), -22 * math.sin(_down)          # back along the slot
MOVES = {"parent": "plate", "rotates_with": "plate"}

# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PLASTIC, orient="+z", color=P.BLACK, label="tub: bays, wheel guards, hinge ears, side skirts, ribs behind the plate")
for s, _ in SIDES:
    made(f"side_{s}", "other", **PLASTIC, orient="+z", color=P.GREEN, fused_with="tub", label="green outer layer of the side wall (two-colour print)")
LIDS = {"r": "right lid; its ribs hold motor and battery down", "l": "left lid; its ribs hold motor and servo down"}
for s, label in LIDS.items():
    made(f"lid_{s}", "structure", **PLASTIC, orient="-z", color=P.DARK, serviceable=True, label=label)
rig.lid_screws("lid", "tub", access_before=["frame", "plate", "bar"])

# ------------------------------------------------------------------------------------------------ lifter
made("plate", "weapon", material="aluminium", process="sheet_bent", color=P.PLATE, rotates_with="plate", **rig.weapon(),
     label="front plate under the dragon sticker: wedge, armour and lifter")
made("frame", "other", **PLASTIC, orient="+z", color=P.BLACK, **MOVES, label="two arms, cross bar and lugs")
made("bar", "other", **PLASTIC, orient="+x", color=P.DARK, **MOVES, label="flat bar that the servo's horn lifts")
for s, sx in SIDES:
    made(f"pin_{s}", "pin", material="steel", process="cots", stock="3 mm dowel pin", color=STEEL, label="hinge pin")
    join(f"pin_{s}", "tub", "press_fit", "3 mm dowel pressed into the ear", interference_mm=0.06, **KEYED)
    rig.allow(f"pin_{s}", "tub", 0.15, "dowel pressed into the ear")
    join("frame", f"pin_{s}", "shaft", "arm and cross bar turn on 11 mm of the dowel, 0.1 mm clearance", clearance_mm=0.1)
    x, d = P.PLATE_SCREW
    rig.insert_screw(f"plate_{s}", "frame", [sx * x, *P.on_plate(d, P.PLATE_T)], [0, -P.SIN, -P.COS], ["plate", "frame"], 5.0, P.PLATE_T, **MOVES)
join("frame", "plate", "screw", "one M2 screw per arm through the plate's top corners into inserts, as on the real robot")
for name, color, label in (("eye", P.EYE_GREEN, "green ring of the dragon's eye"), ("iris", P.IRIS, "bright inner edge of the eye round its pupil"), ("glint", P.WHITE, "white glint in the pupil"), ("nostril", P.BLUE, "blue stroke of the nostril")):
    for s, _ in SIDES:
        made(f"{name}_{s}", "other", material="tape", process="laser", retained="adhesive", color=color, **MOVES, label=f"{label}, vinyl sticker")
        join(f"{name}_{s}", "plate", "tape", "self-adhesive vinyl sticker, stuck flat on the plate; decoration, carries no load")
lug = P.BAR_X[1] + P.LUG_GAP + P.LUG_T
rig.insert("ins_bolt", "frame", [-lug + 1.5, *P.BOLT], [0, 90, 0], **MOVES)
rig.screw("scr_bolt", P.BOLT_L, [lug, *P.BOLT], ["frame", "bar"], "ins_bolt", 2 * lug - 3, [-1, 0, 0])
join("bar", "frame", "screw", "bolt through both lugs; the saddle on the cross bar takes the turning load", **KEYED)
rig.lifter_servo("bar", "tub", "lid", near=("frame", "plate"),
                 open_why="copy of a real robot: photo aws72 shows the lid's wide slot round the bar open, with leads, plug and electronics in plain view in it")

# ------------------------------------------------------------------------------------------------ drive, electronics
rig.drive("tub", "lid")
rig.electronics("tub", "lid", None)
rig.cots("link", "switch", "jst_rcy_pair", [P.LINK_X0 + P.LINK[1] / 2, P.LINK_Y, P.LINK_Z - P.LINK[2] / 2], [0, 0, 90], tool_free=True, marked=True,
         color=P.RED, off_dir=[0, -1, 0], label="POWER: red plug pair in the gap between the lids, plugged = ON, pulled apart = OFF")
join("link", "tub", "press_fit", "plug pair pushed between two printed forks that grip its flat sides; it lifts out by hand", interference_mm=2 * P.CLIP_PRESS)
for w in rig.wires:
    if w["id"] == "w_m_l":                                  # round the front, under the plate
        w.update({"from": "rx_esc.m1", "via": P.LEAD_MOTOR_L})
    elif w["id"] == "w_m_r":
        w.update({"from": "rx_esc.m2", "via": P.LEAD_MOTOR_R})
rig.wire("w_bat_link", "battery.xt30", "link.in", "power", 22, P.LEAD_BATTERY)
rig.wire("w_link_esc", "link.out", "rx_esc.bat", "power", 22, P.LEAD_ESC)

# each lid takes what lies on its own side
SIDE_OF = {"motor_r": "r", "motor_l": "l", "servo": "l", "battery": "r"}
for c in rig.connections:
    if c["b"] == "lid":
        c["b"] = f"lid_{SIDE_OF[c['a']]}"
for screw in rig.fasteners:
    screw["through"] = [f"lid_{'r' if screw['at'][0] > 0 else 'l'}" if part == "lid" else part for part in screw["through"]]

write_spec(HERE, rig.spec("alpha", "lifter", ("Alpha", "AWS 72 photo in reference/"), ["alpha.aws72"], "plate", 90, first=[
    *[{"parts": [f"pin_{s}"], "dir": [sx, 0, 0], "reason": "drifted out sideways over the wheel"} for s, sx in SIDES],
    {"parts": ["plate", "frame", "bar", *(f"{name}_{s}" for name in ("eye", "iris", "glint", "nostril") for s in "rl")], "path": [[*OFF], [0, 0, 1]], "reason": "the open slot slides off the horn's pin"},
    {"parts": ["rx_esc"], "path": [[0, 0, 3.2], [-4.6, 0, 0], [0, 0, 1]], "reason": "lifts over its stops and out from under the side skirt, once the pack is out"}]), end="\n")
