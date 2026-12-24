"""Writes spec.json from src/hot_flip/params.py. Run from the repo root: python3 robots/hot_flip/make_spec.py"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from hot_flip import params as P  # noqa: E402
from robot.cad.servo_lifter import INSERT_L  # noqa: E402
from robot.servo_lifter_spec import KEYED, PLASTIC, SIDES, STEEL, Rig  # noqa: E402
from robot.specgen import write_spec  # noqa: E402

C = P.CORE
rig = Rig(C, "src/build_hot_flip.py")
made, join = rig.made, rig.join
_down = math.radians(C.lever_deg(C.horn_rest))
OFF = 0, -22 * math.cos(_down), -22 * math.sin(_down)          # back along the slot

# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PLASTIC, orient="+z", color=P.SHADE, label="tub: bays and toe under the panel's lip")
made("lid", "structure", **PLASTIC, orient="-z", color=P.SHADE, serviceable=True, label="inner lid; its ribs hold motors, servo and battery down")
made("shell", "structure", **PLASTIC, orient="-z", color=P.MINT, serviceable=True, label="faceted shell: sides, roof facets, rear, rails beside the panel, hinge corners")
UP = [0, 0, 1]
for i, (x, y) in enumerate(C.screws):
    grip = P.LID_TOP - C.seat
    rig.insert(f"ins_shell{i}", "shell", [x, y, P.LID_TOP + INSERT_L / 2], [0, 0, 0])
    rig.screw(f"scr_shell{i}", P.SCREW_L, [x, y, C.seat], ["tub", "lid", "shell"], f"ins_shell{i}", grip, UP)
join("shell", "lid", "screw", "four M2 screws from below through tub and lid into inserts in the shell's ledges")
join("lid", "tub", "screw", "clamped on the tub's walls and bosses by the same four screws")

# ------------------------------------------------------------------------------------------------ flipper
made("panel", "weapon", **PLASTIC, orient="+y", color=P.MINT, rotates_with="panel", **rig.weapon(),
     label="bent flipper panel: top and wedge in one plate, with its hinge knuckle and the leg that the servo swings")
for s, sx in SIDES:
    made(f"pin_{s}", "pin", material="steel", process="cots", stock="3 mm dowel pin", color=STEEL, label="hinge pin, its end shows in the side facet")
    join(f"pin_{s}", "shell", "press_fit", "3 mm dowel pressed into the hinge corner", interference_mm=0.06, **KEYED)
    rig.allow(f"pin_{s}", "shell", 0.4, "dowel pressed into the shell")
    join("panel", f"pin_{s}", "shaft", "the knuckle turns on 9 mm of the dowel, 0.1 mm clearance", clearance_mm=0.1)
rig.lifter_servo("panel", "tub", "lid")

# ------------------------------------------------------------------------------------------------ drive, electronics
rig.drive("tub", "lid")
rig.electronics("tub", "lid", None, battery_turn=P.PACK_TURN, board_turn=0)
rig.slide_switch("shell", (P.SWITCH[0], P.REAR_Y, P.SWITCH[1]), rear=True)

write_spec(HERE, rig.spec("hot_flip", "flipper", ("Hot Flip", "AWS 71 photo in reference/"), ["hot_flip.aws71"], "panel", 90, first=[
    {"parts": ["shell", "panel", "pin_r", "pin_l", "switch", *(f"ins_shell{i}" for i in range(len(C.screws)))], "path": [[*OFF], [0, 0, 1]],
     "reason": "the shell comes off with the panel hinged in it: the panel's open slot slides off the horn's pin"},
    *[{"parts": [f"pin_{s}"], "dir": [sx, 0, 0], "reason": "drifted out sideways"} for s, sx in SIDES]]), end="\n")
