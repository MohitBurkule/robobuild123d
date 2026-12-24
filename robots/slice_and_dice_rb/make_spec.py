"""Writes spec.json from src/rbbot/params.py. Run from anywhere: python3 robots/slice_and_dice_rb/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
import build_rb  # noqa: E402
from rbbot import fasteners, params as P  # noqa: E402

ORIGIN = {"at": [0, 0, 0], "rot": [0, 0, 0]}
ROTOR = {"rotates_with": "weapon"}
OPEN = {"exposed": True, "exposed_reason": "the real robot's outrunner stands open in its slot in the photo"}
SOURCE = "src/build_rb.py"
PHOTO = "slice_and_dice.aws72"
WM_FIXED_MM3 = 700                     # base, stator and leads without the bell
WHITE, INK = "#f4f4f2", "#101112"
TPU_FILL, FORK_FILL = 0.45, 0.7         # soft wheel with two walls and open infill; thick forks with three walls and 40 % infill


def made(pid, kind, material, process, color, label, **extra):
    """A part we make: drawn in place, except the rotor, which is drawn round its own axis."""
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
            "shape": {"type": "model", "file": SOURCE, "params": {"part": pid}},
            "volume_mm3": round(build_rb.build(pid).volume, 1), **{**ORIGIN, **extra}}


BOX = "asa"                            # box and lid; nylon where the hits land


def printed(pid, kind, color, up, label, material="nylon", **extra):
    return made(pid, kind, material, "fdm", color, label, print_orientation=up, **extra)


def bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 3) for v in at], "rot": list(rot), **extra}


def body():
    c = P.COL
    out = [printed("tub", "structure", c["body"], "+z", "tub: box with the open weapon slot, one print", material=BOX),
           printed("lid", "structure", c["lid"], "-z", "lid sunk into the rim of the box", material=BOX),
           printed("motor_mount", "structure", c["body"], "-x", "upright plate that carries the weapon motor")]
    for side, name in (("r", "right"), ("l", "left")):
        out += [printed(f"ink_{side}", "other", INK, "-z", f"{name} eye ring and pupil, printed into the lid", fused_with="lid", material=BOX),
                printed(f"eye_{side}", "other", WHITE, "-z", f"{name} eye white, printed into the lid", fused_with=f"ink_{side}", material=BOX),
                printed(f"fork_{side}", "fork", c["body"], "+z", f"{name} fork", solid_fraction=FORK_FILL),
                made(f"tine_{side}", "fork", "titanium", "waterjet", c["tine"], f"{name} ground tine in the fork's slot",
                     secondary_ops=["drilled"])]
    return out


def rotor():
    c, at = P.COL, [0, P.AXIS_Y, P.AXIS_Z]
    motor = (P.WM_X, P.AXIS_Y, P.AXIS_Z)
    return [
        made("weapon", "weapon", "titanium", "waterjet", c["bar"], "two-ended bar",
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": at, "min": 0, "max": 360, "default": P.BAR_DEG},
             weapon={"kind": "bar", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0,
                     "motor": "weapon_motor_stator", "supported_both_ends": False}, **{**ROTOR, "at": at}),
        made("bar_hub", "other", "aluminium", "turned", c["hub"], "hub on the outside of the bar, screwed into the bell", parent="weapon",
             secondary_ops=["flat", "drilled"], **ROTOR),
        made("weapon_shaft", "shaft", "steel", "cots", "#c9ced2", "the outrunner's own 1.5 mm shaft",
             stock="1.5 mm silver steel", shaft_of="weapon_motor_can", parent="weapon", **ROTOR),
        bought("weapon_motor_stator", "weapon_motor", P.WM_ID + "__fixed", motor, (P.MOUNT_DEG - 45, 0, 0), rotates_with="fixed",
               volume_mm3=WM_FIXED_MM3, **OPEN),
        bought("weapon_motor_can", "other", P.WM_ID + "__bell", (P.WM_X, 0, 0), (45, 0, 0), parent="weapon", color="#18b9c4", **OPEN, **ROTOR),
    ]


def drive():
    c, out = P.COL, []
    for side, s in (("r", 1), ("l", -1)):
        up = "+x" if s > 0 else "-x"
        out += [
            bought(f"drive_{side}", "motor", P.MOTOR, (s * P.MOTOR_X, P.WHEEL_Y, P.WHEEL_R), (0, 0, 0 if s > 0 else 180), exposed=True,
                   exposed_reason="only the output shaft leaves the tub, through the end wall into the wheel, as on the real robot"),
            printed(f"hub_{side}", "other", c["star"], up, "star-shaped wheel hub"),
            printed(f"wheel_{side}", "wheel", c["tyre"], up, "soft yellow wheel", material="tpu", tyre_of=f"hub_{side}", solid_fraction=TPU_FILL),
        ]
    return out


def electronics():
    esc_z = P.FLOOR_TOP + P.BLEND + P.SNUG + P.ESC_W / 2
    return [
        bought("battery", "battery", "lipo_2s_180", (P.BAT_X, P.BAT_Y, P.BAT_Z + P.BAT_H / 2), retained="clamp",
               retained_reason="ribs on every side, held down by the foam block that the screwed lid squeezes"),
        bought("rx_esc", "esc", "bbb_malenki_nano", (P.RX_X, P.RX_Y, P.LID_Z - P.RX_H / 2), retained="clamp",
               retained_reason="pressed against the lid by the foam block that stands on the battery"),
        bought("weapon_esc", "esc", "bbb_ant_esc", (P.ESC_X, P.ESC_Y, esc_z), (90, 0, 0), retained="pocket",
               retained_reason="stands on edge between ribs on all four sides, a post of the screwed lid 0.1 mm above it"),
        made("foam_block", "other", "foam_tape", "sheet_cut", "#3a3a3a", "foam block between the battery and the receiver board",
             retained="clamp", retained_reason="squeezed between the battery and the board by the closed lid"),
        bought("switch", "switch", "switch_slide_12x4", (-P.IN_X + P.SW_H / 2, P.SW_Y, P.SW_Z), (-90, 0, 90), retained="pocket",
               retained_reason="on two ribs between two end ribs under the lid boss, a post of the lid presses it against the end wall", tool_free=True,
               marked=True, label="ON OFF", off_dir=[0, -1, 0]),
    ]


def wires():
    def w(wid, a, b, kind, awg, *via, **extra):
        return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 10,
                **({"via": [[round(c, 2) for c in p] for p in via]} if via else {}), **extra}

    def behind(lift):
        """Round the back of the slot, under the lid, clear of the bar."""
        y, z = (P.SLOT_REAR - P.WALL - P.IN_Y) / 2, P.FLOOR_TOP + P.POST + lift
        return [(-38, -5, z), (P.SLOT_L - P.POST, P.SLOT_REAR + P.POST, z), (P.SLOT_L + P.POST, y, z), (P.SLOT_R + P.POST, y, z)]

    return [
        w("w_bat_sw", "battery.xt30", "switch.in", "power", 24, *reversed(behind(0))),
        w("w_sw_rx", "switch.out", "rx_esc.bat", "power", 26, *behind(3)),
        w("w_sw_wesc", "switch.out", "weapon_esc.bat", "power", 24, *behind(6)),
        w("w_drive_l", "rx_esc.m1", "drive_l.terminals", "motor", 28),
        w("w_drive_r", "rx_esc.m2", "drive_r.terminals", "motor", 28),
        w("w_signal", "rx_esc.wpn", "weapon_esc.rx", "signal", 28, (P.SLOT_R + P.WALL + P.ESC_LEADS / 2, P.ESC_Y, P.LID_Z - P.POST)),
        w("w_phases", "weapon_esc.motor", "weapon_motor_stator.phases", "motor", 24, *reversed(behind(12.3)[2:]), *P.PHASES_VIA),
    ]


def connections():
    def c(a, b, method, reason, **extra):
        return {"a": a, "b": b, "method": method, "reason": reason, **extra}

    out = [
        c("lid", "tub", "screw", "lid held by four M2 screws into bosses on the box walls; the rim round it takes side loads"),
        c("motor_mount", "tub", "screw", "foot of the mount on two posts with two M2 screws 13 mm apart; the wide foot takes the pull of the bar"),
        c("weapon_motor_stator", "motor_mount", "screw", "motor on the upright plate with two M2 screws across its 9 mm circle, as in the photo"),
        c("weapon_motor_stator", "weapon_motor_can", "shaft", "the outrunner's own bearings carry its bell on the 1.5 mm shaft"),
        c("bar_hub", "weapon_motor_can", "screw", "two M2 screws pull the hub and the bar against the bell face"),
        c("weapon", "bar_hub", "interlock", "two flats on the hub's pilot drive the bar, the flange clamps it against the bell"),
        c("weapon_shaft", "weapon_motor_can", "press_fit", "the motor's own shaft, supplied pressed in the bell", interference_mm=0.05),
        c("switch", "tub", "interlock", "on two ribs between two end ribs, under the lid boss, closed from inside by a post of the lid"),
        c("weapon_esc", "tub", "interlock", "between the motor rib, the battery rib and two end stops; the lid's post closes it on top"),
        c("battery", "tub", "interlock", "ribs on four sides; the lid squeezes the foam block that presses the battery on its pads"),
        c("rx_esc", "lid", "interlock", "the closed lid squeezes the foam block that presses the 2.3 g board against it"),
        c("foam_block", "battery", "interlock", "foam squeezed between the battery and the board, friction keeps it in place"),
    ]
    for s in "rl":
        out += [
            c(f"fork_{s}", "tub", "screw", "flange on the front wall with one M2 screw as in the photo; two pegs in the wall stop it turning", mechanical_key=True),
            c(f"tine_{s}", f"fork_{s}", "interlock", "root in a slot whose roof takes the ground load, together with one M2 cross screw that also stops it sliding out"),
            c(f"drive_{s}", "tub", "interlock", "gearbox boxed in by the end wall, ribs, floor pads and a post of the lid"),
            c(f"hub_{s}", f"drive_{s}", "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.1),
            c(f"wheel_{s}", f"hub_{s}", "press_fit", "soft wheel stretched over the six arms of the hub, which carry the torque", interference_mm=0.1),
        ]
    return out


def spec():
    return {
        "name": "Slice and Dice, vertical bar robot (AWS72)", "profile": "aws2025", "robot_type": "vertical_spinner",
        "locomotion": "roller", "cluster": 2, "generator": "make_spec.py",
        "reference_copy": {"robot": "Slice and Dice", "source": "AWS wiki photo, AWS72 build, right-hand robot",
                           "printed_front": {f"fork_{s}": {"photo": f"{PHOTO}.webp", "shows": "print layer lines run across the whole ramp of the black fork"}
                                             for s in "rl"}},
        "proven_design": {"robot": "Slice and Dice", "source": "AWS fan wiki photo aws72"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/{PHOTO}.webp", "mask": f"reference/{PHOTO}_mask.png", "view": "iso", "approximate": True}],
        "parts": body() + rotor() + drive() + electronics(), "fasteners": fasteners.spec_entries(), "wires": wires(), "connections": connections(),
        "weapon_lock": {"type": "external_pin", "note": "3 mm pit pin through the outer hole of the bar's lower arm, across the slot in front of the wall; pulled before the fight"},
    }


if __name__ == "__main__":
    with open(os.path.join(HERE, "spec.json"), "w") as f:
        json.dump(spec(), f, indent=1)
        f.write("\n")
