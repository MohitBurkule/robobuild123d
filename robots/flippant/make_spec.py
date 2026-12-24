"""Writes spec.json from src/flippant/params.py. Run from the repo root: python3 robots/flippant/make_spec.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from flippant import params as P  # noqa: E402
from robot.servo_lifter_spec import KEYED, PLASTIC, SIDES, STEEL, Rig  # noqa: E402
from robot.specgen import write_spec  # noqa: E402

C = P.CORE
rig = Rig(C, "src/build_flippant.py")
made, join = rig.made, rig.join

# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PLASTIC, orient="+z", color=P.NATURAL, label="tub: bays, wheel guards, hinge ears, printed lip")
made("lid", "structure", **PLASTIC, orient="-z", color=P.WHITE, serviceable=True, label="lid; its ribs hold motors, servo and battery down")
made("panel", "armor", **PLASTIC, orient="-z", color=P.NATURAL, serviceable=True, label="fixed front panel, six screws")
made("window", "armor", material="pc", process="laser", serviceable=True, color=P.CLEAR, label="clear 0.5 mm sheet over the openings of the lid")
for i, (x, y) in enumerate(C.screws):
    glass = P.GLASS_T if i < 2 else 0          # the two front screws clamp the clear sheet too
    rig.insert_screw(f"lid{i}", "tub", [x, y, P.LID_TOP + glass], [0, 0, -1], ["window", "lid"] if glass else ["lid"], C.screw_l + (1 if glass else 0), C.lid_t + glass)
for s, sx in SIDES:
    for i, d in enumerate(P.PANEL_SCREWS):
        rig.insert_screw(f"panel_{s}{i}", "tub", [sx * P.SCREW_X, *P.on_panel(d)], [0, -P.SIN, -P.COS], ["panel"], C.screw_l, P.PANEL_T, access_before=["hoops"] if i == 0 else None)
TAPE = {"material": "tape", "process": "laser", "retained": "adhesive"}
for name, host, color, label in (("skirt", "tub", P.CLEAR, "clear tape skirt under the printed lip"), ("strip", "panel", P.BLUE, "blue tape along the panel's lower edge"), ("label", "panel", P.PAPER, "white name label"),
                                 ("name", "panel", P.INK, "printed name on the label"), ("smiley", "lid", P.YELLOW, "yellow smiley sticker"),
                                 ("face", "lid", P.INK, "printed eyes and mouth of the smiley")):
    marks = {"solids": P.MARKS[name], "solids_reason": "separate printed marks of one sticker"} if name in P.MARKS else {}
    made(name, "other", **TAPE, color=color, label=label, **marks)
    join(name, host, "tape", "self-adhesive sticker, stuck flat; decoration, carries no load")

# ------------------------------------------------------------------------------------------------ hoops
made("hoops", "weapon", **PLASTIC, orient="+z", color=P.WHITE, rotates_with="hoops", **rig.weapon(), label="bar with its hoops, swung by the servo")
made("rod", "pin", material="steel", process="cots", stock="3 mm ground rod", color=STEEL, label="hinge rod through both ears")
join("rod", "tub", "press_fit", "3 mm rod pressed into the ears of both side walls", interference_mm=0.06, **KEYED)
rig.allow("rod", "tub", 0.3, "rod pressed into the ears")
join("hoops", "rod", "shaft", "four lugs of the bar turn on the rod, 0.1 mm clearance", clearance_mm=0.1)
rig.lifter_servo("hoops", "tub", "lid")

# ------------------------------------------------------------------------------------------------ drive, electronics
rig.drive("tub", "lid", hub_color=P.GREEN, tyre_color=P.GREEN)
rig.electronics("tub", "lid", P.SWITCH)
for wire in rig.wires:
    if wire["id"] in P.VIA:
        wire["via"] = [list(at) for at in P.VIA[wire["id"]]]

write_spec(HERE, rig.spec("flippant", "flipper", ("Flippant", "AWS 65, 68 and 69 photos in reference/"), ["flippant.aws69"], "hoops", 60, first=[
    {"parts": ["rod"], "dir": [1, 0, 0], "reason": "drifted out sideways through the ears"},
    {"parts": ["hoops"], "dir": [0, 0, 1], "reason": "the open slot lifts off the horn's pin"}]), end="\n")
