"""Writes spec.json. Run from the repo root: python3 robots/road_runner/make_spec.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from road_runner import params as P  # noqa: E402
from road_runner import sticker  # noqa: E402
from road_runner.fasteners import screws  # noqa: E402
from robot.cad.four_wheel import Kit  # noqa: E402

INK = {"sticker_white": "#f4f4f0", "sticker_blue": "#4fb8d8", "sticker_dark": "#2b3f9e", "sticker_gold": "#e2a45c"}

K = Kit(P.DRIVE, "src/build_road_runner.py", P.PRINT)
K.printed("tub", "structure", "tub", P.BLUE, "blue one-piece tub: belly, leaning sides, four open wheel wells")
K.printed("lid", "armor", "lid", P.PURPLE, "purple cross-shaped lid between the wheels, nine screws", up="-z")
K.printed("front_plate", "armor", "front_plate", P.PURPLE, "purple hexagonal front plate with two horns, four screws", up="+y")
for name, color in INK.items():
    pieces = len(sticker.PARTS[name]().solids())
    K.made(name, "other", name, material="tape", process="laser", color=color, retained="adhesive", label="road runner sticker on the lid",
           **({"solids": pieces, "solids_reason": "separate printed areas of one film"} if pieces > 1 else {}))
    K.join(name, "lid", "glue", "self-adhesive vinyl film pressed on the flat top of the lid; it carries no load")
K.wheels(P.BLACK, P.HUB)
K.cots("battery", "battery", P.BATTERY, [*P.BAT_AT, P.BAT_Z], retained="pocket")
K.cots("esc", "esc", P.ESC, [*P.ESC_AT, P.ESC_Z], label="receiver and drive ESC")
K.cots("switch", "switch", P.SWITCH.catalog, [P.SW_X, P.SW_Y, P.SW_Z], [0, 0, 90], retained="screws", tool_free=True, marked=True,
       actuation=[0, 1, 0], off_dir=[0, -1, 0], label="ON / OFF, lever in the square hole of the lid")
K.inserts(screws())
for s in screws():
    if s.through == ("lid",):
        K.join("lid", s.into, "screw", "lid lies on the bay walls and nine posts, clamped by nine M2 screws")
K.join("front_plate", "tub", "screw", "flat on the front wall, four M2 screws into bosses behind it")
K.join("battery", "tub", "interlock", "pack stands between four fence walls; ribs of the screwed lid close the pocket from above")
K.join("esc", "tub", "interlock", "radio lies between four fence walls; ribs of the screwed lid close the pocket from above")
K.join("switch", "lid", "screw", "flange clamped to the frame under the lid by two M2 screws from below against the thumb load")
K.power()

if __name__ == "__main__":
    photo = "road_runner.aws67"
    K.write(HERE, screws(), name="Road Runner", can_run_inverted=True,
            reference_copy={"robot": "Road Runner", "source": "AWS fan wiki photos aws63 and aws67 (https://aws.fandom.com/wiki/Road_Runner)"},
            reference=[{"image": f"reference/{photo}.webp", "mask": f"reference/{photo}_mask.png", "view": "front", "approximate": True}])
