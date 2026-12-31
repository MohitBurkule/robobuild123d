"""Writes spec.json. Run from the repo root: python3 robots/p_s_t_f_u/make_spec.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from pstfu import params as P  # noqa: E402
from pstfu.fasteners import screws  # noqa: E402
from robot.cad.four_wheel import Kit  # noqa: E402

K = Kit(P.DRIVE, "src/build_pstfu.py", P.PRINT)
K.printed("tub", "structure", "tub", P.YELLOW, "yellow one-piece tub: box, sloped nose, bridges between the wheels and side rails")
K.printed("cover", "armor", "cover", P.COVER, "black cover of the box, seen through the openings of the deck", up="-z", tags=["lid"])
K.made("deck", "armor", "deck", material="hdpe", process="laser", color=P.WHITE, label="white 1 mm plastic deck sheet, seven screws", tags=["lid"])
for n in P.TAPE_COLOR:
    K.made(f"tape_{n}", "other", f"tape_{n}", material="tape", process="laser", color=P.TAPE_COLOR[n], label="white tape over the seams of the deck",
           retained="adhesive", tags=["lid"])
    K.join(f"tape_{n}", "deck", "tape", "self-adhesive cover strip, as on the real lid; carries no load")
K.made("wedge", "wedge", "wedge", material="aluminium", process="sheet_bent", color=P.METAL, secondary_ops=["drilled"],
       label="1.2 mm aluminium wedge plate, a wing folded back at each side, three screws")
K.wheels(P.BLACK, P.HUB)
K.cots("battery", "battery", P.BATTERY, P.BAT_BOX.center, P.BAT_PACK.spec_rot, retained="pocket")
K.cots("esc", "esc", P.ESC, P.ESC_BOX.center, P.ESC_PACK.spec_rot, label="receiver and drive ESC")
K.cots("switch", "switch", P.SWITCH.catalog, [P.SW_X, P.SW_Y, P.SW_Z], [180, 0, 0], retained="screws", tool_free=True, marked=True,
       actuation=[1, 0, 0], off_dir=[-1, 0, 0], label="ON / OFF, lever in the slot of the belly")
K.inserts(screws())
for s in screws():
    if "deck" in s.through:
        K.join("deck", s.into, "screw", "sheet lies flat on the cover and the bridges, clamped by seven M2 screws")
    if "cover" in s.through:
        K.join("cover", s.into, "screw", "cover lies on the box walls and posts, clamped under the deck by five M2 screws")
K.join("wedge", "tub", "screw", "flat on the sloped nose, three M2 screws normal to the slope into ribs behind it")
K.join("battery", "tub", "interlock", "pack stands between four fence walls; ribs of the screwed cover close the pocket from above")
K.join("esc", "tub", "interlock", "radio lies between fence walls and the wall of the motor cradle; ribs of the screwed cover close the pocket from above")
for i in range(2):
    K.join("switch", f"ins_sw_{i}", "screw", "flange clamped on two belly pads by two M2 screws into brass inserts against the thumb load")
K.power(P.BAT_PACK.port)

if __name__ == "__main__":
    photo = "p.s.t.f.u..aws69"
    K.write(HERE, screws(), name="P.S.T.F.U.", can_run_inverted=True,
            reference_copy={"robot": "P.S.T.F.U.", "source": "AWS fan wiki photo aws69 (https://aws.fandom.com/wiki/P.S.T.F.U.)"},
            reference=[{"image": f"reference/{photo}.webp", "mask": f"reference/{photo}_mask.png", "view": "iso", "approximate": True}])
