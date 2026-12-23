"""Writes spec.json from src/crab/params.py. Run from anywhere: python3 robots/time_for_crab/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
import build_crab  # noqa: E402
from crab import params as P, screws  # noqa: E402

PHOTOS = ("time_for_crab_.aws67", "time_for_crab_.aws71")
DRIVE_MOTOR, CLAW_MOTOR = "bbb_n10_1000rpm", "bbb_n10_600rpm"
SIDES = (("r", 1), ("l", -1))
RIBS = "all shell, bay and boss corners are rounded; what is left are roots of low ribs that only press on the motors, pack and board"
ROOMS = "the outside is rounded; what is left are the floors of the gear room and of the pocket for the square steel gearbox, which need a flat seat"
D_BORE = "the flat of a D bore has to meet its round part sharply to seat on the shaft flat; the tooth roots carry a few N"
JAW = {"exposed": True, "exposed_reason": "the real robot carries its claw gearmotor in the open gearbox between the arms, under the lid's front edge"}


def made(pid, kind, material, process, color, label, **extra):
    vol = build_crab.build(pid).volume
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
            "shape": {"type": "model", "file": "src/build_crab.py", "params": {"part": pid}},
            "volume_mm3": round(vol, 1), "at": [0, 0, 0], "rot": [0, 0, 0], **extra}


def bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 3) for v in at], "rot": list(rot), **extra}


def printed(pid, kind, color, up, label, material="petg", **extra):
    return made(pid, kind, material, "fdm", color, label, print_orientation=up, **extra)


def parts():
    out = [
        printed("tub", "structure", P.COL_BODY, "+z", "red tub: motor bays, floor lip under the gearbox, lugs with the arm posts",
                sharp_corners_ok=RIBS + "; the arm bosses turn on the flat tops of the lugs; the hex pockets match their nuts"),
        printed("lid", "structure", P.COL_BODY, "-z", "red lid with the deep rear screw holes",
                sharp_corners_ok=RIBS + "; the step round the hatch seats its square edge"),
        printed("hatch", "other", P.COL_BODY, "-z", "battery hatch"),
    ]
    for n, s in SIDES:
        out.append(printed(
            f"claw_{n}", "weapon", P.COL_CLAW, "+z", "orange arm with its crab claw", actuated_by="claw_motor",
            joint={"kind": "revolute", "axis": [0, 0, -s], "pivot": [s * P.PIVOT[0], P.PIVOT[1], P.LUG_TOP], "min": 0,
                   "max": P.OPEN_DEG, "default": 0},
            weapon={"kind": "grabber", "motor": "claw_motor", "cells": 2}))
        out.append(made(f"tube_{n}", "other", "aluminium", "turned", P.COL_STEEL,
                        f"7 mm tube, M5 {'right' if s > 0 else 'left'} hand thread inside, cross tapped M3 at its outer end",
                        secondary_ops=["drilled", "cross_hole", "flat"]))
        out.append(printed(f"eye_clip_{n}", "other", P.COL_BODY, "+x", "crab eye stalk, clipped on the tube"))
        out.append(made(f"eye_{n}", "other", "abs", "molded", "#f4f4f4", "8 mm googly eye, glued on its stalk"))
    out += [
        printed("gearbox_body", "structure", P.COL_BOX, "-x", "floating gearbox: carries the claw gearmotor", sharp_corners_ok=ROOMS),
        printed("gearbox_cover", "structure", P.COL_BOX, "-x", "gearbox cover", sharp_corners_ok=ROOMS),
        bought("claw_motor", "motor", CLAW_MOTOR, (P.CLAW_MOTOR_X, P.CLAW_MOTOR_Y, P.CLAW_MOTOR_Z), (90, 0, 180), **JAW),
        printed("pinion", "other", "#2a2a2c", "+x", f"{P.TEETH_PINION} tooth pinion, module {P.MODULE}", material="nylon", sharp_corners_ok=D_BORE,
                actuated_by="claw_motor", joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.CLAW_MOTOR_Y, P.CLAW_MOTOR_Z],
                                                 "min": 0, "max": 360, "default": 0}),
        made("leadscrew", "shaft", "brass", "turned", P.COL_BRASS, "M5 leadscrew, left hand thread on one half, right hand on the other",
             secondary_ops=["flat"],
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": [0, P.TUBE_Y, P.TUBE_Z], "min": 0, "max": 360, "default": 0}),
        printed("leadscrew_gear", "other", "#2a2a2c", "+x", f"{P.TEETH_GEAR} tooth gear on the leadscrew", material="nylon", parent="leadscrew", sharp_corners_ok=D_BORE),
    ]
    for n, s in SIDES:
        up = "+x" if s > 0 else "-x"
        out += [
            bought(f"drive_{n}", "motor", DRIVE_MOTOR, (s * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z), (0, 0, 0 if s > 0 else 180), exposed=True,
                   exposed_reason="only the output shaft leaves the tub, through the side wall into the wheel, as on the real robot"),
            printed(f"hub_{n}", "other", P.COL_HUB, up, "spoked wheel hub"),
            printed(f"wheel_{n}", "wheel", P.COL_TYRE, up, "ribbed tyre", material="tpu", tyre_of=f"hub_{n}"),
            bought(f"nut_pivot_{n}", "nut", "nut_m3_thin", (s * P.PIVOT[0], P.PIVOT[1], P.BELLY_Z + 2.0 - 0.9)),
            bought(f"nut_switch_{n}", "nut", "nut_m2", (s * P.SWITCH_HOLE, P.REAR_Y + P.WALL + 0.5 + 0.8, P.SWITCH_Z), (90, 0, 0)),
        ]
    out += [
        bought("battery", "battery", "lipo_2s_180", (0, P.BAT_Y, P.BAT_Z0 + P.BAT[2] / 2), (0, 0, 180), retained="pocket",
               retained_reason="corner posts on every side, the hatch closes the bay from above"),
        bought("rx_esc", "esc", "bbb_malenki_nano", (0, P.BOARD_Y, P.BOARD_Z0 + P.BOARD[2] / 2), (0, 0, 90), retained="clamp",
               retained_reason="pressed on two floor ribs by the foam under the battery"),
        made("foam_block", "other", "foam_tape", "sheet_cut", "#3a3a3a", "foam between the board and the battery", retained="clamp",
             retained_reason="squeezed between the board and the battery"),
        bought("switch", "switch", "switch_bbb_ant_rvrn2", (0, P.SWITCH_Y, P.SWITCH_Z), (90, 0, 0), tool_free=True, marked=True,
               label="POWER ON/OFF", off_dir=[-1, 0, 0]),
    ]
    return out


JAW_PARTS = [f"{p}_{n}" for p in ("claw", "tube", "eye_clip", "eye") for n, _ in SIDES] + [
    "gearbox_cover", "claw_motor", "pinion", "leadscrew", "leadscrew_gear"]


def wires():
    def w(wid, a, b, kind, awg, **extra):
        return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 10, **extra}

    return [
        w("w_bat_sw", "battery.xt30", "switch.in", "power", 24),
        w("w_sw_rx", "switch.out", "rx_esc.bat", "power", 24),
        w("w_drive_l", "rx_esc.m2", "drive_l.terminals", "motor", 28),
        w("w_drive_r", "rx_esc.m1", "drive_r.terminals", "motor", 28),
        w("w_claw", "rx_esc.wpn", "claw_motor.terminals", "motor", 28, external=True, connector="JST 1.25 mm plug",
          exposed_reason="the gearmotor floats with the leadscrew in front of the tub, so its lead crosses the open gap under the lid edge"),
    ]


def connections():
    def c(a, b, method, reason, **extra):
        return {"a": a, "b": b, "method": method, "reason": reason, **extra}

    out = [
        c("lid", "tub", "screw", "two M2 screws in the deep rear holes and the two M3 pivot screws clamp the lid rim on the tub walls"),
        c("hatch", "lid", "screw", "hatch drops in a stepped recess of the lid, one M2 screw in its front ear, as on the real robot"),
        c("claw_motor", "gearbox_body", "screw", "two M1.6 screws through the box wall into the gearbox face plate, body boxed in on four sides"),
        c("gearbox_cover", "gearbox_body", "screw", "three M2 screws across the split, the leadscrew and the motor shaft line up the front"),
        c("pinion", "claw_motor", "press_fit", "D bore pressed on the 3 mm D shaft, the flat carries the torque", interference_mm=0.05),
        c("leadscrew_gear", "leadscrew", "press_fit", "gear bore with a flat pressed on the flat of the leadscrew, held sideways by body and cover", interference_mm=0.05),
        c("leadscrew", "gearbox_body", "shaft", "leadscrew journal turns in the box bore; the gear faces take the thrust", clearance_mm=P.SHAFT_FIT),
        c("leadscrew", "gearbox_cover", "shaft", "second journal of the leadscrew, in the cover", clearance_mm=P.SHAFT_FIT),
        c("gearbox_body", "tub", "interlock", "floating box hangs on the leadscrew; the lid above and the floor lip below stop it turning"),
        c("switch", "tub", "screw", "flange behind the rear wall, two M2 screws with nuts, lever through the slot"),
        c("rx_esc", "tub", "interlock", "the foam under the battery presses the 2.3 g board on two floor ribs between four guides"),
        c("foam_block", "rx_esc", "interlock", "foam squeezed between the board and the battery, friction keeps it in place"),
    ]
    for n, s in SIDES:
        out += [
            c(f"claw_{n}", "tub", "shaft", "arm boss turns on the printed post round the M3 pivot screw", clearance_mm=P.SHAFT_FIT),
            c(f"tube_{n}", "leadscrew", "shaft", "M5 running thread: the turning leadscrew pulls both tubes together or pushes them apart", clearance_mm=0.05),
            c(f"tube_{n}", f"claw_{n}", "screw", "M3 button screw through the arm into the cross tapped tube end; the arm can still swivel on it"),
            c(f"eye_clip_{n}", f"tube_{n}", "snap", "printed ring snapped on the tube, carries only the 0.2 g eye"),
            c(f"eye_{n}", f"eye_clip_{n}", "glue", "decoration glued on its flat seat, carries no load at all"),
            c(f"drive_{n}", "tub", "interlock", "gearbox boxed in by the side wall, ribs, floor pads and the lid above"),
            c(f"hub_{n}", f"drive_{n}", "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.05),
            c(f"wheel_{n}", f"hub_{n}", "press_fit", "TPU tyre stretched over the hub rim and glued", interference_mm=0.1),
        ]
    return out


def spec():
    return {
        "name": "Time for Crab!", "profile": "aws2025", "robot_type": "grabber", "locomotion": "roller", "generator": "make_spec.py",
        "reference_copy": {"robot": "Time for crab!", "source": "AWS wiki photos aws67, aws71, aws73"},
        "proven_design": {"robot": "Time for crab!", "source": "https://aws.fandom.com/wiki/Time_for_crab!"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True} for p in PHOTOS],
        "parts": parts(), "fasteners": screws.spec_entries(), "wires": wires(), "connections": connections(),
        "modules": [{"id": "jaw", "root": "gearbox_body", "parts": JAW_PARTS}],
        "teardown": [
            {"parts": ["gearbox_body", *JAW_PARTS, "f_motor_0", "f_motor_1"], "dir": [0, 0, 1],
             "reason": "with the lid off, the arms lift off their posts and the whole jaw comes up in one piece"},
            {"parts": ["switch"], "path": [[0, 6, 0], [0, 0, 1]], "reason": "the switch slides back out of its slot, then lifts out"}],
        "gears": [{"a": "pinion", "b": "leadscrew_gear", "teeth_a": P.TEETH_PINION, "teeth_b": P.TEETH_GEAR, "module": P.MODULE}],
    }


if __name__ == "__main__":
    with open(os.path.join(HERE, "spec.json"), "w") as f:
        json.dump(spec(), f, indent=1)
        f.write("\n")
