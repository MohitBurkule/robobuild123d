"""Writes spec.json from src/smashie/params.py. Run from anywhere: python3 robots/smashie_tip/make_spec.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))
import build_smashie  # noqa: E402
from smashie import fasteners, params as P  # noqa: E402

ORIGIN = {"at": [0, 0, 0], "rot": [0, 0, 0]}
ROTOR = {"rotates_with": "weapon"}
WEAPON_MOTOR = "dys_be1104_4000kv"      # black bell on a purple base, as in the photos
WM_FIXED_MM3 = 945                      # base, stator and leads without the bell
OPEN = {"exposed": True, "exposed_reason": "the real Smashie runs its outrunner open on top of the lid, inside the blue bracket"}
PHOTOS = ("smashie_1.aws74", "smashie_1.aws76")      # aws73: see photos_not_clean in REFERENCE.json


def made(pid, kind, material, process, color, label, **extra):
    """A part we make: drawn in place, except the rotor, which is drawn round its own axis."""
    vol = build_smashie.build(pid).volume
    return {"id": pid, "kind": kind, "material": material, "process": process, "color": color, "label": label,
            "shape": {"type": "model", "file": "src/build_smashie.py", "params": {"part": pid}},
            "volume_mm3": round(vol, 1), **{**ORIGIN, **extra}}


def bought(pid, kind, catalog, at, rot=(0, 0, 0), **extra):
    return {"id": pid, "kind": kind, "catalog": catalog, "at": [round(v, 3) for v in at], "rot": list(rot), **extra}


def printed(pid, kind, color, up, label, material="nylon", **extra):
    return made(pid, kind, material, "fdm", color, label, print_orientation=up, **extra)


def parts():
    axis = list(P.AXIS)
    out = [
        printed("tub", "structure", P.COL_TUB, "+z", "tub: front bays, disc scoop, U guard and front skids in one print"),
        printed("top_plate", "structure", P.COL_PLATE, "-z", "orange lid"),
        printed("motor_bracket", "structure", P.COL_TUB, "+x", "weapon motor bracket"),
        printed("bearing_block", "structure", P.COL_BLOCK, "+x", "white outboard bearing block"),
        printed("bearing_carrier", "structure", P.COL_BLACK, "-x", "black bearing carrier, two pin-wrench holes",
                sharp_corners_ok="the bearing seat must be square for the outer race to sit flat; the press fit squeezes the ring, it never bends it"),
        bought("weapon_bearing", "bearing", "bearing_681xzz", (P.BB_X0 + P.LIP_T + P.BRG_T / 2, P.AXIS_Y, P.AXIS_Z), rotates_with="fixed",
               label="681XZZ 1.5x4x2 ball bearing"),
        made("weapon", "weapon", "titanium", "waterjet", P.COL_DISC, "two-tooth disc",
             joint={"kind": "revolute", "axis": [1, 0, 0], "pivot": axis, "min": 0, "max": 360, "default": 0},
             weapon={"kind": "disc", "spin_axis": [1, 0, 0], "teeth": 2, "cells": 2, "reduction": 1.0,
                     "motor": "weapon_motor_stator", "supported_both_ends": True}, **{**ROTOR, "at": axis}),
        made("disc_hub", "other", "aluminium", "turned", P.COL_BLACK, "black anodised disc hub", parent="weapon",
             secondary_ops=["flat", "drilled"], **ROTOR),
        made("disc_collar", "other", "aluminium", "turned", P.COL_BLACK, "disc clamp collar", parent="weapon",
             secondary_ops=["drilled"], **ROTOR),
        made("weapon_shaft", "shaft", "steel", "cots", "#c9ced2", "the outrunner's own 1.5 mm shaft, long version",
             stock="1.5 mm silver steel", shaft_of="weapon_motor_can", parent="weapon", **ROTOR),
        bought("weapon_motor_stator", "weapon_motor", WEAPON_MOTOR + "__fixed", (P.WM_X, P.AXIS_Y, P.AXIS_Z), (90, 0, 0), rotates_with="fixed",
               volume_mm3=WM_FIXED_MM3, **OPEN),
        bought("weapon_motor_can", "other", WEAPON_MOTOR + "__bell", (P.WM_X, 0, 0), parent="weapon", **OPEN, **ROTOR),
    ]
    for side, s in (("r", 1), ("l", -1)):
        turn = (-90 * s, 0, 0 if s > 0 else 180)
        up = "+x" if s > 0 else "-x"
        out += [
            bought(f"drive_{side}", "motor", "n10_2200rpm_6v", (s * P.MOTOR_X, P.WHEEL_Y, P.AXLE_Z), turn,
                   exposed=True, exposed_reason="only the output shaft leaves the tub, through the side wall into the wheel, as on the real robot"),
            printed(f"hub_{side}", "other", P.COL_TUB, up, "spoked wheel hub"),
            printed(f"wheel_{side}", "wheel", P.COL_TYRE, up, "ribbed tyre", material="tpu", tyre_of=f"hub_{side}"),
        ]
    out += [
        bought("battery", "battery", "lipo_2s_180", (P.BAT_X, P.BAT_Y, P.PAD_TOP + P.BAT_H / 2), (0, 0, 180), retained="pocket",
               retained_reason="ribs on every side, the lid 0.1 mm above it"),
        bought("rx_esc", "esc", "bbb_malenki_nano", (P.RX_X, P.RX_Y, P.RX_Z + P.RX_H / 2), retained="clamp",
               retained_reason="pressed on the tub floor by the foam block when the lid goes on"),
        bought("weapon_esc", "esc", "bbb_ant_esc", (P.ESC_X, P.ESC_Y, P.TUB_TOP - P.ESC_T / 2), retained="clamp",
               retained_reason="pressed against the lid by the foam block that stands on the receiver board"),
        made("foam_block", "other", "foam_tape", "sheet_cut", "#3a3a3a", "foam block between the receiver board and the ESC",
             retained="clamp", retained_reason="squeezed between the board and the ESC by the closed lid"),
        bought("switch", "switch", "switch_slide_12x4", (P.SW_X, P.SW_Y, P.TUB_TOP - P.SW_H / 2), retained="pocket",
               retained_reason="boxed by a frame under the lid, a tub post presses it up against the lid", tool_free=True, marked=True, label="ON OFF",
               off_dir=[1, 0, 0]),
    ]
    return out


def wires():
    back = P.STEP_Y - P.BLEND
    low = P.FLOOR_TOP + P.BLEND
    mid = (P.SLOT_XL + P.SLOT_XR) / 2
    under = [mid, back - P.WALL, low]

    def w(wid, a, b, kind, awg, *via, **extra):
        return {"id": wid, "from": a, "to": b, "kind": kind, "awg": awg, "slack_mm": 10,
                **({"via": [[round(c, 2) for c in p] for p in via]} if via else {}), **extra}

    return [
        w("w_bat_sw", "battery.xt30", "switch.in", "power", 22, under),
        w("w_sw_rx", "switch.out", "rx_esc.bat", "power", 26),
        w("w_sw_wesc", "switch.out", "weapon_esc.bat", "power", 22),
        w("w_drive_r", "rx_esc.m1", "drive_r.terminals", "motor", 28),
        w("w_drive_l", "rx_esc.m2", "drive_l.terminals", "motor", 28),
        w("w_signal", "rx_esc.wpn", "weapon_esc.rx", "signal", 28),
        w("w_phases", "weapon_esc.motor", "weapon_motor_stator.phases", "motor", 24,
          rotor_ok="the motor's own leads: they leave the fixed stator base beside its bell, as on every outrunner, and drop straight through the lid"),
    ]


def connections():
    def c(a, b, method, reason, **extra):
        return {"a": a, "b": b, "method": method, "reason": reason, **extra}

    out = [
        c("top_plate", "tub", "screw", "lid held by M2 screws into bosses that stand on the tub floor; the wall tops carry it"),
        c("motor_bracket", "tub", "screw", "bracket screwed down through the lid into two bosses that stand on the tub floor"),
        c("bearing_block", "tub", "screw", "bearing block foot held by two M2 screws through the lid into floor bosses"),
        c("weapon_motor_stator", "motor_bracket", "screw", "stator base on the bracket wall with two M2 screws on the 9 mm circle"),
        c("weapon_motor_stator", "weapon_motor_can", "shaft", "the outrunner's own bearings carry its bell on the 1.5 mm shaft"),
        c("disc_hub", "weapon_motor_can", "glue", "hub flange bonded to the bell face with high strength retaining compound, bored on the motor shaft so it stays centred; the 90 mm2 joint holds many times the motor torque"),
        c("disc_collar", "disc_hub", "screw", "collar clamps the disc against the hub flange with the same two M2 screws"),
        c("weapon", "disc_hub", "interlock", "two flats on the hub pilot drive the disc, the collar clamps it to the flange"),
        c("weapon_shaft", "weapon_motor_can", "press_fit", "the motor's own shaft, supplied pressed in the bell", interference_mm=0.05),
        c("bearing_carrier", "bearing_block", "press_fit", "black carrier pressed in the block up to its inner lip", interference_mm=0.1),
        c("weapon_bearing", "bearing_carrier", "press_fit", "681X outer race pressed in the carrier", interference_mm=0.05),
        c("weapon_shaft", "weapon_bearing", "shaft", "motor shaft end runs in the 681X inner race, coaxial with the motor"),
        c("switch", "top_plate", "interlock", "printed frame under the lid boxes the switch, the tub post closes it from below"),
        c("weapon_esc", "top_plate", "interlock", "the closed lid squeezes a foam block that presses the 3 g ESC up against the lid"),
        c("rx_esc", "tub", "interlock", "the same foam block presses the 2.3 g board down on the tub floor, between the walls and the bosses"),
        c("foam_block", "rx_esc", "interlock", "foam squeezed between the board and the ESC, friction keeps it in place"),
    ]
    for s in "rl":
        out += [
            c(f"drive_{s}", "tub", "interlock", "gearbox boxed in by the side wall, ribs, floor pads and the lid above"),
            c(f"hub_{s}", f"drive_{s}", "press_fit", "D bore pressed on the 3 mm D shaft; the flat carries the torque", interference_mm=0.1),
            c(f"wheel_{s}", f"hub_{s}", "press_fit", "TPU tyre stretched over the hub rim and glued", interference_mm=0.1),
        ]
    return out


def spec():
    return {
        "name": "Smashie (Smashie & Tip)", "profile": "aws2025", "robot_type": "vertical_spinner", "locomotion": "roller", "cluster": 2,
        "generator": "make_spec.py",
        "reference_copy": {"robot": "Smashie", "source": "AWS wiki photos aws73, aws74, aws76"},
        "proven_design": {"robot": "Smashie & Tip", "source": "https://aws.fandom.com/wiki/Smashie_&_Tip"},
        "electronics": {"failsafe": True, "weapon_remote_disable": True, "radio": "2.4 GHz", "cells": 2},
        "reference": [{"image": f"reference/{p}.webp", "mask": f"reference/{p}_mask.png", "view": "iso", "approximate": True}
                      for p in PHOTOS],
        "parts": parts(), "fasteners": fasteners.spec_entries(), "wires": wires(), "connections": connections(),
        "allow_overlap": [
            {"a": "weapon_shaft", "b": "weapon_bearing", "max_depth_mm": 0.1,
             "reason": "running fit: the inner race turns with the shaft, the catalogue ring is drawn as one piece"}],
        "sharp_ok": [
            {"part": "bearing_block", "near": [P.BB_X0 + P.LIP_T, P.AXIS_Y, P.AXIS_Z], "r_mm": P.CARRIER_R + P.BLEND,
             "reason": "seat for the pressed bearing carrier: it must be square so the carrier sits flat, the carrier fills and backs the corner"}],
        "weapon_lock": {"type": "removable_pin", "holes": ["weapon", "motor_bracket"],
                        "note": "2 mm pit pin pushed along the bracket rear wall into a disc hole, pulled before the fight"},
    }


if __name__ == "__main__":
    with open(os.path.join(HERE, "spec.json"), "w") as f:
        json.dump(spec(), f, indent=1)
        f.write("\n")
