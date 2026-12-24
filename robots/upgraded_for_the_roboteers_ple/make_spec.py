"""Writes spec.json from src/upgraded/params.py. Run from the repo root: python3 robots/upgraded_for_the_roboteers_ple/make_spec.py"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE.parents[1])]
from robot.servo_lifter_spec import KEYED, PLASTIC, SERVO_NM, STEEL, Rig  # noqa: E402
from robot.specgen import DOWN, revolute, write_spec  # noqa: E402
from upgraded import params as P  # noqa: E402
from upgraded.planes import links  # noqa: E402

C = P.CORE
rig = Rig(C, "src/build_upgraded.py")
made, join = rig.made, rig.join
UP = [0, 0, 1]

# ------------------------------------------------------------------------------------------------ body
made("tub", "structure", **PLASTIC, orient="+z", color=P.BLACK, label="tub with the solid three-facet plough in front of the bays")
made("lid", "structure", **PLASTIC, orient="-z", color=P.DARK, serviceable=True, label="lid; its ribs hold servo and battery down")
made("hood", "structure", **PLASTIC, orient="+z", color=P.BLACK, serviceable=True, label="crown of the plough with V notches, gear tower and bearing cheeks")
rear, front = C.screws[:2], C.screws[2:]
for i, (x, y) in enumerate(rear):
    rig.insert_screw(f"lid{i}", "tub", [x, y, P.LID_TOP], DOWN, ["lid", "tub"], C.screw_l, C.lid_t, access_before=["hood"])
for i, (x, y) in enumerate(front):
    rig.insert_screw(f"front{i}", "tub", [x, y, P.LID_TOP + P.BASE_T], DOWN, ["hood", "lid", "tub"], P.LONG, C.lid_t + P.BASE_T)
for i, (x, y) in enumerate(links()):
    rig.insert_screw(f"link{i}", "lid", [x, y, P.LID_TOP + P.BASE_T], DOWN, ["hood", "lid"], C.screw_l, P.BASE_T)
join("lid", "tub", "screw", "four M2 screws into heat-set inserts in the tub, two of them through the hood as well")
join("hood", "lid", "screw", "two M2 screws at the V notches and two behind the gear clamp the hood on the lid")
for name, where in (("front", "front"), ("right", "right corner"), ("left", "left corner")):
    made(f"strip_{name}", "other", material="tape", process="laser", retained="adhesive", color=P.CLEAR, label=f"clear tape on the {where} facet")
    join(f"strip_{name}", "tub", "tape", "self-adhesive clear tape stuck flat on the plough, as on the real robot; makes it slippery, carries no load")

# ------------------------------------------------------------------------------------------------ geared arm
MESH = "meshing gears: the sweep turns one with the other held still, in reality they roll together"
made("arm", "weapon", **PLASTIC, orient="+x", color=P.WHITE, rotates_with="arm", label="white arm with T head, one print with its gear",
     joint=revolute([P.GEAR_X, P.AXLE_Y, P.AXLE_Z], [-1.0, 0, 0], high=P.SWING), actuated_by="servo",
     weapon={"kind": "axe", "motor": "servo", "reduction": P.RATIO})
made("pinion", "other", **PLASTIC, orient="+x", color=P.WHITE, rotates_with="pinion", actuated_by="servo",
     joint=revolute([P.GEAR_X, P.PINION_Y, P.PINION_Z], [1.0, 0, 0], high=P.SWING * P.RATIO), label=f"{P.TEETH_PINION} tooth pinion on the servo's splined hub")
made("axle", "pin", material="steel", process="cots", stock="3 mm dowel pin", color=STEEL, label="axle of gear and arm")
join("axle", "hood", "press_fit", "3 mm dowel pressed through both bearing cheeks", interference_mm=0.06, **KEYED)
rig.allow("axle", "hood", 0.15, "dowel pressed into the cheeks")
join("arm", "axle", "shaft", "gear and arm turn on the dowel, 0.1 mm clearance", clearance_mm=0.1)
rig.allow("arm", "pinion", 2.5, MESH)
rig.cots("servo", "servo", C.servo_id, list(C.servo_at), C.servo_rot, retained="clamp",
         retained_reason="both ears stand in printed forks, a rib of the screwed lid keeps the case down")
join("pinion", "servo", "shaft", "pinion pressed on the servo's own splined hub, held by its centre screw", fit="press", **KEYED)
join("servo", "tub", "interlock", "both ears stand in printed forks that take the reaction", **KEYED)
join("servo", "lid", "interlock", "a rib of the lid stands 0.15 mm above the case", **KEYED)

# ------------------------------------------------------------------------------------------------ drive, electronics
rig.drive("tub", "lid", lid_reason="the screwed lid lies 0.3 mm above the gearbox")
rig.electronics("tub", "lid", P.SWITCH, battery_turn=0, board_turn=0)

photo = "upgraded_for_the_roboteers_pleasure.aws67"
spec = rig.spec("upgraded_for_the_roboteers_ple", "other", ("Upgraded for the Roboteers Pleasure", "AWS 66, 67 and 68 photos in reference/"), [photo], "arm", 60, first=[
    {"parts": ["axle"], "dir": [1, 0, 0], "reason": "drifted out sideways over the lid"},
    {"parts": ["arm"], "dir": UP, "reason": "lifts out of the tower"},
    {"parts": ["servo", "pinion"], "dir": UP, "reason": "lifts out of its forks with the pinion on"}],
    gears=[{"a": "pinion", "b": "arm", "teeth_a": P.TEETH_PINION, "teeth_b": P.TEETH_GEAR, "module": P.MODULE}])
spec["sim"]["lifter"].update(up_rad=round(math.radians(P.SWING), 3), torque_Nm=round(SERVO_NM * P.RATIO, 3), lock=["pinion"])
write_spec(HERE, spec, end="\n")
