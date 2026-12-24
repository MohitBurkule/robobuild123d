"""Writes spec.json. Run from the repo root: python3 robots/i_never_asked_for_this/make_spec.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from never_asked import params as P  # noqa: E402
from never_asked.fasteners import screws  # noqa: E402
from robot.cad.four_wheel import Kit  # noqa: E402
from robot.specgen import write_spec  # noqa: E402

K = Kit(P.DRIVE, "src/build_never_asked.py", P.PRINT)
K.printed("tub", "structure", "tub", P.DARK, "black one-piece tub with a sloped nose")
K.printed("lid", "armor", "lid", P.DARK, "flat black lid over the box", up="-z")
for n in "rl":
    K.printed(f"guard_{n}", "armor", f"guard_{n}", P.SHELL, "side guard hanging from a bridge between the wheels, with two strips on the lid", up="-z")
K.made("wedge", "wedge", "wedge", material="aluminium", process="sheet_bent", color=P.METAL, secondary_ops=["drilled"],
       label="1.5 mm aluminium wedge plate, a wing folded back at each side, four screws")
K.wheels(P.BLACK, P.HUB)
K.cots("battery", "battery", P.BATTERY, [0, P.BAT_Y, P.BAT_Z], [0, 0, P.BAT_YAW], retained="pocket")
K.cots("esc", "esc", P.ESC, [0, P.ESC_Y, P.ESC_Z], [0, 0, P.ESC_YAW], label="receiver and drive ESC")
K.cots("switch", "switch", P.SWITCH.catalog, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], retained="screws", tool_free=True, marked=True,
       actuation=[1, 0, 0], off_dir=[-1, 0, 0], label="ON / OFF, lever in the slot of the belly")
K.inserts(screws())
for s in screws():
    if "lid" in s.through:
        K.join(s.through[0], s.into, "screw", "strip lies flat on the lid, clamped with it by two M2 screws a wheelbase apart")
        K.join("lid", s.into, "screw", "lid lies on the box walls and the posts, clamped under the strips by four M2 screws")
K.join("wedge", "tub", "screw", "flat on the sloped nose, four M2 screws normal to the slope into bosses behind it")
K.join("battery", "tub", "interlock", "pack stands between four fence walls; ribs of the screwed lid close the pocket from above")
K.join("esc", "tub", "interlock", "radio lies between four fence walls; ribs of the screwed lid close the pocket from above")
for i in range(2):
    K.join("switch", f"ins_sw_{i}", "screw", "flange clamped on two belly pads by two M2 screws into brass inserts against the thumb load")
K.power(P.BAT_PACK.port)

PHOTO = "i_never_asked_for_this.aws71"


def make_spec():
    return K.spec(screws(), name="I Never Asked For This", can_run_inverted=True,
                  teardown=[{"parts": ["esc"], "path": P.ESC_OUT}],
                  reference_copy={"robot": "I Never Asked For This",
                                  "source": "AWS fan wiki photo aws71 (https://aws.fandom.com/wiki/I_Never_Asked_For_This)"},
                  reference=[{"image": f"reference/{PHOTO}.webp", "mask": f"reference/{PHOTO}_mask.png", "view": "iso", "approximate": True}])


if __name__ == "__main__":
    write_spec(HERE, make_spec(), end="\n")
