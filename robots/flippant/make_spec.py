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
rig.lid_screws("lid", "tub")
for s, sx in SIDES:
    for i, d in enumerate(P.PANEL_SCREWS):
        rig.insert_screw(f"panel_{s}{i}", "tub", [sx * P.SCREW_X, *P.on_panel(d)], [0, -P.SIN, -P.COS], ["panel"], C.screw_l, P.PANEL_T)
TAPE = {"material": "tape", "process": "laser", "retained": "adhesive"}
for name, host, color, label in (("strip", "panel", P.BLUE, "blue tape along the panel's lower edge"), ("label", "panel", P.PAPER, "white name label"),
                                 ("smiley", "lid", P.YELLOW, "yellow smiley sticker")):
    made(name, "other", **TAPE, color=color, label=label)
    join(name, host, "tape", "self-adhesive sticker, stuck flat; decoration, carries no load")

# ------------------------------------------------------------------------------------------------ hoops
made("hoops", "weapon", **PLASTIC, orient="+z", color=P.WHITE, rotates_with="hoops", **rig.weapon(), label="bar with its hoops, swung by the servo")
for s, sx in SIDES:
    made(f"pin_{s}", "pin", material="steel", process="cots", stock="3 mm dowel pin", color=STEEL, label="hinge pin")
    join(f"pin_{s}", "tub", "press_fit", "3 mm dowel pressed into the side wall's ear", interference_mm=0.06, **KEYED)
    rig.allow(f"pin_{s}", "tub", 0.15, "dowel pressed into the ear")
    join("hoops", f"pin_{s}", "shaft", "the bar turns on 8 mm of the dowel, 0.1 mm clearance", clearance_mm=0.1)
rig.lifter_servo("hoops", "tub", "lid")

# ------------------------------------------------------------------------------------------------ drive, electronics
rig.drive("tub", "lid", hub_color=P.GREEN, tyre_color=P.GREEN)
rig.electronics("tub", "lid", P.SWITCH)

write_spec(HERE, rig.spec("flippant", "flipper", ("Flippant", "AWS 65, 68 and 69 photos in reference/"), ["flippant.aws69"], "hoops", 60, first=[
    *[{"parts": [f"pin_{s}"], "dir": [sx, 0, 0], "reason": "drifted out sideways through the ear"} for s, sx in SIDES],
    {"parts": ["hoops"], "dir": [0, 0, 1], "reason": "the open slot lifts off the horn's pin"}]), end="\n")
